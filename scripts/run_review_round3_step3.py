# -*- coding: utf-8 -*-
"""第 3 步：组成校正（残差）分析。

问题：把每个程序分对 8 条谱系评分回归后取残差（= 去掉细胞组成后的"肿瘤细胞/状态"成分），
      残差还与 ICI 应答有关吗？加了残差还能提高判别力吗？

三部分：
  A. IMvigor210 内：残差 vs 应答（单变量 logistic，OR/SD，BH）；残差单独建模 AUC；
  B. IMvigor210 内：clinical+biomarkers(28) vs +11 残差（嵌套 CV，配对 bootstrap ΔAUC）；
  C. 跨队列：在 IMvigor210 上拟合残差化与模型，直接套到 GSE176307（11 个特征全部可得，
     不涉及 0 填充），检验"组成校正后是否仍有可迁移信号"。

输出：r3_residual_response.csv / r3_residual_delta_auc.csv / r3_residual_external.csv
"""
from __future__ import annotations
import sys, logging, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _r3_common as C

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.preprocessing import StandardScaler

from bladder_ici.config import load_config
from bladder_ici.features import pathway_scores
from bladder_ici.models import ResponseExperiment
from bladder_ici.evaluation import binary_metrics, compare_models, bootstrap_ci
from bladder_ici.evaluation import metrics as M

logging.basicConfig(level=logging.INFO)
cfg = load_config()
log = logging.getLogger("step3")
OUT = C.ROOT / "outputs" / "metrics"


def cohort_scores(cid):
    c = C.load_cohort_cached(cid, cfg, log)
    pw = pathway_scores(c.expr)
    pw["resistance_score"] = pw[["myeloid", "fibroblast_caf", "endothelial", "immune_exclusion"]].mean(axis=1) \
        - pw[["immune_effector", "apm"]].mean(axis=1)
    pw["response_score"] = pw[["immune_effector", "apm", "tcell_inflamed"]].mean(axis=1)
    lin = C.lineage_scores(c.expr)
    df = pw.join(lin, how="inner").dropna()
    return c, df


def fit_residualizer(df, lin_cols):
    Z = df[lin_cols]
    mu, sd = Z.mean(), Z.std(ddof=0).replace(0, 1.0)
    Zs = (Z - mu) / sd
    models = {}
    for prog in C.PROGRAMS:
        models[prog] = LinearRegression().fit(Zs.values, df[prog].values)
    return {"mu": mu, "sd": sd, "models": models, "lin_cols": lin_cols}


def apply_residualizer(df, res):
    Zs = ((df[res["lin_cols"]] - res["mu"]) / res["sd"]).values
    out = {}
    for prog, m in res["models"].items():
        out[prog] = df[prog].values - m.predict(Zs)
    R = pd.DataFrame(out, index=df.index)
    return (R - R.mean()) / R.std(ddof=0)


# ---------- A. 残差 vs 应答（IMvigor210） ----------
c_im, df_im = cohort_scores("IMvigor210")
lin_cols = [x for x in C.LINEAGE_SETS if x in df_im.columns]
res_im = fit_residualizer(df_im, lin_cols)
R_im = apply_residualizer(df_im, res_im)

lab = c_im.labels.drop_duplicates("patient_id").set_index("patient_id")["response"]
d = R_im.join(lab, how="inner").dropna()
y = d["response"].astype(int).values
rows = []
for prog in C.PROGRAMS:
    x = d[prog].values
    lr = LogisticRegression(max_iter=1000).fit(x.reshape(-1, 1), y)
    beta = float(lr.coef_[0, 0])

    # Wald SE
    pmat = lr.predict_proba(x.reshape(-1, 1))[:, 1]
    W = np.diag(pmat * (1 - pmat))
    Xd = np.c_[np.ones(len(x)), x]
    cov = np.linalg.inv(Xd.T @ W @ Xd)
    se = float(np.sqrt(cov[1, 1]))
    z = beta / se
    rows.append({"cohort": "IMvigor210", "program": prog, "n": len(y),
                 "or_per_sd": float(np.exp(beta)), "wald_p": float(2 * stats.norm.sf(abs(z))),
                 "auc_residual": float(M.binary_auc(y, x))})
A = pd.DataFrame(rows)
from bladder_ici.analysis.multiple_testing import fdr_bh
A["fdr"] = fdr_bh(A["wald_p"].values)
A.to_csv(OUT / "r3_residual_response.csv", index=False)
print("=== A. IMvigor210 残差 vs 应答 ===")
print(A.round(4).to_string(index=False))

# ---------- B. 增量 AUC（IMvigor210） ----------
X39, y39, ids39, feats = C.build_features(c_im, cfg)
blocks = C.block_masks(feats, phenotype_in="biomarkers")
base_cols = blocks["clinical"] + blocks["biomarkers"]
res_cols = [c for c in feats if c in C.PROGRAMS]
assert set(base_cols) | set(res_cols) <= set(feats)
assert len(base_cols) + len(res_cols) == len(feats)
R_aligned = R_im.loc[ids39]

