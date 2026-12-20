# -*- coding: utf-8 -*-
"""第 7 步：把第三轮补充分析画成一张可直接进 response letter 的图。

Fig R1
  (a) 方差分解：11 个程序分在同一队列内被 8 条谱系评分解释的比例（3 队列）
  (b) 缺失填充：随机置 0 比例 → OOF AUC 曲线，叠加 GSE176307 实际缺失点
  (c) 同一 9 程序模型在训练集内（5 折 CV）与外部队列（GSE176307）的 AUC
"""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _r3_common as C

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = C.ROOT / "outputs" / "metrics"
FIG = C.ROOT / "outputs" / "figures"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.2, "axes.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": 300, "savefig.dpi": 300,
})
BLUE, ORANGE, GREEN, RED, GRAY = "#2B6CB0", "#DD6B20", "#2F855A", "#C53030", "#4A5568"

dec = pd.read_csv(OUT / "r3_variance_decomposition.csv")
curve = pd.read_csv(OUT / "r3_missingness_curve.csv")
sim = pd.read_csv(OUT / "r3_missingness_sim.csv")
ext = pd.read_csv(OUT / "r3_residual_external.csv")
intcv = pd.read_csv(OUT / "r3_pathway_internal_cv.csv")

fig, axes = plt.subplots(1, 3, figsize=(7.6, 2.45))

# ---- (a) R² ----
ax = axes[0]
progs = ["fibroblast_caf", "endothelial", "immune_effector", "tcell_inflamed",
         "resistance_score", "response_score", "immune_exclusion", "proliferation",
         "checkpoint", "apm", "myeloid"]
piv = dec.pivot(index="program", columns="cohort", values="r2_lineage8").loc[progs]
yy = np.arange(len(progs))
w = 0.26
for i, (cid, col, lab) in enumerate([("IMvigor210", BLUE, "IMvigor210"),
                                    ("TCGA_BLCA", ORANGE, "TCGA-BLCA"),
                                    ("GSE32894", GREEN, "GSE32894")]):
    ax.barh(yy + (i - 1) * w, piv[cid].values, height=w, color=col, label=lab, alpha=0.9)
ax.set_yticks(yy)
ax.set_yticklabels([p.replace("_", " ") for p in progs], fontsize=6.4)
ax.invert_yaxis()
ax.axvline(0.5, color=GRAY, ls=":", lw=0.8)
ax.set_xlabel("R² of program score on 8 lineage scores")
ax.set_xlim(0, 0.85)
ax.legend(fontsize=5.2, loc="lower right", frameon=True, framealpha=0.95, edgecolor="none")
ax.set_title("a  Stromal programs are composition reads", fontsize=7, loc="left")

# ---- (b) missingness ----
ax = axes[1]
ax.plot(curve.frac * 100, curve.auc_mean, "-o", color=BLUE, ms=3, lw=1.4,
        label="random zero-fill (mean)")
ax.fill_between(curve.frac * 100, curve.auc_p2_5, curve.auc_p97_5, color=BLUE, alpha=0.18,
                label="2.5–97.5th pct")
pat = sim[sim["mode"] == "pattern0"].auc_mean.values[0]
patn = sim[sim["mode"] == "patternNaN"].auc_mean.values[0]
ax.scatter([26 / 39 * 100], [pat], marker="X", s=42, color=RED, zorder=5,
           label="GSE176307 pattern, 0-fill")
ax.scatter([26 / 39 * 100], [patn], marker="D", s=26, color=GREEN, zorder=5,
           label="same, NaN imputed")
ax.axhline(0.5, color=GRAY, ls="--", lw=0.8)
ax.set_xlabel("Features with missing values (%)")
ax.set_ylabel("OOF AUC")
ax.set_ylim(0.45, 0.82)
ax.legend(fontsize=5.4, loc="lower left", frameon=False)
ax.set_title("b  Missingness costs 0.11, not 0.32", fontsize=7, loc="left")

# ---- (c) internal vs external ----
ax = axes[2]
items = [("9 programs\n(internal CV)", intcv.loc[intcv.model == "9程序(logit)", "auc"].values[0],
          intcv.loc[intcv.model == "9程序(logit)", "auc_lo"].values[0],
          intcv.loc[intcv.model == "9程序(logit)", "auc_hi"].values[0], BLUE),
         ("9 programs\n(GSE176307)",
          pd.read_csv(OUT / "r3_combat_attribution.csv").query("variant=='no_combat' and cohort=='GSE176307'").auc.values[0],
          pd.read_csv(OUT / "r3_combat_attribution.csv").query("variant=='no_combat' and cohort=='GSE176307'").auc_lo.values[0],
          pd.read_csv(OUT / "r3_combat_attribution.csv").query("variant=='no_combat' and cohort=='GSE176307'").auc_hi.values[0], ORANGE),
         ("residual score\n(GSE176307)", ext.loc[0, "auc"], ext.loc[0, "auc_lo"], ext.loc[0, "auc_hi"], GREEN)]
for i, (lab, v, lo, hi, col) in enumerate(items):
    ax.errorbar(i, v, yerr=[[v - lo], [hi - v]], fmt="o", color=col, ms=5, capsize=3, lw=1.2)
    ax.text(i, v + 0.045, f"{v:.2f}", fontsize=6.2, ha="center", va="bottom", color=col)
ax.axhline(0.5, color=GRAY, ls="--", lw=0.8)
ax.set_xticks(range(len(items)))
ax.set_xticklabels([i[0] for i in items], fontsize=6.0)
ax.set_ylabel("AUC (95% CI)")
ax.set_ylim(0.3, 0.92)
ax.set_title("c  Same signature, opposite cohorts", fontsize=7, loc="left")

fig.tight_layout(pad=0.4)
fig.savefig(FIG / "figR1_review_round3.png", bbox_inches="tight", facecolor="white")
fig.savefig(FIG / "figR1_review_round3.pdf", bbox_inches="tight", facecolor="white")
print("saved", FIG / "figR1_review_round3.png")
