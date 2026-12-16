"""合成演示数据生成器。

目的：在未下载真实公开数据时，生成与 IMvigor210 / TCGA-BLCA 数据模式一致的
合成数据，使整条分析管线可以端到端运行并自检。合成数据带有明确的潜在信号结构
（应答者免疫激活↑、耐药程序↑对应更差生存），用于验证代码正确性；
**严禁作为真实研究结论使用**。运行时日志会标注 [DEMO]。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from ..features.gene_sets import GENE_SETS
from ..config import Config


# 基因 → 主程序映射（用于注入潜在信号）
_PROGRAM_OF_GENE: Dict[str, str] = {}
for _prog, _genes in GENE_SETS.items():
    for _g in _genes:
        _PROGRAM_OF_GENE.setdefault(_g, _prog)

# 程序 → 潜在因子负载（z=免疫激活, r=耐药, g=增殖独立）
_PROGRAM_LOADINGS: Dict[str, Tuple[float, float, float]] = {
    "immune_effector": (1.0, -0.3, 0.0),
    "apm": (1.0, -0.2, 0.0),
    "tcell_inflamed": (1.1, -0.2, 0.0),
    "checkpoint": (0.7, 0.6, 0.0),
    "myeloid": (0.0, 1.0, 0.0),
    "fibroblast_caf": (-0.1, 1.0, 0.0),
    "endothelial": (-0.1, 1.0, 0.0),
    "immune_exclusion": (-0.2, 1.1, 0.0),
    "proliferation": (0.0, 0.0, 1.0),
}


@dataclass
class SyntheticCohort:
    expr: pd.DataFrame          # genes x samples
    clinical: pd.DataFrame      # patient_id + 临床
    biomarkers: pd.DataFrame    # patient_id + 标准标志物
    morphology: pd.DataFrame | None
    labels: pd.DataFrame        # patient_id, response, os/pfs
    is_demo: bool = True


def _build_gene_list(n_genes: int, rng: np.random.Generator) -> List[str]:
    markers = sorted(set(_PROGRAM_OF_GENE))
    n_fill = max(0, n_genes - len(markers))
    fillers = [f"GENE_{i:04d}" for i in range(n_fill)]
    genes = markers + fillers
    rng.shuffle(genes)
    return genes


def _latent(n: int, rng: np.random.Generator, corr_zr: float = -0.4) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """生成潜在因子 z(免疫激活), r(耐药), g(增殖)，z 与 r 负相关。"""
    z = rng.standard_normal(n)
    r = corr_zr * z + np.sqrt(1 - corr_zr ** 2) * rng.standard_normal(n)
    g = rng.standard_normal(n)
    return z, r, g


def _expression(genes: List[str], z: np.ndarray, r: np.ndarray, g: np.ndarray,
                rng: np.random.Generator, batch_shift: float = 0.0,
                sample_names: Optional[List[str]] = None) -> pd.DataFrame:
    n = len(z)
    expr = np.zeros((len(genes), n), dtype=np.float64)
    for i, gene in enumerate(genes):
        prog = _PROGRAM_OF_GENE.get(gene)
        lz, lr, lg = _PROGRAM_LOADINGS.get(prog, (0.0, 0.0, 0.0))
        mu = batch_shift + lz * z + lr * r + lg * g
        expr[i] = mu + rng.standard_normal(n) * 0.8
    # 平移为正值并取 log2(TPM-like)
    expr = np.log2(np.abs(expr - expr.min(axis=1, keepdims=True)) + 1.0)
    df = pd.DataFrame(expr, index=genes)
    df.columns = sample_names if sample_names is not None else [f"s{j:04d}" for j in range(n)]
    return df


def _response_label(z: np.ndarray, r: np.ndarray, response_rate: float, rng) -> np.ndarray:
    s = z - 0.7 * r
    thr = np.quantile(s, 1 - response_rate)
    y = (s >= thr).astype(int)
    return y


def _clinical(patient_ids: List[str], z: np.ndarray, r: np.ndarray, rng) -> pd.DataFrame:
    n = len(patient_ids)
    df = pd.DataFrame({"patient_id": patient_ids})
    df["age"] = np.clip(60 + rng.normal(0, 12, n) + 0.1 * r, 30, 90).round(1)
    df["sex"] = rng.choice(["M", "F"], n, p=[0.7, 0.3])
    df["ecog"] = rng.choice([0, 1, 2], n, p=[0.4, 0.45, 0.15]).astype(int)
    df["ecog"] = np.clip(df["ecog"] + (rng.random(n) < 0.1).astype(int), 0, 2)
    df["smoking"] = rng.choice(["never", "former", "current"], n, p=[0.3, 0.5, 0.2])
    df["metastasis_sites"] = np.clip(rng.poisson(2, n) + (r > 0).astype(int), 0, 6)
    df["prior_platinum"] = rng.choice([0, 1], n, p=[0.35, 0.65])
    df["prior_bcg"] = rng.choice([0, 1], n, p=[0.8, 0.2])
    return df


def _biomarkers(patient_ids: List[str], z: np.ndarray, r: np.ndarray, rng) -> pd.DataFrame:
    n = len(patient_ids)
    df = pd.DataFrame({"patient_id": patient_ids})
    df["tmb"] = np.clip(5 + 3 * z + rng.normal(0, 4, n), 0, None).round(2)  # mut/Mb
    df["pdl1_ic"] = np.clip(1 + 1.2 * z + rng.normal(0, 2, n), 0, 100).round(1)  # IC%
    df["pdl1_tc"] = np.clip(1 + 0.8 * z + rng.normal(0, 5, n), 0, 100).round(1)
    df["neoantigen"] = np.clip(10 + 4 * z + rng.normal(0, 8, n), 0, None).round(1)
    # 免疫表型：inflamed ~ 高z低r；excluded/desert ~ 高r
    phen = []
    for zz, rr in zip(z, r):
        if zz > 0.3 and rr < 0.3:
            phen.append("inflamed")
        elif rr > 0.3:
            phen.append(rng.choice(["excluded", "desert"], p=[0.6, 0.4]))
        else:
            phen.append(rng.choice(["inflamed", "excluded", "desert"], p=[0.5, 0.3, 0.2]))
    df["immune_phenotype"] = phen
    return df


def _survival(patient_ids: List[str], z: np.ndarray, r: np.ndarray, rng,
              base_rate: float = 0.04, prefix: str = "os") -> pd.DataFrame:
    """指数生存：高 r / 低 z → 风险更高。带独立删失。"""
    n = len(patient_ids)
    lp = 0.8 * r - 0.5 * z
    hazard = base_rate * np.exp(lp)
    true_time = -np.log(rng.random(n) + 1e-9) / hazard
    censor_time = rng.exponential(1.0 / base_rate, n) * 2.0
    observed = np.minimum(true_time, censor_time)
    event = (true_time <= censor_time).astype(int)
    return pd.DataFrame({
        "patient_id": patient_ids,
        f"{prefix}_months": np.clip(observed, 0.1, None).round(2),
        f"{prefix}_event": event,
    })


def _morphology(patient_ids: List[str], r: np.ndarray, rng) -> pd.DataFrame:
    """TCGA-BLCA 可解释形态学特征（与耐药程序 r 关联）。"""
    n = len(patient_ids)
    df = pd.DataFrame({"patient_id": patient_ids})
    df["tls_density"] = np.clip(2.0 - 0.8 * r + rng.normal(0, 1.0, n), 0, 10).round(2)
    df["tls_maturity"] = np.clip(1.5 - 0.6 * r + rng.normal(0, 1.0, n), 0, 5).round(2)
    df["tsr"] = np.clip(1.2 - 0.5 * r + rng.normal(0, 0.8, n), 0.05, 5).round(3)  # 肿瘤/间质
    df["stroma_ratio"] = np.clip(0.15 + 0.18 * r + rng.normal(0, 0.1, n), 0, 0.9).round(3)
    pattern = np.where(r > 0.3, rng.choice(["infiltrative", "expansive"], n, p=[0.3, 0.7]),
                       rng.choice(["infiltrative", "expansive", "nest"], n, p=[0.6, 0.25, 0.15]))
    df["infiltration_pattern"] = pattern
    df["invasive_front"] = np.clip(1.5 + 0.6 * r + rng.normal(0, 0.8, n), 0, 5).round(2)
    return df


def generate_train_cohort(cfg: Config) -> SyntheticCohort:
    """模拟 IMvigor210 主建模队列（带应答标签 + OS/PFS）。"""
    rng = np.random.default_rng(cfg.project.random_seed)
    demo = cfg.demo
    n = demo.n_patients_train
    ids = [f"imv_{i:04d}" for i in range(n)]
    genes = _build_gene_list(demo.n_genes, rng)
    z, r, g = _latent(n, rng)
    expr = _expression(genes, z, r, g, rng, batch_shift=0.0, sample_names=ids)
    y = _response_label(z, r, demo.response_rate, rng)
    clinical = _clinical(ids, z, r, rng)
    biomarkers = _biomarkers(ids, z, r, rng)
    os_df = _survival(ids, z, r, rng, base_rate=0.05, prefix="os")
    pfs_df = _survival(ids, z, r, rng, base_rate=0.08, prefix="pfs")
    labels = pd.DataFrame({"patient_id": ids, "response": y})
    labels = labels.merge(os_df, on="patient_id").merge(pfs_df, on="patient_id")
    return SyntheticCohort(expr=expr, clinical=clinical, biomarkers=biomarkers,
                           morphology=None, labels=labels)


def generate_external_cohort(cfg: Config, seed_offset: int = 999) -> SyntheticCohort:
    """模拟外部应答验证队列（GSE176307 量级；带轻微批次偏移）。"""
    rng = np.random.default_rng(cfg.project.random_seed + seed_offset)
    demo = cfg.demo
    n = demo.n_patients_external
    ids = [f"ext_{i:04d}" for i in range(n)]
    genes = _build_gene_list(demo.n_genes, rng)
    z, r, g = _latent(n, rng, corr_zr=-0.35)
    expr = _expression(genes, z, r, g, rng, batch_shift=0.3, sample_names=ids)  # 批次效应
    y = _response_label(z, r, 0.18, rng)
    clinical = _clinical(ids, z, r, rng)
    biomarkers = _biomarkers(ids, z, r, rng)
    labels = pd.DataFrame({"patient_id": ids, "response": y})
    return SyntheticCohort(expr=expr, clinical=clinical, biomarkers=biomarkers,
                           morphology=None, labels=labels)


def generate_tcga_cohort(cfg: Config, seed_offset: int = 777) -> SyntheticCohort:
    """模拟 TCGA-BLCA：影像-转录组配对，含形态学特征与 OS/PFS（无应答标签）。"""
    rng = np.random.default_rng(cfg.project.random_seed + seed_offset)
    demo = cfg.demo
    n = demo.n_patients_tcga
    ids = [f"tcga_{i:04d}" for i in range(n)]
    genes = _build_gene_list(demo.n_genes, rng)
    z, r, g = _latent(n, rng, corr_zr=-0.4)
    expr = _expression(genes, z, r, g, rng, batch_shift=-0.2, sample_names=ids)
    clinical = _clinical(ids, z, r, rng)
    clinical["grade"] = rng.choice(["G2", "G3"], n, p=[0.4, 0.6])
    clinical["stage"] = rng.choice(["II", "III", "IV"], n, p=[0.3, 0.45, 0.25])
    biomarkers = _biomarkers(ids, z, r, rng)
    morphology = _morphology(ids, r, rng)
    os_df = _survival(ids, z, r, rng, base_rate=0.04, prefix="os")
    pfs_df = _survival(ids, z, r, rng, base_rate=0.06, prefix="pfs")
    labels = pd.DataFrame({"patient_id": ids})
    labels = labels.merge(os_df, on="patient_id").merge(pfs_df, on="patient_id")
    return SyntheticCohort(expr=expr, clinical=clinical, biomarkers=biomarkers,
                           morphology=morphology, labels=labels)
