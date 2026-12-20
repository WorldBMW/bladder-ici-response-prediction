# -*- coding: utf-8 -*-
"""F + H: 11 shared pathway programs as the primary external transport analysis.

Design
------
* Feature space: the 11 ssGSEA pathway programs (no clinical, no biomarker, no
  zero filling). These are the only features available in every external cohort.
* Training: IMvigor210 (n=298). Applied unchanged to each external cohort.
* Three harmonisation settings: none, ComBat(cov=None), ComBat(cov=response).
* Secondary analysis: leave-one-cohort-out. Train on one cohort, test on each of
  the others, to see whether transport works in any direction.
* Cohorts: GSE176307 (bladder, n=87), GSE328930 (bladder DUTRENEO, n=63),
  GSE78220 (melanoma, n=27).

Outputs: results/metrics/FH_transport_matrix.csv / .json
"""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
for p in (str(ROOT), str(ROOT / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np
import pandas as pd
from pycombat import Combat
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold

from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.features.pathways import pathway_scores
from bladder_ici.evaluation import metrics as M, bootstrap_ci

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("FH")
cfg = load_config()
OUT = ROOT / "results" / "metrics"

COHORTS = ["IMvigor210", "GSE176307", "GSE328930", "GSE78220"]
EXTERNAL = ["GSE176307", "GSE328930", "GSE78220"]
PROGRAMS = ["immune_effector", "apm", "checkpoint", "myeloid", "fibroblast_caf",
            "endothelial", "immune_exclusion", "tcell_inflamed", "proliferation",
            "resistance_score", "response_score"]


def to_log2cpm(expr: pd.DataFrame) -> pd.DataFrame:
    e = expr.astype(float).clip(lower=0)
    tot = e.sum(axis=0).replace(0, np.nan)
    return np.log2(e.divide(tot, axis=1) * 1e6 + 1.0)


def prep(cid: str):
    co = load_cohort(cid, cfg, log)
    expr = co.expr.copy()
    expr.index = expr.index.astype(str).str.upper()
    if expr.index.duplicated().any():
        expr = expr.groupby(level=0).mean()
    lab = co.labels.drop_duplicates("patient_id").copy()
    lab["patient_id"] = lab["patient_id"].astype(str)
    lab = lab.dropna(subset=["response"]).set_index("patient_id")
    cols = [c for c in expr.columns if str(c) in lab.index]
    return expr, [str(c) for c in cols], lab


exprs, ids, labs = {}, {}, {}
for cid in COHORTS:
    exprs[cid], ids[cid], labs[cid] = prep(cid)
    log.info("%-10s patients=%d  genes=%d", cid, len(ids[cid]), exprs[cid].shape[0])

common = set(exprs[COHORTS[0]].index)
for cid in COHORTS[1:]:
    common &= set(exprs[cid].index)
common = sorted(common)
log.info("shared genes across all four cohorts: %d", len(common))

S, R = {}, {}
for cid in COHORTS:
    e = to_log2cpm(exprs[cid].loc[common, ids[cid]])
    sc = pathway_scores(e)
    sc = sc.reindex(ids[cid])
    sc["resistance_score"] = sc[["myeloid", "fibroblast_caf", "endothelial",
                                 "immune_exclusion"]].mean(axis=1) \
        - sc[["immune_effector", "apm"]].mean(axis=1)
    sc["response_score"] = sc[["immune_effector", "apm", "tcell_inflamed"]].mean(axis=1)
    S[cid] = sc[PROGRAMS].astype(float)
    R[cid] = labs[cid].loc[sc.index, "response"].astype(int).values
    log.info("%-10s programs done  responders=%d/%d", cid, R[cid].sum(), len(R[cid]))


def safe_combat(Y, batches, cov=None):
    X = np.asarray(Combat(mode="p").fit_transform(Y, batches, X=cov), dtype=float)
    return np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)


Y = np.vstack([S[c].values for c in COHORTS]).astype(float)
batches = np.concatenate([[c] * len(S[c]) for c in COHORTS])
resp = np.concatenate([R[c] for c in COHORTS])
Y = np.nan_to_num(Y, nan=0.0)
VARIANTS = {"no_combat": Y,
            "combat_cov_none": safe_combat(Y, batches, cov=None),
            "combat_cov_response": safe_combat(Y, batches, cov=resp.reshape(-1, 1))}


def split(mat):
    out, i = {}, 0
    for c in COHORTS:
        n = len(S[c])
        out[c] = pd.DataFrame(mat[i:i + n], columns=PROGRAMS, index=S[c].index)
        i += n
    return out


def fit_predict(tr_x, tr_y, te_x):
    sc = StandardScaler().fit(tr_x)
    clf = LogisticRegression(max_iter=5000, class_weight="balanced").fit(sc.transform(tr_x), tr_y)
    return clf.predict_proba(sc.transform(te_x))[:, 1]


rows = []
for name, mat in VARIANTS.items():
    parts = split(mat)
    # primary: train on the trial cohort, test on each external cohort
    for cid in EXTERNAL:
        p = fit_predict(parts["IMvigor210"].values, R["IMvigor210"], parts[cid].values)
        ci = bootstrap_ci(R[cid], p, M.binary_auc, n_resamples=2000)
        rows.append({"analysis": "train_IMvigor210", "variant": name, "train": "IMvigor210",
                     "test": cid, "n": len(R[cid]), "n_resp": int(R[cid].sum()),
                     "auc": float(M.binary_auc(R[cid], p)),
                     "auc_lo": float(ci["lower"]), "auc_hi": float(ci["upper"]),
                     "auprc": float(M.average_precision(R[cid], p))
                     if hasattr(M, "average_precision") else np.nan})
    # secondary: leave-one-cohort-out among the three external cohorts
    for tr in EXTERNAL:
        for te in EXTERNAL:
            if tr == te:
                continue
            p = fit_predict(parts[tr].values, R[tr], parts[te].values)
            ci = bootstrap_ci(R[te], p, M.binary_auc, n_resamples=2000)
            rows.append({"analysis": "leave_one_cohort_out", "variant": name, "train": tr,
                         "test": te, "n": len(R[te]), "n_resp": int(R[te].sum()),
                         "auc": float(M.binary_auc(R[te], p)),
                         "auc_lo": float(ci["lower"]), "auc_hi": float(ci["upper"]),
                         "auprc": float(M.average_precision(R[te], p))
                         if hasattr(M, "average_precision") else np.nan})
    log.info("variant %s done", name)

# internal 5x5 OOF of the same 11-feature logistic model (for the gap statement)
tr = S["IMvigor210"].values
y = R["IMvigor210"]
oof = np.zeros(len(y))
for seed in (42, 43, 44, 45, 46):
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    for a, b in skf.split(tr, y):
        oof[b] += fit_predict(tr[a], y[a], tr[b]) / 5
internal_auc = float(M.binary_auc(y, oof))
log.info("internal OOF AUC (11 features, logistic): %.3f", internal_auc)

res = pd.DataFrame(rows)
res.to_csv(OUT / "FH_transport_matrix.csv", index=False)
json.dump({"internal_oof_auc": internal_auc,
           "n_shared_genes": len(common),
           "n": {c: int(len(R[c])) for c in COHORTS},
           "n_resp": {c: int(R[c].sum()) for c in COHORTS},
           "records": res.round(4).to_dict("records")},
          open(OUT / "FH_transport_matrix.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

pd.set_option("display.width", 200)
print("\n=== primary: train IMvigor210 -> external ===")
print(res[res.analysis == "train_IMvigor210"][
    ["variant", "test", "n", "n_resp", "auc", "auc_lo", "auc_hi", "auprc"]].round(3).to_string(index=False))
print("\n=== leave-one-cohort-out ===")
print(res[res.analysis == "leave_one_cohort_out"][
    ["variant", "train", "test", "n", "auc", "auc_lo", "auc_hi"]].round(3).to_string(index=False))
print("\ninternal OOF AUC %.3f | shared genes %d" % (internal_auc, len(common)))
