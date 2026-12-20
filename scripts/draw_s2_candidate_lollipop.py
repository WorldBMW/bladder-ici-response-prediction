# -*- coding: utf-8 -*-
"""S2 候选：特征重要性 x 外部可得性（棒棒糖图，180 mm 宽 300 dpi）。"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
plt.rcParams["font.family"] = "DejaVu Sans"

M = r"G:\predict\bladder-ici-response-prediction\results\metrics"
OUT = r"G:\predict\bladder-ici-response-prediction\results\figures\s2_candidate_shap_lollipop.png"

cov = pd.read_csv(M + r"\external_feature_coverage_gap.csv")
cov["avail"] = cov["in_gse176307"].astype(str).str.lower() == "true"
sh = pd.read_csv(M + r"\feature_importance_shap.csv").merge(
    cov[["feature", "avail"]], on="feature", how="left")
sh = sh.sort_values("mean_abs_shap", ascending=True).reset_index(drop=True)

BLUE, ORANGE = "#2C6FA8", "#C4511F"
AV = BLUE if True else None
n = len(sh)
tot = sh.mean_abs_shap.sum()
s_av = sh.loc[sh.avail, "mean_abs_shap"].sum()
s_ab = sh.loc[~sh.avail, "mean_abs_shap"].sum()

fig = plt.figure(figsize=(7.09, 6.85), dpi=300)
ax = fig.add_axes([0.305, 0.075, 0.635, 0.845])
y = np.arange(n)
cols = [BLUE if a else ORANGE for a in sh.avail]

for yi, v, c in zip(y, sh.mean_abs_shap, cols):
    ax.plot([0, v], [yi, yi], color=c, lw=0.9, alpha=0.75, solid_capstyle="butt", zorder=2)
ax.scatter(sh.mean_abs_shap, y, s=16, c=cols, edgecolors="white", linewidths=0.4, zorder=3)

for yi, v in zip(y, sh.mean_abs_shap):
    ax.text(v + 0.045, yi, f"{v:.3f}" if v > 0 else "0", fontsize=4.9,
            va="center", color="#404040")

ax.set_yticks(y)
ax.set_yticklabels(sh.feature, fontsize=5.4)
for t, a in zip(ax.get_yticklabels(), sh.avail):
    t.set_color("#1A1A1A" if a else "#8A3A12")
ax.set_ylim(-0.9, n - 0.1)
ax.set_xlim(0, 1.85)
ax.set_xlabel("mean(|SHAP value|)  —  full model, IMvigor210", fontsize=6.4, labelpad=3)
ax.tick_params(axis="x", labelsize=5.6, length=2, pad=1.5)
ax.tick_params(axis="y", length=0, pad=2)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.spines["left"].set_color("#BBBBBB")
ax.spines["bottom"].set_color("#BBBBBB")
ax.grid(True, axis="x", color="#E8E8E8", lw=0.5, zorder=0)

ax.text(0.0, n + 0.55,
        f"Available in GSE176307 (12 features): {s_av/tot*100:.1f}% of total importance",
        fontsize=5.9, color=BLUE, fontweight="bold", va="bottom")
ax.text(0.0, n + 0.10,
        f"Zero-filled (26 features): {s_ab/tot*100:.1f}%",
        fontsize=5.9, color=ORANGE, fontweight="bold", va="bottom")

# 图例
h1 = ax.scatter([], [], s=16, c=BLUE, edgecolors="white", linewidths=0.4, label="available in GSE176307")
h2 = ax.scatter([], [], s=16, c=ORANGE, edgecolors="white", linewidths=0.4, label="absent → zero-filled")
ax.legend(handles=[h1, h2], loc="lower right", fontsize=5.6, frameon=True,
          framealpha=0.95, edgecolor="#CCCCCC", handletextpad=0.6, borderpad=0.5)

fig.savefig(OUT, dpi=300, facecolor="white")
print("saved", OUT, n, "features")
