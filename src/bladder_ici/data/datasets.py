"""数据集加载器：真实数据优先，缺失时回退到合成演示数据。"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import pandas as pd

from ..config import Config
from ..utils import paths
from . import preprocess, synthetic


@dataclass
class Cohort:
    id: str
    role: str
    expr: pd.DataFrame            # 行=基因, 列=样本（log2 尺度）
    clinical: pd.DataFrame        # 含 patient_id
    biomarkers: pd.DataFrame      # 含 patient_id
    labels: pd.DataFrame          # 含 patient_id 与 response/os/pfs
    morphology: Optional[pd.DataFrame] = None
    is_demo: bool = False
    source: str = ""


def _find_file(directory: Path, candidates: List[str]) -> Optional[Path]:
    for name in candidates:
        p = directory / name
        if p.exists():
            return p
    return None


def _read_real(dataset_id: str, cfg: Config) -> Optional[Cohort]:
    """尝试从 data/raw/<id>/ 读取真实数据；文件不全则返回 None。"""
    raw = paths.data_dir("raw", dataset_id)
    if not raw.exists():
        return None
    expr_file = _find_file(raw, ["expression.parquet", "expression.csv", "expression.tsv",
                                 "expr.parquet", "expr.csv"])
    if expr_file is None:
        return None
    expr = pd.read_parquet(expr_file) if expr_file.suffix == ".parquet" else pd.read_csv(expr_file, sep="\t" if expr_file.suffix == ".tsv" else ",")
    # 约定：第一列为基因 symbol
    if expr.columns[0] not in (expr.columns):
        pass
    if pd.api.types.is_string_dtype(expr.iloc[:, 0]) or expr.columns[0].lower() in ("gene", "symbol", "genesymbol"):
        expr = expr.set_index(expr.columns[0])
    expr.index = [str(g).upper() for g in expr.index]
    expr = preprocess.log_normalize(expr)

    def _read_optional(name):
        f = _find_file(raw, [f"{name}.csv", f"{name}.parquet"])
        if f is None:
            return None
        return pd.read_parquet(f) if f.suffix == ".parquet" else pd.read_csv(f)

    clinical = _read_optional("clinical")
    biomarkers = _read_optional("biomarkers")
    morphology = _read_optional("morphology")
    labels = _read_optional("labels")
    if clinical is None or labels is None:
        return None
    # 统一 patient_id / 样本列为字符串，避免后续 merge 时 int64 与 str 类型冲突
    # （CSV 中纯数字 patient_id 会被 pandas 推断为 int64，而表达列名恒为 str）
    for _df in (clinical, biomarkers, morphology, labels):
        if _df is not None and "patient_id" in _df.columns:
            _df["patient_id"] = _df["patient_id"].astype(str)
    expr.columns = [str(c) for c in expr.columns]
    if biomarkers is None:
        biomarkers = pd.DataFrame({"patient_id": clinical["patient_id"]})
    return Cohort(id=dataset_id, role="unknown", expr=expr, clinical=clinical,
                  biomarkers=biomarkers, labels=labels, morphology=morphology,
                  is_demo=False, source=f"file:{raw}")


def _from_synthetic(role: str, cfg: Config) -> synthetic.SyntheticCohort:
    if role == "train":
        return synthetic.generate_train_cohort(cfg)
    if role in ("external_response", "cross_cancer"):
        return synthetic.generate_external_cohort(cfg)
    if role in ("pathology_prognosis", "external_prognosis", "external_survival"):
        return synthetic.generate_tcga_cohort(cfg)
    raise ValueError(f"合成演示数据不支持角色: {role}（单细胞/空间需真实数据）")


def load_cohort(dataset_id: str, cfg: Config, log: Optional[logging.Logger] = None) -> Cohort:
    """加载单个队列。真实数据优先；否则 demo 模式生成合成数据并标注 [DEMO]。"""
    real = _read_real(dataset_id, cfg)
    if real is not None:
        # 用注册表补全 role
        real.role = next((d.role for d in cfg.datasets if d.id == dataset_id), real.role)
        return real
    if cfg.is_demo():
        role = next((d.role for d in cfg.datasets if d.id == dataset_id), "train")
        if role in ("singlecell_reference", "spatial"):
            raise FileNotFoundError(
                f"[DEMO] 数据集 {dataset_id}（{role}）无合成替代，需从 GEO 下载真实数据放入 "
                f"{paths.data_dir('raw', dataset_id)}")
        syn = _from_synthetic(role, cfg)
        if log:
            log.warning("[DEMO] 数据集 %s 使用合成演示数据（角色=%s），仅用于管线自检。", dataset_id, role)
        return Cohort(id=dataset_id, role=role, expr=syn.expr, clinical=syn.clinical,
                      biomarkers=syn.biomarkers, labels=syn.labels, morphology=syn.morphology,
                      is_demo=True, source="synthetic")
    raise FileNotFoundError(
        f"未找到数据集 {dataset_id} 的真实数据，且 demo 模式已关闭。"
        f"请将数据放入 {paths.data_dir('raw', dataset_id)} 或开启 demo.enabled。")


def load_response_datasets(cfg: Config, log: Optional[logging.Logger] = None
                           ) -> Tuple[Cohort, List[Cohort]]:
    """加载主建模队列（train）与全部外部应答验证队列。"""
    from .registry import by_role, load_registry
    registry = load_registry(cfg)
    train_ds = by_role(registry, "train")
    if not train_ds:
        raise ValueError("配置中缺少 role=train 的应答建模队列")
    train = load_cohort(train_ds[0].id, cfg, log)
    external = []
    for ds in by_role(registry, "external_response"):
        try:
            external.append(load_cohort(ds.id, cfg, log))
        except FileNotFoundError as e:
            if log:
                log.warning("跳过外部队列 %s：%s", ds.id, e)
    return train, external
