# -*- coding: utf-8 -*-
"""重绘图 1（研究流程总览）v3。

修正 v2 的一处实质错误：v2 把「谱系方差分解」写成「CAF 解释耐药程序 72%」，
实际 0.717 是 **CAF 程序分自身**被 8 条谱系评分解释的比例；耐药程序分（合成项）为 0.572，
髓系程序分为 0.187。同时把「仅上皮 R²≤0.09」这一阴性对照显式写进 headline。

输出：outputs/figures/fig1_workflow_v2.png / .pdf
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

plt.rcParams.update({"font.family": "DejaVu Sans", "savefig.dpi": 300, "savefig.bbox": "tight"})

INK = "#1A202C"
RED = "#C53030"
COL = {"A": "#2B6CB0", "B": "#DD6B20", "C": "#2F855A", "D": "#B83280"}

BOXES = [
    (
        "A",
        "Data cohorts",
        [
            "Response modelling",
            "IMvigor210 (train, n=298)",
            "GSE176307 / GSE328930",
            "GSE78220 (cross-cancer)",
            "Survival endpoints",
            "UC_GENOME, TCGA-BLCA,",
            "GSE32894",
            "Mechanism & imaging",
            "GSE135337 (scRNA-seq)",
            "GSE171351 (spatial)",
            "TCGA-BLCA (H&E)",
        ],
    ),
    (
        "B",
        "Modelling",
        [
            "11 ssGSEA pathway programs",
            "21 clinical + 7 biomarker",
            "+ 11 pathway = 39 features",
            "25 morphology PCs",
            "(GigaPath / CHIEF / TiTAN)",
            "",
            "Nested 5x5 CV, LightGBM",
            "Calibration / DCA / SHAP",
            "Feature-block ablation",
            "Composition-adjusted",
            "residuals",
        ],
    ),
    (
        "C",
        "Validation & attribution",
        [
            "OOF AUC + bootstrap 95% CI",
            "Paired bootstrap + BH",
            "Lineage variance",
            "decomposition (R2)",
            "External attribution:",
            "common-feature vs 0-fill",
            "vs pyComBat correction",
            "Internal CV of the",
            "external-fit model",
            "Morphology increment (LRT)",
            "Subgroup analysis",
        ],
    ),
    (
        "D",
        "Mechanism",
        [
            "scRNA-seq (GSE135337)",
            "QC -> doublet -> Leiden",
            "500 permutations +",
            "matched-gene null",
            "Spatial (GSE171351)",
            "within-slide permutation",
            "",
            "Negative control:",
            "barrier programs absent",
            "from tumour epithelium",
            "",
        ],
    ),
]

fig = plt.figure(figsize=(16, 8.4))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis("off")

W, GAP, Y0, H = 23.0, 1.6, 49.0, 38.0
for i, (key, title, lines) in enumerate(BOXES):
    x = 1.2 + i * (W + GAP)
    ax.add_patch(
        FancyBboxPatch(
            (x, Y0), W, H,
            boxstyle="round,pad=0,rounding_size=1.0",
            linewidth=1.6, edgecolor=COL[key], facecolor="white", zorder=2,
        )
    )
    ax.add_patch(
        FancyBboxPatch(
            (x, Y0 + H - 7.0), W, 7.0,
            boxstyle="round,pad=0,rounding_size=1.0",
            linewidth=0, facecolor=COL[key], zorder=3,
        )
    )
    ax.text(
        x + W / 2, Y0 + H - 3.6, f"{key}   {title}",
        ha="center", va="center", fontsize=13.5, fontweight="bold", color="white", zorder=4,
    )
    ax.text(
        x + 0.9, Y0 + H - 9.0, "\n".join(lines),
        ha="left", va="top", fontsize=9.6, color=INK, linespacing=1.52, zorder=4,
    )
    if i < 3:
        cx = x + W + GAP / 2
        ax.add_patch(
            Polygon(
                [[cx - 0.55, Y0 + H / 2 + 0.7], [cx + 0.75, Y0 + H / 2], [cx - 0.55, Y0 + H / 2 - 0.7]],
                closed=True, color="#4A5568", zorder=3,
            )
        )

# ---- headline ----
ax.add_patch(
    FancyBboxPatch(
        (1.2, 2.0), 97.2, 43.0,
        boxstyle="round,pad=0,rounding_size=1.2",
        linewidth=1.8, edgecolor="black", facecolor="#F7FAFC", zorder=2,
    )
)
ax.text(49.8, 39.8, "Headline results", ha="center", va="center", fontsize=14.5, fontweight="bold", color=INK)
ax.text(
    49.8, 32.0,
    "Nested 5x5 CV: OOF AUC 0.755 (0.686-0.817)      Block ablation: only biomarkers add robustly (+0.082, q=0.021)",
    ha="center", va="center", fontsize=10.6, color=INK,
)
ax.text(
    49.8, 24.6,
    "External common-feature AUC 0.741, but internal CV of the same model 0.504 -> cohort-bound signature, not transportable",
    ha="center", va="center", fontsize=10.6, color=RED,
)
ax.text(
    49.8, 17.2,
    "Composition attribution: lineage scores explain 72% of the CAF program vs 19% of the myeloid program (resistance program R2 0.57)",
    ha="center", va="center", fontsize=10.6, color=INK,
)
ax.text(
    49.8, 9.8,
    "Epithelium-only R2 <= 0.09 for every program -> the barrier signal is stromal (CAF), not tumour-epithelial",
    ha="center", va="center", fontsize=10.6, color=INK,
)

fig.savefig(r"G:\predict\bladder-ici-response-prediction\outputs\figures\fig1_workflow_v2.png", facecolor="white")
fig.savefig(r"G:\predict\bladder-ici-response-prediction\outputs\figures\fig1_workflow_v2.pdf", facecolor="white")
print("saved")
