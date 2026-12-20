# -*- coding: utf-8 -*-
"""出版级图 9：耐药程序分的组成归因（方差分解 + 增量森林图 + 缺失剂量—反应）。

与 redraw_figures_unified.py 相同的风格参数（微软雅黑、300 dpi、去上右边框）。
输出：outputs/figures/fig9_composition_attribution.png / .pdf
"""
import warnings

warnings.filterwarnings("ignore")
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

M = Path(r"G:\predict\bladder-ici-response-prediction\outputs\metrics")
OUT = Path(r"G:\predict\bladder-ici-response-prediction\outputs\figures")

plt.rcParams.update(
    {
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "Arial Unicode MS", "DejaVu Sans"],
        "axes.unicode_minus": False,
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10.5,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 8.5,
        "figure.dpi": 120,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": "#E2E8F0",
        "grid.linewidth": 0.6,
        "grid.alpha": 0.9,
    }
)
BLUE, ORANGE, GREEN, GREY, RED = "#2B6CB0", "#DD6B20", "#2F855A", "#A0AEC0", "#C53030"
INK = "#1A202C"

PROG = {
    "fibroblast_caf": "CAF",
    "immune_effector": "免疫效应",
    "resistance_score": "耐药程序分",
    "response_score": "应答程序分",
    "endothelial": "内皮",
    "tcell_inflamed": "T 细胞炎症",
    "proliferation": "增殖",
    "checkpoint": "检查点",
    "immune_exclusion": "免疫排斥",
    "apm": "抗原呈递",
    "myeloid": "髓系",
}

vd = pd.read_csv(M / "r3_variance_decomposition.csv")
pb = pd.read_csv(M / "r3_block_paired_bh.csv")
ms = pd.read_csv(M / "r3_missingness_sim.csv")
mc = pd.read_csv(M / "r3_missingness_curve.csv")

fig = plt.figure(figsize=(15.2, 5.0))
gs = fig.add_gridspec(1, 3, width_ratios=[1.12, 1.25, 1.0], wspace=0.55)

# ---------------- (a) 方差分解 ----------------
ax = fig.add_subplot(gs[0, 0])
sub = vd[vd.program != "resistance_score"]
# 补上耐药程序分（原始表里被排除在谱系回归之外者请保留）
sub = vd.copy()
order = (
    vd[vd.cohort == "IMvigor210"].sort_values("r2_lineage8", ascending=True)["program"].tolist()
)
COH = [("IMvigor210", BLUE), ("TCGA_BLCA", ORANGE), ("GSE32894", GREEN)]
y = np.arange(len(order))
h = 0.26
for i, (coh, col) in enumerate(COH):
    d = vd[vd.cohort == coh].set_index("program").reindex(order)
    off = (i - 1) * h
    lab = {"TCGA_BLCA": "TCGA-BLCA"}.get(coh, coh)
    ax.barh(y + off, d["r2_lineage8"], height=h, color=col, edgecolor="white", linewidth=0.6, label=lab)
    if coh == "IMvigor210":
        ax.errorbar(
            d["r2_lineage8"],
            y + off,
            xerr=[d["r2_lineage8"] - d["r2_lo"], d["r2_hi"] - d["r2_lineage8"]],
            fmt="none",
            ecolor=INK,
            elinewidth=0.9,
            capsize=2.2,
            capthick=0.9,
            zorder=5,
        )
ax.set_yticks(y)
ax.set_yticklabels([PROG[p] for p in order])
ax.set_xlabel("8 条谱系评分的可解释方差 R²")
ax.set_title("(a) 谱系方差分解", loc="left", color=INK)
ax.legend(frameon=False, loc="lower right")
ax.set_xlim(0, 0.92)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#CBD5E0")

# ---------------- (b) 增量森林图 ----------------
ax = fig.add_subplot(gs[0, 1])
rows = [
    ("标志物增量（临床之上）", 0.0819, 0.0258, 0.1379, 0.021),
    ("通路程序增量（原口径）", 0.0239, -0.0359, 0.0836, 0.484),
    ("通路程序增量（无表型基线）", 0.0431, -0.0195, 0.1037, 0.243),
    ("免疫表型增量（logit）", 0.0191, 0.0008, 0.0376, 0.074),
    ("免疫表型增量（同学习器）", 0.0003, -0.0276, 0.0287, 0.985),
    ("组成校正残差增量", -0.0391, -0.0891, 0.0097, 0.120),
]
yy = np.arange(len(rows))[::-1]
for i, (lab, d, lo, hi, q) in enumerate(rows):
    col = BLUE if q < 0.05 else GREY
    ax.plot([lo, hi], [yy[i], yy[i]], color=col, lw=2.0, solid_capstyle="round", zorder=3)
    ax.scatter([d], [yy[i]], s=42, color=col, zorder=4, edgecolor="white", linewidth=0.8)
    ax.text(
        hi + 0.008,
        yy[i],
        f"{d:+.3f}  (q={q:.3f})" if q < 0.05 else f"{d:+.3f}  (q={q:.2f})",
        va="center",
        fontsize=8.2,
        color=INK,
    )
ax.axvline(0, color=RED, lw=1.0, ls="--")
ax.set_yticks(yy)
ax.set_yticklabels([r[0] for r in rows])
ax.set_xlim(-0.13, 0.22)
ax.set_xlabel("ΔAUC（95% CI，配对 Bootstrap 5,000 次）")
ax.set_title("(b) 各特征块的增量（BH 校正）", loc="left", color=INK)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#CBD5E0")

# ---------------- (c) 缺失剂量—反应 ----------------
ax = fig.add_subplot(gs[0, 2])
ax.fill_between(mc["k_zeroed"], mc["auc_p2_5"], mc["auc_p97_5"], color=BLUE, alpha=0.15, lw=0)
ax.plot(mc["k_zeroed"], mc["auc_mean"], "-o", color=BLUE, lw=1.8, ms=4.5, label="随机置零 k 个特征")
full = float(ms.loc[ms["mode"] == "complete", "auc_mean"].iloc[0])
z0 = float(ms.loc[ms["mode"] == "pattern0", "auc_mean"].iloc[0])
zn = float(ms.loc[ms["mode"] == "patternNaN", "auc_mean"].iloc[0])
ax.axhline(full, color=GREEN, ls=":", lw=1.2)
ax.annotate(f"完整特征 {full:.3f}", (34.6, full), ha="right", va="bottom", fontsize=8, color=GREEN)
ax.scatter([26, 26], [z0, zn], s=34, color=[ORANGE, RED], zorder=5, edgecolor="white", linewidth=0.7)
ax.annotate(
    f"GSE176307 模式：26 个不可得\n置 0 {z0:.3f} / 中位数 {zn:.3f}\n两者差 {zn - z0:.3f}",
    (7.0, 0.528),
    ha="left",
    va="bottom",
    fontsize=7.8,
    color=INK,
)
ax.set_xlabel("随机置零的特征数 k（共 39）")
ax.set_ylabel("5 折交叉拟合 AUC")
ax.set_title("(c) 缺失的剂量—反应", loc="left", color=INK)
ax.set_ylim(0.47, 0.83)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#CBD5E0")

for ext in ("png", "pdf"):
    fig.savefig(OUT / f"fig9_composition_attribution.{ext}", facecolor="white")
print("saved")
