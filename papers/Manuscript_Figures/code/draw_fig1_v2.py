# -*- coding: utf-8 -*-
"""图 1：研究设计与多模态分析流程（5 面板 / 180 mm 宽 / 300 dpi / 全英文）。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["pdf.fonttype"] = 42

W_IN, H_IN = 7.09, 6.90          # 180 mm x 175 mm
fig = plt.figure(figsize=(W_IN, H_IN), dpi=300)
gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], hspace=0.24, wspace=0.085,
                      left=0.022, right=0.978, top=0.940, bottom=0.018)

BLUE, ORANGE, GREEN, PURPLE = "#3C6EA5", "#C4651F", "#2C7A5B", "#7B5AA6"
LB, LO, LG, LP = "#E8EFF7", "#FBEEE4", "#E5F2EC", "#F0EAF7"
GREY, LGREY, EDGE = "#3F3F3F", "#F4F4F4", "#BFBFBF"

T, B, S = 7.0, 5.2, 4.8          # 标题 / 正文 / 小注字号


def panel(ax, letter, title, color):
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.text(-0.014, 1.048, letter, fontsize=10.5, fontweight="bold", color=color,
            ha="left", va="center", transform=ax.transAxes, clip_on=False)
    ax.text(0.055, 1.048, title, fontsize=T, fontweight="bold", color="#1A1A1A",
            ha="left", va="center", transform=ax.transAxes, clip_on=False)
    ax.add_patch(FancyBboxPatch((0.0, 0.0), 1.0, 1.0,
                                boxstyle="round,pad=0.0,rounding_size=0.02",
                                fill=False, ec="#CCCCCC", lw=0.6, ls=(0, (3, 2)),
                                transform=ax.transAxes, clip_on=False))


def box(ax, x, y, w, h, fc, ec, lw=0.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.0,rounding_size=0.012",
                                fc=fc, ec=ec, lw=lw, zorder=2))


def arr(ax, x1, y1, x2, y2, color="#777777"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                 mutation_scale=6.5, lw=0.8, color=color,
                                 shrinkA=0, shrinkB=0, zorder=1))


# ------------------------------ a 数据队列 ------------------------------
ax = fig.add_subplot(gs[0, 0])
panel(ax, "a", "Data cohorts · 11 datasets", BLUE)

blocks = [
    (BLUE, LB, "ICI response  (train / external)", [
        "IMvigor210 · training · n=298 (RR 22.8%)",
        "GSE176307 · external · n=87",
        "GSE328930 (DUTRENEO) · n=63",
        "GSE78220 · melanoma · n=27",
    ]),
    (ORANGE, LO, "Survival endpoints", [
        "UC_GENOME · n=176",
        "TCGA-BLCA · n=408 · GSE32894 · n=308",
    ]),
    (PURPLE, LP, "Morphology (H&E, WSI)", [
        "TCGA-BLCA · n=380 · slide-level",
    ]),
    (GREEN, LG, "Single-cell / spatial", [
        "GSE135337 · 40,346 cells",
        "GSE171351 · 4,086 spots · 4 patients",
    ]),
]
y = 0.995
for ec, fc, title, lines in blocks:
    h = 0.085 + 0.055 * len(lines)
    box(ax, 0.015, y - h, 0.97, h, fc, ec, lw=0.9)
    ax.text(0.045, y - 0.052, title, fontsize=B, fontweight="bold", color=ec,
            va="center", ha="left")
    for k, ln in enumerate(lines):
        ax.text(0.045, y - 0.052 - 0.055 * (k + 1), ln, fontsize=S, color="#262626",
                va="center", ha="left")
    y -= h + 0.030

# ------------------------------ b 程序打分 ------------------------------
ax = fig.add_subplot(gs[0, 1])
panel(ax, "b", "Pathway programme scoring", ORANGE)

box(ax, 0.05, 0.845, 0.90, 0.135, LGREY, EDGE)
ax.text(0.50, 0.928, "bulk expression", fontsize=B + 0.4, ha="center", va="center")
ax.text(0.50, 0.878, "(log2 CPM+1, symbol-collapsed)", fontsize=S, ha="center", va="center")
arr(ax, 0.50, 0.838, 0.50, 0.775)

box(ax, 0.05, 0.565, 0.90, 0.190, LO, ORANGE)
ax.text(0.50, 0.712, "ssGSEA · 9 base programmes", fontsize=B, fontweight="bold",
        color=ORANGE, ha="center", va="center")
ax.text(0.50, 0.643,
        "effector · APM · checkpoint\nmyeloid · CAF · endothelial\nexclusion · T-cell inflamed · proliferation",
        fontsize=S - 0.2, ha="center", va="center", linespacing=1.45)
arr(ax, 0.50, 0.558, 0.50, 0.495)

box(ax, 0.03, 0.235, 0.94, 0.250, "#FFFFFF", ORANGE)
ax.text(0.50, 0.452, "2 composite scores", fontsize=B, fontweight="bold",
        color=ORANGE, ha="center", va="center")
ax.text(0.50, 0.373,
        "resistance_score =\n mean(myeloid, CAF, endothelial, exclusion)\n − mean(effector, APM)",
        fontsize=S - 0.2, ha="center", va="center", linespacing=1.5)
ax.text(0.50, 0.278,
        "response_score = mean(effector, APM, T-cell inflamed)",
        fontsize=S - 0.2, ha="center", va="center")
arr(ax, 0.50, 0.228, 0.50, 0.165)

box(ax, 0.12, 0.048, 0.76, 0.105, LB, BLUE)
ax.text(0.50, 0.100, "11 pathway features", fontsize=B + 0.2, fontweight="bold",
        color=BLUE, ha="center", va="center")

# ------------------------------ c 建模 ------------------------------
ax = fig.add_subplot(gs[0, 2])
panel(ax, "c", "Model & internal validation", GREEN)

box(ax, 0.03, 0.845, 0.94, 0.135, LGREY, EDGE)
ax.text(0.50, 0.928, "clinical 21 + biomarkers 7 + pathway 11", fontsize=S + 0.2,
        ha="center", va="center")
ax.text(0.50, 0.878, "= 39 features (full_model)", fontsize=B, fontweight="bold",
        color=GREY, ha="center", va="center")
arr(ax, 0.50, 0.838, 0.50, 0.775)

box(ax, 0.10, 0.690, 0.80, 0.085, LG, GREEN)
ax.text(0.50, 0.732, "LightGBM · class-weighted", fontsize=B, fontweight="bold",
        color=GREEN, ha="center", va="center")
arr(ax, 0.50, 0.683, 0.50, 0.625)

box(ax, 0.05, 0.510, 0.90, 0.115, LG, GREEN)
ax.text(0.50, 0.578, "nested 5×5 patient-level CV", fontsize=B, fontweight="bold",
        color=GREEN, ha="center", va="center")
ax.text(0.50, 0.535, "out-of-fold predictions only", fontsize=S - 0.2,
        ha="center", va="center")
arr(ax, 0.50, 0.503, 0.50, 0.455)

outs = [
    ("Discrimination", "AUC · AP · 1,000× bootstrap 95% CI"),
    ("Calibration & DCA", "Platt · Brier · ECE · Hosmer–Lemeshow"),
    ("Ablation & SHAP", "4 feature sets · mean |SHAP|"),
]
yy = 0.345
for title, sub in outs:
    box(ax, 0.045, yy, 0.91, 0.095, "#FFFFFF", GREEN, lw=0.7)
    ax.text(0.50, yy + 0.062, title, fontsize=S + 0.2, fontweight="bold",
            color=GREEN, ha="center", va="center")
    ax.text(0.50, yy + 0.027, sub, fontsize=S - 0.4, color="#333333",
            ha="center", va="center")
    yy -= 0.115

# ------------------------------ d 外部验证 ------------------------------
ax = fig.add_subplot(gs[1, 0])
panel(ax, "d", "External validation & attribution", BLUE)

box(ax, 0.05, 0.845, 0.90, 0.135, LB, BLUE)
ax.text(0.50, 0.928, "external cohorts", fontsize=B, fontweight="bold",
        color=BLUE, ha="center", va="center")
ax.text(0.50, 0.878, "GSE176307 · GSE328930 (UC) · GSE78220 (mel.)", fontsize=S - 0.6,
        ha="center", va="center")
arr(ax, 0.50, 0.838, 0.50, 0.780)

box(ax, 0.03, 0.385, 0.94, 0.380, "#FFFFFF", BLUE)
ax.text(0.50, 0.712, "4 attribution strategies", fontsize=B, fontweight="bold",
        color=BLUE, ha="center", va="center")
strat = [
    "①  full_model  +  0-fill (26/39 missing)",
    "②  common-feature  (11 pathway only)",
    "③  full_model  +  pyComBat",
    "④  common-feature  +  pyComBat",
]
for k, s in enumerate(strat):
    ax.text(0.055, 0.645 - 0.070 * k, s, fontsize=S - 0.2, ha="left", va="center")
arr(ax, 0.50, 0.378, 0.50, 0.325)

box(ax, 0.05, 0.170, 0.90, 0.145, LO, ORANGE)
ax.text(0.50, 0.278, "DeLong vs internal", fontsize=B, fontweight="bold",
        color=ORANGE, ha="center", va="center")
ax.text(0.50, 0.225, "field missingness vs signal non-transfer", fontsize=S - 0.4,
        ha="center", va="center")

box(ax, 0.05, 0.030, 0.90, 0.115, LGREY, EDGE)
ax.text(0.50, 0.105, "cross-cancer control", fontsize=S + 0.2, fontweight="bold",
        color=GREY, ha="center", va="center")
ax.text(0.50, 0.062, "melanoma cohort, no re-training", fontsize=S - 0.4,
        ha="center", va="center")

# ------------------------------ e 机制定位 ------------------------------
ax = fig.add_subplot(gs[1, 1:])
panel(ax, "e", "Mechanistic localisation of the resistance programme", PURPLE)

# 左：单细胞
box(ax, 0.012, 0.830, 0.462, 0.130, LG, GREEN)
ax.text(0.243, 0.921, "scRNA-seq · GSE135337 · 40,346 cells", fontsize=B,
        fontweight="bold", color=GREEN, ha="center", va="center")
ax.text(0.243, 0.868, "QC · Scrublet doublets · Leiden (19 clusters)", fontsize=S - 0.3,
        ha="center", va="center")
arr(ax, 0.243, 0.823, 0.243, 0.770)

box(ax, 0.012, 0.635, 0.462, 0.128, "#FFFFFF", GREEN)
ax.text(0.243, 0.727, "per-cell ssGSEA → cell-type localisation", fontsize=S + 0.2,
        fontweight="bold", color=GREEN, ha="center", va="center")
ax.text(0.243, 0.676, "500 expression-matched permutations", fontsize=S - 0.3,
        ha="center", va="center")
arr(ax, 0.243, 0.628, 0.243, 0.575)

box(ax, 0.012, 0.440, 0.462, 0.128, LG, GREEN)
ax.text(0.243, 0.532, "replication: GSE169379 · GSE222315", fontsize=S + 0.2,
        fontweight="bold", color=GREEN, ha="center", va="center")
ax.text(0.243, 0.481, "5 criteria · consistent in 3/3 datasets", fontsize=S - 0.3,
        ha="center", va="center")

# 右：空间
box(ax, 0.522, 0.830, 0.466, 0.130, LB, BLUE)
ax.text(0.755, 0.921, "spatial · GSE171351 · 4,086 spots", fontsize=B,
        fontweight="bold", color=BLUE, ha="center", va="center")
ax.text(0.755, 0.868, "10x Visium · 4 patients", fontsize=S - 0.3,
        ha="center", va="center")
arr(ax, 0.755, 0.823, 0.755, 0.770)

box(ax, 0.522, 0.635, 0.466, 0.128, "#FFFFFF", BLUE)
ax.text(0.755, 0.727, "barrier score vs effector score", fontsize=S + 0.2,
        fontweight="bold", color=BLUE, ha="center", va="center")
ax.text(0.755, 0.676, "spot-level Spearman + within-slide permutation", fontsize=S - 0.5,
        ha="center", va="center")
arr(ax, 0.755, 0.628, 0.755, 0.575)

box(ax, 0.522, 0.440, 0.466, 0.128, LB, BLUE)
ax.text(0.755, 0.532, "distance to nearest T-cell-high spot", fontsize=S + 0.2,
        fontweight="bold", color=BLUE, ha="center", va="center")
ax.text(0.755, 0.481, "1,000× label reshuffling per section", fontsize=S - 0.3,
        ha="center", va="center")

# 底部两侧汇合
box(ax, 0.012, 0.245, 0.976, 0.130, LP, PURPLE)
ax.text(0.50, 0.337, "bulk lineage enrichment · IMvigor210 (n=348)", fontsize=S + 0.4,
        fontweight="bold", color=PURPLE, ha="center", va="center")
ax.text(0.50, 0.285, "8 lineage marker scores · partial correlation with the resistance score",
        fontsize=S - 0.3, ha="center", va="center")
arr(ax, 0.243, 0.432, 0.243, 0.380)
arr(ax, 0.755, 0.432, 0.755, 0.380)

box(ax, 0.012, 0.040, 0.976, 0.155, "#FFFFFF", PURPLE, lw=1.0)
ax.text(0.50, 0.152, "negative control", fontsize=S + 0.4, fontweight="bold",
        color=PURPLE, ha="center", va="center")
ax.text(0.50, 0.093, "CAF · endothelial · exclusion programmes NOT enriched in tumour epithelium (n=31,886)",
        fontsize=S - 0.3, color="#262626", ha="center", va="center")

# 面板间主箭头
for x1, x2 in [(0.330, 0.344), (0.665, 0.679)]:
    fig.add_artist(FancyArrowPatch((x1, 0.845), (x2, 0.845), transform=fig.transFigure,
                                   arrowstyle="-|>", mutation_scale=8, lw=1.0, color="#555555"))

out = r"G:\predict\bladder-ici-response-prediction\results\figures\workflow_overview_v2.png"
fig.savefig(out, dpi=300, facecolor="white")
print("saved", out)
