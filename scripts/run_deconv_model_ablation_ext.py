"""检验3 扩展：比较不同组成变量（myeloid/epithelial/lymphoid/all）加入 clinical+biomarkers
模型后，通路程序是否仍有增量——找出哪个组成变量（若有）能代表通路信号。

复用 run_deconv_model_ablation 的辅助逻辑（独立复制，避免导入触发主流程）。
输出 results/metrics/deconv_model_ablation_ext.csv
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/"src"))
sys.path.insert(0, str(ROOT/"pipelines"))

import numpy as np
import pandas as pd

import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort, preprocess
from bladder_ici.features import assemble_feature_blocks
from bladder_ici.models import ResponseExperiment
from bladder_ici.evaluation import binary_metrics, bootstrap_binary_metrics
from bladder_ici.pipeline import build_response_table
from bladder_ici.utils import io, logging as blog

sys.path.insert(0, str(ROOT/"scripts"))
import run_model_comparison_stats as mcs

cfg = load_config()
log = blog.get_logger(demo=cfg.is_demo())
OUT_M = ROOT / "results" / "metrics"

FRAC = pd.read_csv(OUT_M / "deconvolution_fractions.csv")
FRAC["patient_id"] = FRAC["patient_id"].map(lambda x: str(int(float(x))))
FRAC = FRAC.drop_duplicates("patient_id")

train = load_cohort("IMvigor210", cfg, log)
table = build_response_table(cfg, train)


def build_X(blocks, extra):
    clinical_enc = preprocess.drop_garbage_features(preprocess.encode_categorical(table.clinical))
    bio_enc = preprocess.encode_categorical(table.biomarkers)
    feat = assemble_feature_blocks(clinical_enc, bio_enc, table.pathway_df, list(blocks))
    if extra is not None:
        feat = feat.merge(extra, on="patient_id", how="left")
    merged = feat.merge(table.labels[["patient_id", "response"]], on="patient_id", how="inner")
    merged = merged.dropna(subset=["response"])
    y = merged["response"].astype(int).values
    ids = merged["patient_id"].values
    X = preprocess.impute_missing(merged.drop(columns=["patient_id", "response"]))
    return X, y, ids


def cv_fit(blocks, extra, tag):
    X, y, ids = build_X(blocks, extra)
    if X.shape[1] == 0:
        log.warning("[%s] no features", tag); return None
    log.info("[%s] n=%d n_features=%d", tag, len(y), X.shape[1])
    exp = ResponseExperiment(cfg, model_name="lightgbm")
    res = exp.run(X, y, ids)
    met = binary_metrics(res.oof["y"], res.oof["prob"])
    log.info("[%s] OOF AUC=%.3f AP=%.3f", tag, met["auc"], met["auprc"])
    oof = res.oof.sort_values("patient_id").reset_index(drop=True).set_index("patient_id")
    return {"tag": tag, "auc": float(met["auc"]), "oof": oof}


# 组成特征子集
mye = FRAC[["patient_id", "myeloid_frac"]]
epi = FRAC[["patient_id", "epithelial_frac"]]
lym = FRAC[["patient_id", "lymphoid_frac"]]
comp = FRAC[["patient_id", "myeloid_frac", "epithelial_frac", "lymphoid_frac"]]

configs = [
    ("clinical+bio",                ["clinical", "biomarkers"],                   None),
    ("clinical+bio+epi",            ["clinical", "biomarkers"],                   epi),
    ("clinical+bio+epi+pathway",    ["clinical", "biomarkers", "pathway_scores"], epi),
    ("clinical+bio+lym",            ["clinical", "biomarkers"],                   lym),
    ("clinical+bio+lym+pathway",    ["clinical", "biomarkers", "pathway_scores"], lym),
    ("clinical+bio+comp",           ["clinical", "biomarkers"],                   comp),
    ("clinical+bio+comp+pathway",   ["clinical", "biomarkers", "pathway_scores"], comp),
]
oof_map, auc_map = {}, {}
for tag, blocks, extra in configs:
    r = cv_fit(blocks, extra, tag)
    if r:
        oof_map[tag] = r["oof"]; auc_map[tag] = r["auc"]

base = oof_map["clinical+bio"]
wide = base[["y"]].copy()
for tag in oof_map:
    wide[f"prob_{tag}"] = oof_map[tag]["prob"]
wide = wide.dropna()
y = wide["y"].astype(int).values
log.info("paired n=%d resp=%.3f", len(wide), y.mean())

comparisons = [
    ("clinical+bio+epi", "clinical+bio", "加上皮比例 epithelial increment"),
    ("clinical+bio+epi+pathway", "clinical+bio+epi", "通路 | 上皮 pathway GIVEN epithelial"),
    ("clinical+bio+lym", "clinical+bio", "加淋巴系比例 lymphoid increment"),
    ("clinical+bio+lym+pathway", "clinical+bio+lym", "通路 | 淋巴系 pathway GIVEN lymphoid"),
    ("clinical+bio+comp", "clinical+bio", "加全部组成 all-composition increment"),
    ("clinical+bio+comp+pathway", "clinical+bio+comp", "通路 | 全部组成 pathway GIVEN composition"),
]

rows = []
for a, b, desc in comparisons:
    pa = wide[f"prob_{a}"].values; pb = wide[f"prob_{b}"].values
    dl = mcs.delong_test(y, pa, pb)
    rows.append({"comparison": desc, "tag_a": a, "tag_b": b,
                 "auc_a": dl["auc_a"], "auc_b": dl["auc_b"],
                 "delta_auc": dl["delta"], "delong_p": dl["p"]})
df = pd.DataFrame(rows)
io.save_df(df, OUT_M / "deconv_model_ablation_ext.csv")
log.info("=== 扩展组成变量增量检验 ===\n%s", df.to_string(index=False))
auc_tbl = pd.DataFrame([{"tag": t, "auc": auc_map[t]} for t in auc_map]).sort_values("auc", ascending=False)
log.info("=== AUC ===\n%s", auc_tbl.to_string(index=False))
log.info("===== 扩展检验完成 =====")
