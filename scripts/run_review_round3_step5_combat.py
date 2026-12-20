# -*- coding: utf-8 -*-
"""第 5 步：外部 AUC 0.741 的来源拆解（ComBat + 标签）。

原脚本 run_harmonized_validation.py 在**合并矩阵**上做 ComBat，且把 response 作为协变量
（cov=response）。这意味着外部队列的**应答标签**参与了特征变换。本步对照三种情形：

  A. 不做 ComBat，11 程序分直接训练/迁移（logistic，IMvigor210 训练）
  B. ComBat（batch=cohort，cov=None）
  C. ComBat（batch=cohort，cov=response）  ← 论文原设置

若 A/B 明显低于 C，则 0.741 不是"模型可迁移性"的证据，而是标签参与校正的产物。

输出：r3_combat_attribution.csv
"""
from __future__ import annotations
import sys, logging, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _r3_common as C

import numpy as np
import pandas as pd
from pycombat import Combat
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from bladder_ici.config import load_config
from bladder_ici.features.pathways import pathway_scores
from bladder_ici.evaluation import metrics as M, bootstrap_ci

logging.basicConfig(level=logging.INFO)
cfg = load_config()
log = logging.getLogger("step5")
OUT = C.ROOT / "outputs" / "metrics"

EXT = ["GSE176307", "GSE328930"]


def to_log2cpm(expr):
    e = expr.astype(float).clip(lower=0)
    tot = e.sum(axis=0).replace(0, np.nan)
    return np.log2(e.divide(tot, axis=1) * 1e6 + 1.0)


def cohort_scores(cid, common_genes):
    co = C.load_cohort_cached(cid, cfg, log)
    expr = co.expr.copy()
    expr.index = expr.index.astype(str).str.upper()
    if expr.index.duplicated().any():
        expr = expr.groupby(level=0).mean()
    expr = expr.loc[expr.index.intersection(common_genes)]
    lab = co.labels.drop_duplicates("patient_id").copy()
    lab["patient_id"] = lab["patient_id"].astype(str)
    lab2 = lab.dropna(subset=["response"]).set_index("patient_id")
    cols = [c for c in expr.columns if str(c) in lab2.index]
    e = to_log2cpm(expr[cols])
    e.columns = [str(c) for c in e.columns]
    s = pathway_scores(e).reindex([str(c) for c in cols])
    return s, lab2.loc[s.index, "response"].astype(int).values, list(s.index)


def safe_combat(Y, batches, cov=None):
    cb = Combat(mode="p")
    X = np.asarray(cb.fit_transform(Y, batches, X=cov), dtype=float)
    return np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)


exprs = {}
for cid in ["IMvigor210"] + EXT:
    co = C.load_cohort_cached(cid, cfg, log)
    e = co.expr.copy(); e.index = e.index.astype(str).str.upper()
    if e.index.duplicated().any():
        e = e.groupby(level=0).mean()
    exprs[cid] = e
common = set(exprs["IMvigor210"].index)
for cid in EXT:
    common &= set(exprs[cid].index)
common = sorted(common)
log.info("共享基因 %d", len(common))

S, R, P = {}, {}, {}
for cid in ["IMvigor210"] + EXT:
    S[cid], R[cid], P[cid] = cohort_scores(cid, common)
programs = list(S["IMvigor210"].columns)
print("programs:", programs)

Y = np.vstack([S[c][programs].values for c in ["IMvigor210"] + EXT]).astype(float)
batches = np.concatenate([[c] * len(S[c]) for c in ["IMvigor210"] + EXT])
resp = np.concatenate([R[c] for c in ["IMvigor210"] + EXT])
Y = np.nan_to_num(Y, nan=0.0)

variants = {
    "no_combat": Y,
    "combat_cov_none": safe_combat(Y, batches, cov=None),
    "combat_cov_response": safe_combat(Y, batches, cov=resp.reshape(-1, 1)),
}

# 切回各队列
def split(mat):
    out, i = {}, 0
    for c in ["IMvigor210"] + EXT:
        n = len(S[c])
        out[c] = pd.DataFrame(mat[i:i + n], columns=programs, index=P[c])
        i += n
    return out

rows = []
for name, mat in variants.items():
    parts = split(mat)
    tr = parts["IMvigor210"]
    sc = StandardScaler().fit(tr.values)
    clf = LogisticRegression(max_iter=3000, class_weight="balanced").fit(sc.transform(tr.values), R["IMvigor210"])
    for cid in EXT:
        te = parts[cid]
        p = clf.predict_proba(sc.transform(te.values))[:, 1]
        y = R[cid]
        ci = bootstrap_ci(y, p, M.binary_auc, n_resamples=2000)
        rows.append({"variant": name, "cohort": cid, "n": len(y), "n_resp": int(y.sum()),
                     "auc": M.binary_auc(y, p), "auc_lo": ci["lower"], "auc_hi": ci["upper"]})
        log.info("%-22s %-10s AUC=%.3f (%.3f-%.3f)", name, cid, rows[-1]["auc"],
                 ci["lower"], ci["upper"])

res = pd.DataFrame(rows)
res.to_csv(OUT / "r3_combat_attribution.csv", index=False)
json.dump(res.round(4).to_dict("records"),
          open(OUT / "r3_combat_attribution.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
print("\n=== 外部 AUC 的来源拆解 ===")
print(res.round(3).to_string(index=False))
