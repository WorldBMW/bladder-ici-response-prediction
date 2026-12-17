"""为图表压缩生成多面板合并图（Frontiers 投稿用）。

从 outputs/figures 读取现有单图，按布局拼接并加 (A)(B)(C) 面板标签，
写入 outputs/figures/（再同步到 results/figures 与 papers/figures）。
不改动原始单图。
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "outputs" / "figures"
DST = ROOT / "outputs" / "figures"
DST.mkdir(parents=True, exist_ok=True)


def load(name):
    for base in (SRC, ROOT / "results" / "figures"):
        p = base / name
        if p.exists():
            return mpimg.imread(p)
    raise FileNotFoundError(name)


def montage(images, labels, out_name, ncol=None, figsize=None):
    n = len(images)
    ncol = ncol or n
    nrow = (n + ncol - 1) // ncol
    if figsize is None:
        figsize = (4.2 * ncol, 4.0 * nrow)
    fig = plt.figure(figsize=figsize)
    for i, (img, lab) in enumerate(zip(images, labels)):
        ax = fig.add_subplot(nrow, ncol, i + 1)
        ax.imshow(img)
        ax.axis("off")
        ax.set_title(f"({lab})", fontsize=14, fontweight="bold", loc="left", pad=4)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.01, wspace=0.02, hspace=0.06)
    fig.savefig(DST / out_name, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"saved {out_name}")


# ---- 主图 4: 外部验证 ROC + 特征覆盖缺口（2 面板）----
montage([load("external_combat_roc.png"), load("external_feature_coverage.png")],
        ["A", "B"], "fig4_external_combined.png", ncol=2, figsize=(11, 4.6))

# ---- 主图 6: 单细胞（组成 + 富集热图 + 零分布）（3 面板）----
montage([load("scrna_composition.png"), load("scrna_program_enrichment_heatmap.png"),
         load("scrna_resistance_null_dist.png")],
        ["A", "B", "C"], "fig6_scrna_combined.png", ncol=3, figsize=(15, 4.6))

# ---- 主图 7: 空间（组织分布 + barrier-high vs low + 相关热图）（3 面板）----
montage([load("spatial_barrier_immune_maps.png"), load("spatial_barrier_vs_immune.png"),
         load("spatial_program_correlation_heatmap.png")],
        ["A", "B", "C"], "fig7_spatial_combined.png", ncol=3, figsize=(15, 4.6))

# ---- 补充图 SF3: 校准曲线 + DCA 量化（2 面板）----
montage([load("calibration_oof.png"), load("calibration_dca_quant.png")],
        ["A", "B"], "sf3_calibration_combined.png", ncol=2, figsize=(11, 4.6))

# ---- 补充图 SF9: SHAP 蜂群图 + 重要性条形（2 面板）----
montage([load("shap_beeswarm.png"), load("feature_importance_bar.png")],
        ["A", "B"], "sf9_shap_combined.png", ncol=2, figsize=(12, 4.8))

print("done")
