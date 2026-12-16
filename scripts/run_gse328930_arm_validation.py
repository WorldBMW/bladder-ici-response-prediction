"""GSE328930 (DUTRENEO) 分组外部验证。
比较 full_model 与 pathway-only 在 (a) 全部可评估、(b) HOT-ICI 亚组上的表现。
HOT-ICI 是真正接受 ICI 治疗的亚组，为 ICI 应答预测提供前瞻性外部证据。
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.linear_model import LogisticRegression

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

PIPE = Path(__file__).resolve().parents[1] / "pipelines"
sys.path.insert(0, str(PIPE))
import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.pipeline import build_response_table, align_to_reference
from bladder_ici.evaluation import binary_metrics, bootstrap_binary_metrics
from bladder_ici.utils import io, logging as blog
from bladder_ici.features.gene_sets import list_gene_sets

ROOT = Path(__file__).resolve().parents[1]
cfg = load_config()
log = blog.get_logger(demo=cfg.is_demo())
OUT_M = ROOT / "outputs" / "metrics"
OUT_F = ROOT / "outputs" / "figures"

# ---- 训练集：建表 ----
train = load_cohort("IMvigor210", cfg, log)
train_tab = build_response_table(cfg, train)
feat_names = joblib.load(cfg.path("out_models") / "response_feature_names.joblib")
full_model = joblib.load(cfg.path("out_models") / "response_final.joblib")
train_X_full = train_tab.X[feat_names]

# pathway-only 模型：在 IMvigor210 上拟合（logistic，与消融实验一致；11 特征）
pw_cols = [c for c in train_tab.X.columns
           if c in list_gene_sets() or c in ("resistance_score", "response_score")]
log.info("通路块特征数: %d (%s)", len(pw_cols), pw_cols)
Xpw_tr = train_tab.X[pw_cols].values
ypw_tr = np.asarray(train_tab.y)
pw_model = LogisticRegression(max_iter=2000, class_weight="balanced").fit(Xpw_tr, ypw_tr)

# ---- 外部 GSE328930 ----
ext = load_cohort("GSE328930", cfg, log)
ext_tab = build_response_table(cfg, ext)
group = pd.read_csv(ROOT / "data" / "raw" / "GSE328930" / "group.csv")
group["patient_id"] = group["patient_id"].astype(str)
# ext_tab.X index 是 patient_id
X_ext_full = align_to_reference(train_X_full, ext_tab.X)
X_ext_pw = align_to_reference(train_tab.X[pw_cols], ext_tab.X)
pid = [str(p) for p in ext_tab.patient_ids]
y = np.asarray(ext_tab.y)
gmap = dict(zip(group["patient_id"], group["group"]))
arm = np.array([gmap.get(p, "NA") for p in pid])

rows = []
probs_store = {}
for tag, model, X in [("full_model", full_model, X_ext_full.values),
                      ("pathway_only", pw_model, X_ext_pw.values)]:
    prob = model.predict_proba(X)[:, 1]
    probs_store[tag] = prob
    subsets = {"all": np.ones(len(y), bool),
               "HOT-ICI": arm == "HOT-ICI",
               "HOT-NAC": arm == "HOT-NAC",
               "COLD-NAC": arm == "COLD-NAC"}
    for sub, mask in subsets.items():
        yy = y[mask]; pp = prob[mask]
        if len(yy) < 10 or len(set(yy)) < 2:
            rows.append({"model": tag, "subset": sub, "n": int(len(yy)),
                         "n_responders": int(yy.sum()), "auc": np.nan,
                         "auc_lower": np.nan, "auc_upper": np.nan,
                         "auprc": np.nan}); continue
        met = binary_metrics(yy, pp)
        ci = bootstrap_binary_metrics(yy, pp, n_resamples=1000, alpha=0.05)
        rows.append({"model": tag, "subset": sub, "n": int(len(yy)),
                     "n_responders": int(yy.sum()),
                     "auc": met["auc"], "auprc": met["auprc"],
                     "auc_lower": ci["auc"]["lower"], "auc_upper": ci["auc"]["upper"],
                     "ap_lower": ci["auprc"]["lower"], "ap_upper": ci["auprc"]["upper"]})
        log.info("%s [%s] n=%d R=%d AUC=%.3f (%.3f-%.3f) AP=%.3f",
                 tag, sub, len(yy), int(yy.sum()), met["auc"],
                 ci["auc"]["lower"], ci["auc"]["upper"], met["auprc"])

res = pd.DataFrame(rows)
io.save_df(res, OUT_M / "external_validation_gse328930_arm.csv")
log.info("GSE328930 分组验证结果已保存。")

# ---- ROC 图：HOT-ICI 亚组两个模型 ----
from sklearn.metrics import roc_curve
fig, ax = plt.subplots(figsize=(5.5, 5))
mask = arm == "HOT-ICI"
for tag, prob in probs_store.items():
    yy = y[mask]; pp = prob[mask]
    if len(set(yy)) < 2: continue
    fpr, tpr, _ = roc_curve(yy, pp)
    auc = binary_metrics(yy, pp)["auc"]
    ax.plot(fpr, tpr, label=f"{tag} (AUC={auc:.3f})")
ax.plot([0, 1], [0, 1], "k--", alpha=0.4)
ax.set_xlabel("FPR"); ax.set_ylabel("TPR")
ax.set_title(f"GSE328930 HOT-ICI subset (n={int(mask.sum())}, prospective ICI)")
ax.legend(loc="lower right")
fig.tight_layout(); fig.savefig(OUT_F / "roc_gse328930_hotici.png", dpi=300); plt.close(fig)
log.info("===== GSE328930 分组验证完成 =====")
