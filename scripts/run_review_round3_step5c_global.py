# -*- coding: utf-8 -*-
"""第 5c 步：外部队列的"全局结构—标签"检查。

GSE176307 上 9 个程序分 AUC 0.72，而同一模型在训练集内仅 0.50。
若该队列的应答标签与全局技术变量（文库大小、检出基因数、前几个主成分）相关，
则 0.72 更可能是队列层结构而非生物学信号。

输出：r3_global_structure.csv
"""
from __future__ import annotations
import sys, logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _r3_common as C

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

from bladder_ici.config import load_config
from bladder_ici.evaluation import metrics as M, bootstrap_ci
from scipy import stats

logging.basicConfig(level=logging.INFO)
cfg = load_config()
log = logging.getLogger("step5c")
OUT = C.ROOT / "outputs" / "metrics"


def to_log2cpm(expr):
    e = expr.astype(float).clip(lower=0)
    tot = e.sum(axis=0).replace(0, np.nan)
    return np.log2(e.divide(tot, axis=1) * 1e6 + 1.0)


rows = []
for cid in ["IMvigor210", "GSE176307", "GSE328930"]:
    co = C.load_cohort_cached(cid, cfg, log)
    expr = co.expr.astype(float)
    expr.index = expr.index.astype(str).str.upper()
    if expr.index.duplicated().any():
        expr = expr.groupby(level=0).mean()
    lab = co.labels.drop_duplicates("patient_id").copy()
    lab["patient_id"] = lab["patient_id"].astype(str)
    lab2 = lab.dropna(subset=["response"]).set_index("patient_id")
    cols = [c for c in expr.columns if str(c) in lab2.index]
    e = to_log2cpm(expr[cols])
    e.columns = [str(c) for c in cols]
    y = lab2.loc[e.columns, "response"].astype(int).values

    lib = np.log2(expr[cols].sum(axis=0).values + 1)
    det = (expr[cols] > 1).sum(axis=0).values.astype(float)
    mean = e.mean(axis=0).values

    Xp = e.T.values
    pcs = PCA(n_components=5, random_state=0).fit_transform(StandardScaler().fit_transform(Xp))

    for name, v in [("log2_library_size", lib), ("detected_genes", det), ("mean_log2cpm", mean)] + \
                   [(f"PC{i+1}", pcs[:, i]) for i in range(5)]:
        auc = M.binary_auc(y, v)
        # 双侧 p（Mann-Whitney）
        a, b = v[y == 1], v[y == 0]
        p = stats.mannwhitneyu(a, b, alternative="two-sided").pvalue
        rows.append({"cohort": cid, "variable": name, "n": len(y),
                     "auc": auc, "p_mannwhitney": p})

    # 5 个 PC 联合的 CV AUC
    pipe = Pipeline([("sc", StandardScaler()), ("clf", LogisticRegression(max_iter=2000, class_weight="balanced"))])
    cv = StratifiedKFold(5, shuffle=True, random_state=0)
    pp = cross_val_predict(pipe, pcs, y, cv=cv, method="predict_proba")[:, 1]
    ci = bootstrap_ci(y, pp, M.binary_auc, n_resamples=1000)
    rows.append({"cohort": cid, "variable": "PC1-5 联合(5折CV)", "n": len(y),
                 "auc": M.binary_auc(y, pp), "p_mannwhitney": np.nan})
    log.info("%s: n=%d 完成；PC1-5 联合 CV AUC=%.3f", cid, len(y), rows[-1]["auc"])

res = pd.DataFrame(rows)
res.to_csv(OUT / "r3_global_structure.csv", index=False)
piv = res.pivot(index="variable", columns="cohort", values="auc")
print("\n=== 全局变量对“应答”的 AUC（0.5=无信息）===")
print(piv.round(3).to_string())
print("\n=== 显著性（Mann-Whitney）===")
p2 = res.pivot(index="variable", columns="cohort", values="p_mannwhitney")
print(p2.round(4).to_string())
