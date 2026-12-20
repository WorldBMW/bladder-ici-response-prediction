# -*- coding: utf-8 -*-
"""第 2 步：方差分解——程序分有多少变异可由细胞组成（8 条谱系评分）解释。

对每个程序（9 基础程序 + 2 综合分）：
  R² = 8 条谱系 marker 评分对其回归的决定系数（含 1000 次 bootstrap CI）
  标准化 β（每 1 SD 谱系评分）
另给"仅上皮"的单变量 R² 作为对照，以及调整 R²。

输出：outputs/metrics/r3_variance_decomposition.csv
      outputs/metrics/r3_variance_decomposition_beta.csv
"""
from __future__ import annotations
import sys, logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _r3_common as C

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

logging.basicConfig(level=logging.INFO)
cfg = C.load_config()
log = logging.getLogger("step2")
OUT = C.ROOT / "outputs" / "metrics"
rng = np.random.default_rng(20261220)

COHORTS = ["IMvigor210", "TCGA_BLCA", "GSE32894"]


def scores_for(cid):
    c = C.load_cohort_cached(cid, cfg, log)
    from bladder_ici.features import pathway_scores
    pw = pathway_scores(c.expr)
    pw["resistance_score"] = pw[["myeloid", "fibroblast_caf", "endothelial", "immune_exclusion"]].mean(axis=1) \
        - pw[["immune_effector", "apm"]].mean(axis=1)
    pw["response_score"] = pw[["immune_effector", "apm", "tcell_inflamed"]].mean(axis=1)
    lin = C.lineage_scores(c.expr)
    df = pw.join(lin, how="inner").dropna()
    return c, df


def r2_boot(X, y, n_boot=1000):
    m = LinearRegression().fit(X, y)
    r2 = m.score(X, y)
    n, p = X.shape
    adj = 1 - (1 - r2) * (n - 1) / (n - p - 1)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        Xb, yb = X[idx], y[idx]
        if np.linalg.matrix_rank(np.c_[np.ones(len(Xb)), Xb]) < p + 1:
            continue
        vals.append(LinearRegression().fit(Xb, yb).score(Xb, yb))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return r2, adj, lo, hi


rows, brow = [], []
for cid in COHORTS:
    c, df = scores_for(cid)
    lin_cols = list(C.LINEAGE_SETS.keys())
    lin_cols = [x for x in lin_cols if x in df.columns]
    Zd = (df[lin_cols] - df[lin_cols].mean()) / df[lin_cols].std(ddof=0)
    for prog in C.PROGRAMS:
        y = df[prog].values
        X = Zd.values
        r2, adj, lo, hi = r2_boot(X, y)
        # 仅上皮
        epi = df[["Epithelial"]].values
        r2_epi = LinearRegression().fit(epi, y).score(epi, y)
        rows.append({"cohort": cid, "n": int(len(df)), "program": prog,
                     "r2_lineage8": r2, "r2_adj": adj, "r2_lo": lo, "r2_hi": hi,
                     "r2_epithelial_only": r2_epi})
        m = LinearRegression().fit(X, y)
        ys = (y - y.mean()) / y.std(ddof=0)
        ms = LinearRegression().fit(X, ys)
        for j, g in enumerate(lin_cols):
            brow.append({"cohort": cid, "program": prog, "lineage": g,
                         "std_beta": float(ms.coef_[j])})
    log.info("%s: n=%d 完成", cid, len(df))

dec = pd.DataFrame(rows)
beta = pd.DataFrame(brow)
dec.to_csv(OUT / "r3_variance_decomposition.csv", index=False)
beta.to_csv(OUT / "r3_variance_decomposition_beta.csv", index=False)

piv = dec.pivot(index="program", columns="cohort", values="r2_lineage8").round(3)
print("\n=== R²（8 条谱系评分 → 程序分）===")
print(piv.to_string())
print("\n=== 调整 R²（IMvigor210）===")
print(dec[dec.cohort == "IMvigor210"][["program", "r2_lineage8", "r2_adj", "r2_lo", "r2_hi",
                                       "r2_epithelial_only"]].round(3).to_string(index=False))
print("\n=== resistance_score 的标准化 β ===")
print(beta[beta.program == "resistance_score"].pivot(index="lineage", columns="cohort",
                                                     values="std_beta").round(3).to_string())
