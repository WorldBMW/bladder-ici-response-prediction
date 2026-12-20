"""多面板合并图。

布局策略（避免 panel 被压扁 / 尺寸不一致 / docx 嵌入后过扁）：
  - 竖向堆叠 (ncol=1, 如图4)：aspect-aware，按每张图真实宽高比分配行高，
    保证 panel B（39 标签）获得足够高度、不变形。
  - 横向并列 (ncol>1, 如图6/7/SF9)：固定画布（每列 ~3.7in + 间距，高 4.8in），
    等宽栅格 + imshow 保比例居中；嵌入 docx 时按 6.3in 宽缩放后高度适中（~2.5in）。
  - 所有面板统一左上角 (A)/(B)/(C) 粗体标签。
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "outputs" / "figures"
DST = ROOT / "outputs" / "figures"
DST.mkdir(parents=True, exist_ok=True)

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fig_style
fig_style.apply()


def load(name):
    for base in (SRC, ROOT / "results" / "figures"):
        p = base / name
        if p.exists():
            return mpimg.imread(p)
    raise FileNotFoundError(name)


def montage(images, labels, out_name, ncol=None, base=None, gap=0.06):
    n = len(images)
    ncol = ncol or n
    nrow = (n + ncol - 1) // ncol

    if ncol == 1:
        # 竖向：aspect-aware，宽度固定 base，行高按图真实比例分配
        W = base or 7.6
        aspects = [im.shape[0] / im.shape[1] for im in images]
        H = W * sum(aspects) + 0.5 * nrow
        fig = plt.figure(figsize=(W, H))
        gs = fig.add_gridspec(nrow, 1, height_ratios=aspects, hspace=gap)
        for i, (img, lab) in enumerate(zip(images, labels)):
            ax = fig.add_subplot(gs[i, 0]); ax.imshow(img); ax.axis("off")
            fig_style.panel_label(ax, lab, x=0.0, y=1.01)
    else:
        # 横向：固定画布，等宽列，imshow 保比例居中
        col_w = 3.7
        W = col_w * ncol + 0.5 * (ncol + 1)
        H = 4.8
        fig = plt.figure(figsize=(W, H))
        gs = fig.add_gridspec(nrow, ncol, wspace=gap)
        for i, (img, lab) in enumerate(zip(images, labels)):
            r, c = divmod(i, ncol)
            ax = fig.add_subplot(gs[r, c]); ax.imshow(img); ax.axis("off")
            fig_style.panel_label(ax, lab, x=0.0, y=1.01)
    fig.savefig(DST / out_name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"saved {out_name}  (figsize={W:.1f}x{H:.1f})")


# 主图 4：现为单图 external_combat_roc.png（特征覆盖度已拆为 SF11），不再组合

# 主图 6：单细胞三面板（横向等宽）
montage([load("scrna_composition.png"), load("scrna_program_enrichment_heatmap.png"),
         load("scrna_resistance_null_dist.png")],
        ["A", "B", "C"], "fig6_scrna_combined.png", ncol=3)

# 主图 7：空间三面板
montage([load("spatial_barrier_immune_maps.png"), load("spatial_barrier_vs_immune.png"),
         load("spatial_program_correlation_heatmap.png")],
        ["A", "B", "C"], "fig7_spatial_combined.png", ncol=3)

# 补充图 SF3：由 redraw_problem_figures 直接重绘，不在此拼接（避免 panel 尺寸不一致）

# 补充图 SF9：SHAP 两面板
montage([load("shap_beeswarm.png"), load("feature_importance_bar.png")],
        ["A", "B"], "sf9_shap_combined.png", ncol=2)

print("done")
