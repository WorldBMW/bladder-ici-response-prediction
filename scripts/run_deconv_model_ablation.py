"""检验3：把去卷积得到的髓系比例作为单特征加入 clinical+biomarkers 模型，
看通路程序是否仍然零增量。

若髓系比例（一个组成变量）已代表通路程序的预测信息，则：
  - clinical+bio + myeloid_frac 相对 clinical+bio 应有增量；
  - 在此基础上再加 pathway_scores，ΔAUC 应 ≈ 0（通路信息被组成变量吸收）。

复用 run_step2_response_model 的 CV 与 run_model_comparison_stats 的 DeLong/NRI/IDI。
输出:
  results/metrics/deconv_model_ablation.csv
  results/figures/deconv_model_ablation.png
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

# 复用 run_model_comparison_stats 的检验函数
sys.path.insert(0, str(ROOT/"scripts"))
import run_model_comparison_stats as mcs

cfg = load_config()
log = blog.get_logger(demo=cfg.is_demo())
OUT_M = ROOT / "results" / "metrics"
OUT_F = ROOT / "results" / "figures"

FRAC = pd.read_csv(OUT_M / "deconvolution_fractions.csv")
mye = FRAC[["patient_id", "myeloid_frac"]].copy()
mye["patient_id"] = mye["patient_id"].astype(str)
log.info("deconv fractions loaded: n=%d, myeloid_frac mean=%.3f",
         len(mye), float(mye["myeloid_frac"].mean()))

train = load_cohort("IMvigor210", cfg, log)
table = build_response_table(cfg, train)


def build_X(blocks, extra=None):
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


def cv_fit(blocks, extra, model_name, tag):
    X, y, ids = build_X(blocks, extra)
    if X.shape[1] == 0:
        log.warning("[%s] 无特征", tag); return None
    log.info("[%s] n=%d n_features=%d", tag, len(y), X.shape[1])
    exp = ResponseExperiment(cfg, model_name=model_name)
    res = exp.run(X, y, ids)
    met = binary_metrics(res.oof["y"], res.oof["prob"])
    ci = bootstrap_binary_metrics(res.oof["y"], res.oof["prob"],
                                  n_resamples=cfg.evaluation.bootstrap.n_resamples,
                                  alpha=cfg.evaluation.bootstrap.ci_alpha)
    log.info("[%s] OOF AUC=%.3f (%.3f-%.3f) AP=%.3f", tag, met["auc"],
             ci["auc"]["lower"], ci["auc"]["upper"], met["auprc"])
    oof = res.oof.sort_values("patient_id").reset_index(drop=True).set_index("patient_id")
    return {"tag": tag, "auc": float(met["auc"]), "ap": float(met["auprc"]),
            "n": len(y), "n_features": X.shape[1], "oof": oof}


configs = [
    # (tag, blocks, extra_df_or_None, model)
    ("clinical+bio",            ["clinical", "biomarkers"],                  None, "lightgbm"),
    ("clinical+bio+mye",        ["clinical", "biomarkers"],                  mye,  "lightgbm"),
    ("clinical+bio+pathway",    ["clinical", "biomarkers", "pathway_scores"],None, "lightgbm"),
    ("clinical+bio+mye+pathway",["clinical", "biomarkers", "pathway_scores"],mye,  "lightgbm"),
]

oof_map, auc_map = {}, {}
for tag, blocks, extra, mdl in configs:
    r = cv_fit(blocks, extra, mdl, tag)
    if r:
        oof_map[tag] = r["oof"]; auc_map[tag] = r["auc"]

# 配对对齐
base = oof_map[configs[0][0]]
wide = base[["y"]].copy()
for tag in oof_map:
    wide[f"prob_{tag}"] = oof_map[tag]["prob"]
wide = wide.dropna()
y = wide["y"].astype(int).values
log.info("配对样本 n=%d 应答率=%.3f", len(wide), y.mean())

comparisons = [
    ("clinical+bio+mye", "clinical+bio",
     "加髓系比例 (myeloid composition increment)"),
    ("clinical+bio+mye+pathway", "clinical+bio+mye",
     "髓系之上再加通路程序 (pathway increment GIVEN myeloid)"),
    ("clinical+bio+pathway", "clinical+bio",
     "加通路程序 (pathway increment, no myeloid) [参考]"),
    ("clinical+bio+mye+pathway", "clinical+bio+pathway",
     "通路之上再加髓系比例 (myeloid increment GIVEN pathway)"),
]
rows = []
for a, b, desc in comparisons:
    pa = wide[f"prob_{a}"].values; pb = wide[f"prob_{b}"].values
    dl = mcs.delong_test(y, pa, pb)
    ni = mcs.nri_idi(y, pb, pa)
    rows.append({"comparison": desc, "tag_a": a, "tag_b": b,
                 "auc_a": dl["auc_a"], "auc_b": dl["auc_b"],
                 "delta_auc": dl["delta"], "delong_p": dl["p"],
                 "nri_continuous": ni["nri_continuous"], "idi": ni["idi"], "idi_p": ni["idi_p"]})
df = pd.DataFrame(rows)
io.save_df(df, OUT_M / "deconv_model_ablation.csv")
log.info("=== 模型增量检验 ===\n%s", df.to_string(index=False))

# 也报告各模型的 AUC 概览
auc_tbl = pd.DataFrame([{"tag": t, "auc": auc_map[t]} for t in auc_map]).sort_values("auc", ascending=False)
log.info("=== 各模型 AUC ===\n%s", auc_tbl.to_string(index=False))

# 图
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
fig, ax = plt.subplots(figsize=(9, 3.2))
ys = np.arange(len(df))[::-1]
colors = ["#C44E52" if p < 0.05 else "#4C72B0" for p in df["delong_p"]]
ax.barh(ys, df["delta_auc"], color=colors, alpha=0.85)
ax.axvline(0, color="gray", lw=0.8)
labels = [c[:42] for c in df["comparison"]]
ax.set_yticks(ys); ax.set_yticklabels(labels, fontsize=8)
ax.set_xlabel("Δ AUC (a − b)  (red = DeLong p<0.05)")
for i, (v, p) in enumerate(zip(df["delta_auc"], df["delong_p"])):
    ax.text(v + (0.002 if v >= 0 else -0.002), ys[i],
            f"{v:+.3f}\np={p:.3f}", va="center",
            ha="left" if v >= 0 else "right", fontsize=7)
ax.set_title("Deconvolution composition: model increment tests (paired OOF, DeLong)")
fig.tight_layout()
fig.savefig(OUT_F / "deconv_model_ablation.png", dpi=300, bbox_inches="tight")
plt.close(fig)
log.info("图已保存: deconv_model_ablation.png")
log.info("===== 检验3 完成 =====")
