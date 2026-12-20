# -*- coding: utf-8 -*-
"""第 4 步：特征块重划 + 配对比较 + 统一多重校正。

背景：免疫表型（inflamed/excluded/desert）是 Mariathasan 等由 RNA-seq 聚类定义的
      转录组衍生变量，却被计入"标志物块"。本步把它单列，重做消融：
        clinical21 / bio4 / pheno3 / pathway11
        clinical+bio4(25) / clinical+bio4+pheno(28，原口径) / full(39)
        clinical+bio4+pathway(36，去掉表型后的通路增量)
     并对 5 个关键配对比较统一做 BH。

输出：r3_block_ablation.csv / r3_block_paired.csv / r3_block_paired_bh.csv
"""
from __future__ import annotations
import sys, logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _r3_common as C

import numpy as np
import pandas as pd

from bladder_ici.config import load_config
from bladder_ici.models import ResponseExperiment
from bladder_ici.evaluation import binary_metrics, compare_models
from bladder_ici.analysis.multiple_testing import fdr_bh

logging.basicConfig(level=logging.INFO)
cfg = load_config()
log = logging.getLogger("step4")
OUT = C.ROOT / "outputs" / "metrics"

train = C.load_cohort_cached("IMvigor210", cfg, log)
X, y, ids, feats = C.build_features(train, cfg)
B = C.block_masks(feats, phenotype_in="biomarkers")

clin, bio, phe, pw = B["clinical"], B["biomarkers"], B["phenotype"], B["pathway_scores"]
bio_assay = [c for c in bio if c not in phe]
print("块规模: clinical=%d bio_assay=%d pheno=%d pathway=%d 合计=%d"
      % (len(clin), len(bio_assay), len(phe), len(pw), len(feats)))

CONFIGS = [
    ("clinical21", clin, "logistic"),
    ("biomarkers4", bio_assay, "logistic"),
    ("phenotype3", phe, "logistic"),
    ("pathway11", pw, "logistic"),
    ("clinical+biomarkers25", clin + bio_assay, "logistic"),
    ("clinical+biomarkers+phenotype28", clin + bio_assay + phe, "logistic"),
    ("clinical+biomarkers+pathway36", clin + bio_assay + pw, "lightgbm"),
    ("full39", feats, "lightgbm"),
    # 同学习器敏感性（消除算法差异）
    ("clinical+biomarkers25_LGBM", clin + bio_assay, "lightgbm"),
    ("clinical+biomarkers+phenotype28_LGBM", clin + bio_assay + phe, "lightgbm"),
]

oof = {}
rows = []
for tag, cols, mdl in CONFIGS:
    r = ResponseExperiment(cfg, model_name=mdl).run(X[cols], y, ids)
    o = r.oof.copy()
    o["patient_id"] = o["patient_id"].astype(str)
    o = o.drop_duplicates("patient_id").set_index("patient_id").sort_index()
    oof[tag] = o["prob"].reindex(o.index)
    m = binary_metrics(o["y"].values, o["prob"].values)
    rows.append({"model": tag, "learner": mdl, "n_features": len(cols),
                 "auc": m["auc"], "ap": m["auprc"], "brier": m.get("brier", np.nan)})
    log.info("%-40s %-9s k=%2d AUC=%.4f", tag, mdl, len(cols), m["auc"])

OOF = pd.concat(oof, axis=1)
YV = o.loc[OOF.index, "y"].astype(int).values
OOF.to_csv(OUT / "r3_block_oof.csv")

A = pd.DataFrame(rows).sort_values("auc", ascending=False)
A.to_csv(OUT / "r3_block_ablation.csv", index=False)

PAIRS = [
    ("full39", "clinical+biomarkers+phenotype28", "通路程序增量（原口径）"),
    ("full39", "clinical+biomarkers25", "通路程序增量（无表型基线）"),
    ("clinical+biomarkers+phenotype28", "clinical+biomarkers25", "免疫表型增量"),
    ("clinical+biomarkers25", "clinical21", "标志物增量（在临床之上）"),
    ("clinical+biomarkers+phenotype28_LGBM", "clinical+biomarkers25_LGBM", "免疫表型增量（同学习器）"),
    ("full39", "pathway11", "临床+标志物 vs 仅通路"),
]
prows = []
for a, b, label in PAIRS:
    cm90 = compare_models(YV, OOF[a].values, OOF[b].values, n_resamples=2000, alpha=0.10)
    cm95 = compare_models(YV, OOF[a].values, OOF[b].values, n_resamples=2000, alpha=0.05)
    prows.append({"comparison": label, "new": a, "ref": b,
                  "auc_new": float(binary_metrics(YV, OOF[a].values)["auc"]),
                  "auc_ref": float(binary_metrics(YV, OOF[b].values)["auc"]),
                  "delta_auc": cm90["auc_diff"],
                  "ci90_lo": cm90["lower"], "ci90_hi": cm90["upper"],
                  "ci95_lo": cm95["lower"], "ci95_hi": cm95["upper"],
                  "p_boot": cm95["p_value"]})
P = pd.DataFrame(prows)
P["bh_q"] = fdr_bh(P["p_boot"].values)
P.to_csv(OUT / "r3_block_paired.csv", index=False)
P.to_csv(OUT / "r3_block_paired_bh.csv", index=False)

print("\n=== 消融（OOF）===")
print(A.round(4).to_string(index=False))
print("\n=== 配对比较（BH 校正，族内 6 个）===")
print(P.round(4).to_string(index=False))
json_like = A.set_index("model")["auc"].round(4).to_dict()
import json
json.dump(json_like, open(OUT / "r3_block_auc.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
