"""图 7A 重画：按 ST5（scrna_sample_celltype_counts.csv）真实数据出图。

数据源：outputs/metrics/scrna_sample_celltype_counts.csv（GSE135337 重注释后逐样本计数，
        合计 40,346 细胞，与补充表 ST5 完全一致）。

面板设计（原图只有一个等比例堆叠柱，看不出要表达什么）：
  (A) 各样本细胞类型相对构成（百分比堆叠），柱顶标注该样本细胞总数；
      用于说明原发肿瘤样本 >97% 为上皮细胞、基质/免疫细胞极少。
  (B) 去掉上皮后的非上皮细胞绝对计数堆叠，用于展示免疫与基质构成：
      BC4 以中性粒细胞为主，BCN（配对癌旁）以 SPP1+ 巨噬细胞为主。

输出：results/figures/fig7a_st5_composition.png（300 dpi）
用法：python scripts/redraw_fig7a_from_st5.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fig_style  # noqa: E402

SRC = ROOT / "outputs" / "metrics" / "scrna_sample_celltype_counts.csv"
OUT = ROOT / "results" / "figures" / "fig7a_st5_composition.png"

XLAB = ["BC1", "BC2", "BC3", "BC4", "BC5", "BC6", "BC7", "BCN\n(adjacent normal)"]
TYPES = ["Epithelial_tumor", "SPP1_macrophage", "Macrophage", "T_cell",
         "Neutrophil", "Plasma", "Smooth_muscle"]
LABELS = {
    "Epithelial_tumor": "Epithelial (tumour)",
    "SPP1_macrophage": "SPP1+ macrophage",
    "Macrophage": "Macrophage",
    "T_cell": "T cell",
    "Neutrophil": "Neutrophil",
    "Plasma": "Plasma",
    "Smooth_muscle": "Smooth muscle",
}
COLORS = {
    "Epithelial_tumor": "#B8C4D0",
    "SPP1_macrophage": "#0072B2",
    "Macrophage": "#56B4E9",
    "T_cell": "#009E73",
    "Neutrophil": "#E69F00",
    "Plasma": "#CC79A7",
    "Smooth_muscle": "#8172B3",
}


def main() -> None:
    fig_style.apply()
    df = pd.read_csv(SRC)
    order = ["BC1", "BC2", "BC3", "BC4", "BC5", "BC6", "BC7", "BCN"]
    df = df.set_index("sample").loc[order]
    total = df["Total"].to_numpy()
    counts = df[TYPES]
    pct = counts.div(total, axis=0) * 100.0

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.4),
                             gridspec_kw={"width_ratios": [1, 1], "wspace": 0.28})

    # ---- (A) 相对构成 ----
    ax = axes[0]
    bottom = np.zeros(len(order))
    x = np.arange(len(order))
    for t in TYPES:
        vals = pct[t].to_numpy()
        ax.bar(x, vals, bottom=bottom, width=0.68, color=COLORS[t],
               edgecolor="white", linewidth=0.6, label=LABELS[t])
        bottom += vals
    for i, n in enumerate(total):
        ax.text(i, 101.5, f"n={n:,}", ha="center", va="bottom", fontsize=9,
                color=fig_style.PALETTE["dark"], rotation=0)
    ax.set_xticks(x)
    ax.set_xticklabels(XLAB)
    ax.get_xticklabels()[-1].set_fontweight("bold")
    ax.set_ylabel("Cell-type composition (%)")
    ax.set_ylim(0, 112)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.axvline(6.5, color=fig_style.PALETTE["gray"], lw=1.0, ls=(0, (4, 3)))
    ax.set_title("Relative composition per sample", pad=22)
    fig_style.style_ax(ax, grid_axis="y")
    fig_style.panel_label(ax, "A", x=-0.10)

    # ---- (B) 非上皮细胞绝对计数 ----
    ax = axes[1]
    non_epi_types = [t for t in TYPES if t != "Epithelial_tumor"]
    non_epi = counts[non_epi_types].copy()
    non_epi_total = non_epi.sum(axis=1).to_numpy()
    bottom = np.zeros(len(order))
    for t in non_epi_types:
        vals = non_epi[t].to_numpy()
        ax.bar(x, vals, bottom=bottom, width=0.68, color=COLORS[t],
               edgecolor="white", linewidth=0.6, label=LABELS[t])
        bottom += vals
    for i, n in enumerate(non_epi_total):
        ax.text(i, n + max(non_epi_total) * 0.015, f"{n:,}", ha="center",
                va="bottom", fontsize=9, color=fig_style.PALETTE["dark"])
    ax.set_xticks(x)
    ax.set_xticklabels(XLAB)
    ax.get_xticklabels()[-1].set_fontweight("bold")
    ax.set_ylabel("Non-epithelial cells (count)")
    ax.set_ylim(0, max(non_epi_total) * 1.16)
    ax.axvline(6.5, color=fig_style.PALETTE["gray"], lw=1.0, ls=(0, (4, 3)))
    ax.set_title("Immune and stromal compartment", pad=18)
    fig_style.style_ax(ax, grid_axis="y")
    fig_style.panel_label(ax, "B", x=-0.10)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, -0.06), fontsize=10)
    fig.suptitle("GSE135337 per-sample cell-type composition (ST5, n = 40,346 cells)",
                 fontsize=13, y=1.01)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig_style.save(fig, OUT)


if __name__ == "__main__":
    main()