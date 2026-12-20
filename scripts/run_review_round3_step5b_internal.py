# -*- coding: utf-8 -*-
"""第 5b 步：同一套程序分在训练集内的 CV AUC 到底是多少？

外部队列（GSE176307, n=87）上 9 个程序分的 logistic 得到 AUC≈0.72，
而论文训练集内 pathway_only 只有 0.509。若训练集内 CV 也接近 0.7，
则"程序分无判别力"是建模口径（11 个共线特征 + 选择器）造成的，而非数据本身没有信号。

输出：r3_pathway_internal_cv.csv
"""
from __future__ import annotations
import sys, logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _r3_common as C

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import SelectKBest, f_classif

from bladder_ici.config import load_config
from bladder_ici.features.pathways import pathway_scores
from bladder_ici.evaluation import metrics as M
from bladder_ici.evaluation import bootstrap_ci

logging.basicConfig(level=logging.INFO)
cfg = load_config()
log = logging.getLogger("step5b")
OUT = C.ROOT / "outputs" / "metrics"


def to_log2cpm(expr):
    e = expr.astype(float).clip(lower=0)
    tot = e.sum(axis=0).replace(0, np.nan)
    return np.log2(e.divide(tot, axis=1) * 1e6 + 1.0)


co = C.load_cohort_cached("IMvigor210", cfg, log)
expr = co.expr.copy()
expr.index = expr.index.astype(str).str.upper()
if expr.index.duplicated().any():
    expr = expr.groupby(level=0).mean()
lab = co.labels.drop_duplicates("patient_id").copy()
lab["patient_id"] = lab["patient_id"].astype(str)
lab2 = lab.dropna(subset=["response"]).set_index("patient_id")
expr = expr[[c for c in expr.columns if str(c) in lab2.index]]

s9 = pathway_scores(to_log2cpm(expr))
s9.index = s9.index.astype(str)
y = lab2.loc[s9.index, "response"].astype(int).values
print("n=%d, resp=%d, programs=%s" % (len(y), y.sum(), list(s9.columns)))

# 论文口径的 11 特征（9 程序 + 2 综合分）
s11 = s9.copy()
s11["resistance_score"] = s9[["myeloid", "fibroblast_caf", "endothelial", "immune_exclusion"]].mean(axis=1) \
    - s9[["immune_effector", "apm"]].mean(axis=1)
s11["response_score"] = s9[["immune_effector", "apm", "tcell_inflamed"]].mean(axis=1)

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=int(cfg.project.random_seed) % 2**32)
rows = []
for name, df, pipe in [
    ("9程序(logit)", s9, Pipeline([("sc", StandardScaler()), ("clf", LogisticRegression(max_iter=3000, class_weight="balanced"))])),
    ("11特征(logit)", s11, Pipeline([("sc", StandardScaler()), ("clf", LogisticRegression(max_iter=3000, class_weight="balanced"))])),
    ("11特征(选择+logit)", s11, Pipeline([("sc", StandardScaler()), ("feat", SelectKBest(f_classif, k=10)),
                                    ("clf", LogisticRegression(max_iter=3000, class_weight="balanced"))])),
    ("单特征:resistance", s11[["resistance_score"]], Pipeline([("sc", StandardScaler()),
                                                        ("clf", LogisticRegression(max_iter=3000, class_weight="balanced"))])),
]:
    p = cross_val_predict(pipe, df.values, y, cv=cv, method="predict_proba")[:, 1]
    ci = bootstrap_ci(y, p, M.binary_auc, n_resamples=2000)
    rows.append({"model": name, "n_features": df.shape[1], "auc": M.binary_auc(y, p),
                 "auc_lo": ci["lower"], "auc_hi": ci["upper"]})
    log.info("%-22s k=%2d AUC=%.3f (%.3f-%.3f)", name, df.shape[1], rows[-1]["auc"],
             ci["lower"], ci["upper"])

res = pd.DataFrame(rows)
res.to_csv(OUT / "r3_pathway_internal_cv.csv", index=False)
print("\n=== 训练集内 5 折 CV ===")
print(res.round(3).to_string(index=False))

# 与外部队列同口径比较：9 程序模型在训练集 CV vs 外部
print("\n提示：外部队列同口径（9 程序 logistic）GSE176307 AUC≈0.72")