exp = ResponseExperiment(cfg, model_name="lightgbm")
r_base = exp.run(X39[base_cols], y39, ids39)
X2 = pd.concat([X39[base_cols].reset_index(drop=True), R_aligned.reset_index(drop=True)], axis=1)
X2.columns = base_cols + ["res_" + c for c in res_cols]
r_res = exp.run(X2, y39, ids39)

m1 = binary_metrics(r_base.oof["y"], r_base.oof["prob"])
m2 = binary_metrics(r_res.oof["y"], r_res.oof["prob"])


def _align(r):
    o = r.oof.copy()
    o["patient_id"] = o["patient_id"].astype(str)
    return o.drop_duplicates("patient_id").set_index("patient_id").sort_index()


ob, orr = _align(r_base), _align(r_res)
idx = ob.index.intersection(orr.index)
cmp = compare_models(ob.loc[idx, "y"].values, orr.loc[idx, "prob"].values, ob.loc[idx, "prob"].values,
                     n_resamples=2000, alpha=0.10)
cmp95 = compare_models(ob.loc[idx, "y"].values, orr.loc[idx, "prob"].values, ob.loc[idx, "prob"].values,
                       n_resamples=2000, alpha=0.05)
resid_only = ResponseExperiment(cfg, model_name="logistic").run(
    pd.DataFrame(R_aligned.values, columns=["res_" + c for c in res_cols]), y39, ids39)
m3 = binary_metrics(resid_only.oof["y"], resid_only.oof["prob"])

B = pd.DataFrame([
    {"model": "clinical+biomarkers(28)", "auc": m1["auc"], "ap": m1["auprc"]},
    {"model": "clinical+biomarkers+残差(39)", "auc": m2["auc"], "ap": m2["auprc"]},
    {"model": "仅残差(11, logit)", "auc": m3["auc"], "ap": m3["auprc"]},
])
B.to_csv(OUT / "r3_residual_delta_auc.csv", index=False)
pd.DataFrame([{"delta_auc": cmp["auc_diff"], "ci90_lo": cmp["lower"], "ci90_hi": cmp["upper"],
               "ci95_lo": cmp95["lower"], "ci95_hi": cmp95["upper"],
               "p_boot": cmp["p_value"]}]).to_csv(OUT / "r3_residual_delta_auc_ci.csv", index=False)
print("\n=== B. 组成校正后的增量 ===")
print(B.round(4).to_string(index=False))
print("ΔAUC=%+.4f 90%%CI[%+.4f,%+.4f] 95%%CI[%+.4f,%+.4f] p=%.3f"
      % (cmp["auc_diff"], cmp["lower"], cmp["upper"], cmp95["lower"], cmp95["upper"], cmp["p_value"]))

# ---------- C. 跨队列迁移（GSE176307） ----------
c_ext, df_ext = cohort_scores("GSE176307")
R_ext = apply_residualizer(df_ext, res_im)
lab_e = c_ext.labels.drop_duplicates("patient_id").set_index("patient_id")["response"]
de = R_ext.join(lab_e, how="inner").dropna()
ye = de["response"].astype(int).values

# 用 IMvigor210 全样本训练（logistic，11 残差；以及 11 原始程序分作为对照）
ids_tr = [i for i in df_im.index if i in lab.index and pd.notna(lab.loc[i])]
Xtr = R_im.loc[ids_tr]
ytr = lab.loc[ids_tr].astype(int).values
Xte = de[[c for c in C.PROGRAMS]]

sc = StandardScaler().fit(Xtr.values)
clf_res = LogisticRegression(max_iter=2000, class_weight="balanced").fit(sc.transform(Xtr.values), ytr)
p_res = clf_res.predict_proba(sc.transform(Xte.values))[:, 1]

dro = df_im[[c for c in C.PROGRAMS]].loc[Xtr.index]
sc2 = StandardScaler().fit(dro.values)
clf_raw = LogisticRegression(max_iter=2000, class_weight="balanced").fit(sc2.transform(dro.values), ytr)
p_raw = clf_raw.predict_proba(sc2.transform(de[[c for c in C.PROGRAMS]].values))[:, 1]

res_ext = pd.DataFrame([
    {"model": "残差(logit, train=IMvigor210)", "n": len(ye), "auc": M.binary_auc(ye, p_res)},
    {"model": "原始程序分(logit, train=IMvigor210)", "n": len(ye), "auc": M.binary_auc(ye, p_raw)},
])
ci_res = bootstrap_ci(ye, p_res, M.binary_auc, n_resamples=2000)
ci_raw = bootstrap_ci(ye, p_raw, M.binary_auc, n_resamples=2000)
res_ext["auc_lo"] = [ci_res["lower"], ci_raw["lower"]]
res_ext["auc_hi"] = [ci_res["upper"], ci_raw["upper"]]
res_ext.to_csv(OUT / "r3_residual_external.csv", index=False)
print("\n=== C. 外部迁移（GSE176307，无 0 填充）===")
print(res_ext.round(4).to_string(index=False))

json.dump({"delta_auc": cmp["auc_diff"], "ci90": [cmp["lower"], cmp["upper"]],
           "ci95": [cmp95["lower"], cmp95["upper"]],
           "external_residual_auc": float(M.binary_auc(ye, p_res)),
           "external_raw_auc": float(M.binary_auc(ye, p_raw))},
          open(OUT / "r3_residual_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("\nDONE")
