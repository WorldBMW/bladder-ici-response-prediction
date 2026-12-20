"""重画图8A 空间分布图 + 图8C 相关热图：去掉图内标题、英文、色盲友好配色。
全部从 spatial_spot_scores.csv 读取，不重跑空间流程。"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import spearmanr
import sys
sys.path.insert(0, str(Path(__file__).parent))
import fig_style as fs
fs.apply()
OI = fs.OKABE_ITO; P = fs.PALETTE

ROOT = Path(r"g:\predict\bladder-ici-response-prediction")
M = ROOT / "outputs" / "metrics"
OUT = ROOT / "outputs" / "figures"

spots = pd.read_csv(M / "spatial_spot_scores.csv")
spots["barrier"] = spots[["fibroblast_caf", "endothelial", "immune_exclusion"]].sum(axis=1)
spots["immune"] = spots[["immune_effector", "tcell_inflamed", "apm"]].sum(axis=1)
samples = ["A1", "B1", "C1", "D1"]


def redraw_spatial_maps():
    fig, axes = plt.subplots(2, 4, figsize=(11.0, 5.0))
    for j, s in enumerate(samples):
        sub = spots[spots["sampleID"] == s]
        # 行0：barrier；行1：immune
        for row, (val, cmap, label) in enumerate([
            ("barrier", "magma", "Barrier (CAF / Endo / Excl)"),
            ("immune", "viridis", "Immune (Effector / TIS / APM)")]):
            ax = axes[row, j]
            sc = ax.scatter(sub["x"], sub["y"], c=sub[val], s=6, cmap=cmap,
                            vmin=sub[val].min(), vmax=sub[val].max(),
                            edgecolors="none")
            ax.set_aspect("equal"); ax.axis("off")
            ax.set_title(f"{s}  {label}", fontsize=8.5, color=P["dark"], pad=2)
            plt.colorbar(sc, ax=ax, fraction=0.046, pad=0.02)
    # 无总图题（标题见图注）
    fig.tight_layout(h_pad=0.6, w_pad=0.2)
    fig.savefig(OUT / "spatial_barrier_immune_maps.png", dpi=300, facecolor="white")
    print("spatial maps saved")


def redraw_corr_heatmap():
    progs = ["immune_effector", "apm", "checkpoint", "myeloid", "fibroblast_caf",
             "endothelial", "immune_exclusion", "tcell_inflamed", "proliferation"]
    X = spots[progs].values
    C = np.zeros((len(progs), len(progs)))
    for i in range(len(progs)):
        for j in range(len(progs)):
            C[i, j] = spearmanr(X[:, i], X[:, j]).correlation
    labels = [p.replace("_", " ") for p in progs]
    fig, ax = plt.subplots(figsize=(8.4, 7.2))
    im = ax.imshow(C, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
    ax.set_xticks(range(len(progs))); ax.set_yticks(range(len(progs)))
    ax.set_xticklabels(labels, rotation=90, fontsize=9)
    ax.set_yticklabels(labels, fontsize=9)
    for i in range(len(progs)):
        for j in range(len(progs)):
            col = "white" if abs(C[i, j]) > 0.55 else P["dark"]
            ax.text(j, i, f"{C[i,j]:.2f}", ha="center", va="center", fontsize=8, color=col)
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.02, label="Spearman ρ (spot-level, n=4,086)")
    # 无图内标题
    fig.tight_layout()
    fig.savefig(OUT / "spatial_program_correlation_heatmap.png", dpi=300, facecolor="white")
    print("corr heatmap saved")


if __name__ == "__main__":
    redraw_spatial_maps()
    redraw_corr_heatmap()
    print("SPATIAL DONE")
