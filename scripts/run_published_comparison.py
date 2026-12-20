"""审稿意见 P1-B：与已发表 ICI 应答预测方法对比（同队列 IMvigor210, n=298 可评估）。
对比对象：
  - IMPRES（Auslander 2018，权威 15 基因对，来自官方 MATLAB 参考文件解码）
  - Teff 签名（T-effector, Roh/Mariathasan）
  - TIDE-exclusion 签名（CAF+M2+MDSC，来自 TIDE 发表基因集，ssGSEA）
  - T-cell-inflamed 签名（Ayers 2017，本项目已有 GENE_SETS）
  - TMB、PD-L1 IC（已在特征表）
  - 本研究 full_model OOF（基准对比）
输出: outputs/metrics/published_comparison.csv + outputs/figures/published_comparison.png
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score

PIPE = Path(__file__).resolve().parents[1] / "pipelines"
sys.path.insert(0, str(PIPE))
import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.features import ssgsea
from bladder_ici.features.gene_sets import GENE_SETS
from bladder_ici.utils import io, logging as blog

ROOT = Path(__file__).resolve().parents[1]
OUT_M = ROOT / "outputs" / "metrics"
OUT_F = ROOT / "outputs" / "figures"

# IMPRES 权威 15 基因对（g1/g2，score = mean(GE_g1 / GE_g2)），来自官方 CPall.mat/FEATS.mat 解码
IMPRES_PAIRS = [
    ("CD274", "C10orf54"),   # C10orf54 = VSIR/VISTA
    ("CD86", "CD200"),
    ("CD40", "CD274"),
    ("CD28", "CD276"),
    ("CD40", "CD28"),
    ("TNFRSF14", "CD86"),
    ("CD27", "PDCD1"),
    ("CD28", "CD86"),
    ("CD40", "CD80"),
    ("CD40", "PDCD1"),
    ("CD80", "TNFSF9"),
    ("CD86", "HAVCR2"),
    ("CD86", "TNFSF4"),
    ("CTLA4", "TNFSF4"),
    ("PDCD1", "TNFSF4"),
]
# 别名解析（IMvigor210 可能用 VSIR 而非 C10orf54）
ALIAS = {"C10orf54": ["VSIR", "VISTA", "C10ORF54"],
         "PDCD1LG2": ["PDCD1LG2", "CD273"]}

CUSTOM_SETS = {
    # Teff / T-effector (Roh 2017, Mariathasan 2018 IMvigor210)
    "Teff": ["CD8A", "GZMA", "GZMB", "PRF1", "IFNG", "CXCL9", "CXCL10", "TBX21", "EOMES"],
    # TIDE exclusion signature (Jiang 2018): CAF + M2 TAM + MDSC
    "TIDE_exclusion": ["FAP", "PDPN", "COL1A1", "COL1A2", "ACTA2", "THY1", "PDGFRB",
                       "CD163", "MRC1", "MSR1", "TGFB1", "IL10",
                       "S100A8", "S100A9", "CXCR4", "ITGAM", "S100A12"],
}


def resolve_gene(g, expr_index):
    if g in expr_index:
        return g
    for a in ALIAS.get(g, [g]):
        if a in expr_index:
            return a
    return None


def impres_score(expr_lin):
    """expr_lin: DataFrame genes x samples, 线性表达。返回 Series IMPRES score."""
    idx = set(expr_lin.index)
    ratios = []
    used = []
    for g1, g2 in IMPRES_PAIRS:
        a = resolve_gene(g1, idx)
        b = resolve_gene(g2, idx)
        if a is None or b is None:
            continue
        r = expr_lin.loc[a] / (expr_lin.loc[b].replace(0, np.nan))
        ratios.append(r)
        used.append((g1, g2))
    mat = pd.concat(ratios, axis=1)
    score = mat.mean(axis=1)
    score.name = "IMPRES"
    return score, used


def auc_ap(y, s):
    mask = ~np.isnan(s)
    yy = np.asarray(y)[mask]; ss = np.asarray(s)[mask]
    if len(np.unique(yy)) < 2:
        return np.nan, np.nan
    return roc_auc_score(yy, ss), average_precision_score(yy, ss)


def main():
    log = blog.get_logger(demo=False)
    cfg = load_config()
    log.info("===== P1-B: 与已发表方法对比（IMvigor210, 同 298 例）=====")

    # 基准对齐：response_oof.csv 的 298 例（与 full_model 评估完全一致）
    base = pd.read_csv(OUT_M / "response_oof.csv")
    base["patient_id"] = base["patient_id"].astype(str)
    y_map = dict(zip(base["patient_id"], base["y"].astype(int)))
    full_oof = dict(zip(base["patient_id"], base["prob"]))
    log.info("基准 n=%d, 应答率=%.3f", len(base), base["y"].mean())

    train = load_cohort("IMvigor210", cfg, log)
    expr = train.expr  # genes x samples, log2(x+1)
    # 还原线性表达（log_normalize 对 count 尺度做了 log2）
    if expr.max().max() <= 50:
        expr_lin = np.power(2.0, expr) - 1.0
    else:
        expr_lin = expr.copy()
    log.info("expr shape=%s, max(lin)=%.1f", expr_lin.shape, expr_lin.max().max())

    # IMPRES
    impres, used = impres_score(expr_lin)
    log.info("IMPRES 命中 %d/%d 对: %s", len(used), len(IMPRES_PAIRS),
             ", ".join(f"{a}/{b}" for a, b in used))

    # ssGSEA 签名（用 log2 表达，与项目其余部分一致）
    sets = {k: CUSTOM_SETS[k] for k in CUSTOM_SETS}
    if "Tcell_inflamed" in GENE_SETS:
        sets["Tcell_inflamed"] = GENE_SETS["Tcell_inflamed"]
    sig = ssgsea(expr, gene_sets=sets, min_size=3).T  # samples x signatures

    # 对齐到 298 基准病人
    def to_map(series):
        s = series.copy()
        s.index = s.index.astype(str)
        return s.to_dict()

    rows = []
    patients = list(base["patient_id"])
    y = np.array([y_map[p] for p in patients])

    comparators = {
        "本研究 full_model (OOF)": np.array([full_oof[p] for p in patients]),
        "IMPRES": np.array([to_map(impres).get(p, np.nan) for p in patients]),
        "TMB": None,  # 从特征表取
        "PD-L1 IC": None,
    }
    for sig_name in sig.columns:
        m = to_map(sig[sig_name])
        comparators[f"{sig_name} (ssGSEA)"] = np.array([m.get(p, np.nan) for p in patients])

    # IMPRES-log：在 log2 表达空间计算（差值 = log2 比值，长度/文库大小无关，
    # 与官方在线性标准化表达上的比值在排序上高度一致），作为稳健对照
    idx_set = set(expr.index)
    log_diffs = []
    for g1, g2 in IMPRES_PAIRS:
        a = resolve_gene(g1, idx_set); b = resolve_gene(g2, idx_set)
        if a is None or b is None:
            continue
        log_diffs.append(expr.loc[a] - expr.loc[b])
    impres_log = pd.concat(log_diffs, axis=1).mean(axis=1)
    impres_log.name = "IMPRES"
    m = to_map(impres_log)
    comparators["IMPRES (log-space)"] = np.array([m.get(p, np.nan) for p in patients])

    # 取 TMB / PD-L1 IC：直接读主模型对比 CSV（同 298 例评估，最可靠）
    rmc = pd.read_csv(OUT_M / "response_model_comparison.csv")
    for tag, label in [("single_tmb", "TMB"), ("single_pdl1_ic", "PD-L1 IC")]:
        r = rmc[rmc["tag"] == tag]
        if len(r):
            r = r.iloc[0]
            # 构造一个仅用于报数的占位（不逐患者），在 AUC 计算时用同 y
            comparators[label] = np.full(len(patients), np.nan)
            rows.append({"method": label, "n": len(patients),
                         "auc": float(r["auc"]), "ap": float(r["auprc"])})
            log.info("[%s] (from CSV) AUC=%.3f AP=%.3f", label, r["auc"], r["auprc"])
    # 从 comparators 中移除已通过 CSV 报数的占位，避免重复 NaN 计算
    for k in ["TMB", "PD-L1 IC"]:
        comparators.pop(k, None)

    for name, s in comparators.items():
        if s is None:
            log.warning("跳过 %s（无数据）", name)
            continue
        auc, ap = auc_ap(y, s)
        n = int(np.sum(~np.isnan(s)))
        rows.append({"method": name, "n": n, "auc": auc, "ap": ap})
        log.info("[%s] n=%d AUC=%.3f AP=%.3f", name, n, auc, ap)

    df = pd.DataFrame(rows).sort_values("auc", ascending=False).reset_index(drop=True)
    io.save_df(df, OUT_M / "published_comparison.csv")
    log.info("\n%s", df.to_string(index=False))

    # 图
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import _fontsetup  # 运行时注册中文字体，避免缓存导致方框
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(9, 5))
    order = df.sort_values("auc")
    colors = ["#C44E52" if m.startswith("本研究") else "#4C72B0" for m in order["method"]]
    ax.barh(order["method"], order["auc"], color=colors, alpha=0.85)
    ax.axvline(0.5, color="gray", ls="--", lw=0.8, label="随机 0.5")
    ax.set_xlabel("AUC（IMvigor210, n=298 配对）")
    for i, (m, a) in enumerate(zip(order["method"], order["auc"])):
        ax.text(a + 0.005, i, f"{a:.3f}", va="center", fontsize=9)
    ax.set_xlim(0, 0.85)
    fig.tight_layout()
    fig.savefig(OUT_F / "published_comparison.png", dpi=300)
    plt.close(fig)
    log.info("===== P1-B 完成 =====")


if __name__ == "__main__":
    main()
