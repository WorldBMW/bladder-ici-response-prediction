# -*- coding: utf-8 -*-
"""为表 4 的对比方法补 95% CI（1000 次 bootstrap，病人级重采样）。"""
import sys, warnings
warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
sys.path.insert(0, str(ROOT / "pipelines"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.stdout.reconfigure(encoding="utf-8")

import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.features import ssgsea
from bladder_ici.features.gene_sets import GENE_SETS
from bladder_ici.utils import logging as blog

import run_published_comparison as RPC   # 复用 IMPRES / Teff / TIDE 定义

OUT_M = ROOT / "results" / "metrics"
RNG = np.random.default_rng(20261219)
NBOOT = 1000


def auc_ci(y, s, nboot=NBOOT):
    y = np.asarray(y); s = np.asarray(s, dtype=float)
    mask = ~np.isnan(s)
    y, s = y[mask], s[mask]
    if len(np.unique(y)) < 2:
        return np.nan, np.nan, np.nan, np.nan, np.nan, np.nan
    auc = roc_auc_score(y, s); ap = average_precision_score(y, s)
    n = len(y)
    aa, pp = [], []
    for _ in range(nboot):
        idx = RNG.integers(0, n, n)
        if len(np.unique(y[idx])) < 2:
            continue
        aa.append(roc_auc_score(y[idx], s[idx]))
        pp.append(average_precision_score(y[idx], s[idx]))
    lo, hi = np.percentile(aa, [2.5, 97.5])
    plo, phi = np.percentile(pp, [2.5, 97.5])
    return auc, ap, lo, hi, plo, phi, n


def main():
    log = blog.get_logger(demo=False)
    cfg = load_config()

    base = pd.read_csv(OUT_M / "response_oof.csv")
    base["patient_id"] = base["patient_id"].astype(str)
    patients = list(base["patient_id"])
    y = base["y"].astype(int).values
    log.info("基准 n=%d 应答率=%.3f", len(patients), y.mean())

    train = load_cohort("IMvigor210", cfg, log)
    expr = train.expr
    expr_lin = np.power(2.0, expr) - 1.0 if expr.max().max() <= 50 else expr.copy()

    # 单标志物：直接从 biomarkers 表取逐例值
    bio = train.biomarkers.copy()
    bio["patient_id"] = bio["patient_id"].astype(str)
    bio = bio.set_index("patient_id")
    log.info("biomarkers 列: %s", list(bio.columns)[:15])

    scores = {}
    scores["本研究 full_model (OOF)"] = dict(zip(base["patient_id"], base["prob"]))
    for col, label in [("tmb", "TMB"), ("pdl1_ic", "PD-L1 IC")]:
        if col in bio.columns:
            scores[label] = bio[col].to_dict()

    # IMPRES 线性空间
    impres_lin, used = RPC.impres_score(expr_lin)
    scores["IMPRES"] = impres_lin.to_dict()
    # IMPRES log 空间
    idx_set = set(expr.index)
    diffs = []
    for g1, g2 in RPC.IMPRES_PAIRS:
        a = RPC.resolve_gene(g1, idx_set); b = RPC.resolve_gene(g2, idx_set)
        if a and b:
            diffs.append(expr.loc[a] - expr.loc[b])
    scores["IMPRES (log-space)"] = pd.concat(diffs, axis=1).mean(axis=1).to_dict()

    # ssGSEA 签名
    sets = {k: RPC.CUSTOM_SETS[k] for k in RPC.CUSTOM_SETS}
    if "Tcell_inflamed" in GENE_SETS:
        sets["Tcell_inflamed"] = GENE_SETS["Tcell_inflamed"]
    sig = ssgsea(expr, gene_sets=sets, min_size=3).T
    for c in sig.columns:
        scores[f"{c} (ssGSEA)"] = sig[c].to_dict()
    log.info("IMPRES 命中 %d/%d 对；签名列 %s", len(used), len(RPC.IMPRES_PAIRS), list(sig.columns))

    rows = []
    for name, m in scores.items():
        s = np.array([m.get(p, np.nan) for p in patients], dtype=float)
        auc, ap, lo, hi, plo, phi, n = auc_ci(y, s)
        rows.append(dict(method=name, n=n, auc=auc, ap=ap,
                         auc_lo=lo, auc_hi=hi, ap_lo=plo, ap_hi=phi))
        log.info("%-28s n=%d AUC=%.3f (%.3f-%.3f) AP=%.3f", name, n, auc, lo, hi, ap)

    df = pd.DataFrame(rows).sort_values("auc", ascending=False).reset_index(drop=True)
    df.to_csv(OUT_M / "published_comparison_ci.csv", index=False, encoding="utf-8-sig")
    print(df.round(3).to_string(index=False))
    print("saved", OUT_M / "published_comparison_ci.csv")


if __name__ == "__main__":
    main()
