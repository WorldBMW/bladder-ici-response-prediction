# -*- coding: utf-8 -*-
"""图 7（空间）：A 四张 Visium 切片的屏障/免疫程序空间分布（行共享 colorbar）；
B 非循环免疫程序在 barrier-high/low 的对比 + 屏障-免疫复合分散点；C spot 级程序相关热图。
英文、180 mm、300 dpi。
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).parent))
import fig_style as fs

fs.apply()
OI = fs.OKABE_ITO
P = fs.PALETTE

plt.rcParams.update({
    "font.size": 7.6,
    "axes.labelsize": 8.2,
    "xtick.labelsize": 7.2,
    "ytick.labelsize": 7.2,
    "legend.fontsize": 6.8,
})

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
M = ROOT / "results" / "metrics"
OUT = ROOT / "results" / "figures"
MM = 1 / 25.4

spots = pd.read_csv(M / "spatial_spot_scores.csv")
nullp = pd.read_csv(M / "spatial_barrier_specificity_nulltest.csv").set_index("program")
spots["barrier"] = spots[["fibroblast_caf", "endothelial", "immune_exclusion"]].sum(axis=1)
spots["immune"] = spots[["immune_effector", "tcell_inflamed", "apm"]].sum(axis=1)
SAMPLES = ["A1", "B1", "C1", "D1"]
thr = spots["barrier"].quantile(0.75)
spots["grp"] = np.where(spots["barrier"] >= thr, "high", "low")

fig = plt.figure(figsize=(180 * MM, 196 * MM))
gs = fig.add_gridspec(2, 2, height_ratios=[0.92, 1.0], hspace=0.28, wspace=0.40,
                      left=0.075, right=0.935, top=0.955, bottom=0.105)

# ---------------- A 空间分布 ----------------
sub = gs[0, :].subgridspec(2, 5, width_ratios=[1, 1, 1, 1, 0.10],
                           wspace=0.05, hspace=0.10)
rows = [("barrier", "magma", "Barrier program"), ("immune", "viridis", "Immune program")]
for r, (val, cmap, rname) in enumerate(rows):
    vmin, vmax = spots[val].min(), spots[val].max()
    for j, s in enumerate(SAMPLES):
        ax = fig.add_subplot(sub[r, j])
        d = spots[spots["sampleID"] == s]
        sc = ax.scatter(d["x"], d["y"], c=d[val], s=2.4, cmap=cmap,
                        vmin=vmin, vmax=vmax, edgecolors="none", rasterized=True)
        px = (d["x"].max() - d["x"].min()) * 0.04
        py = (d["y"].max() - d["y"].min()) * 0.04
        ax.set_xlim(d["x"].min() - px, d["x"].max() + px)
        ax.set_ylim(d["y"].min() - py, d["y"].max() + py)
        ax.set_aspect("equal", adjustable="box")
        ax.axis("off")
        ax.set_title(f"{s}", fontsize=7.2, pad=1.5, color=P["dark"])
        if j == 0:
            ax.text(-0.10, 0.5, rname, transform=ax.transAxes, rotation=90,
                    va="center", ha="right", fontsize=7.4, color=P["dark"])
    cax = fig.add_subplot(sub[r, 4])
    cb = fig.colorbar(sc, cax=cax)
    cb.ax.tick_params(labelsize=6.2, pad=1)
    cb.outline.set_visible(False)
fig.text(0.028, 0.945, "(A)", fontsize=13, fontweight="bold", color=P["dark"])

# ---------------- B 箱线 + 散点 ----------------
subB = gs[1, 0].subgridspec(1, 2, width_ratios=[1.0, 1.15], wspace=0.42)
PROGS = ["immune_effector", "tcell_inflamed", "apm"]
PNM = {"immune_effector": "Effector", "tcell_inflamed": "TIS", "apm": "APM"}
axb = fig.add_subplot(subB[0, 0])
hi, lo = spots[spots["grp"] == "high"], spots[spots["grp"] == "low"]
xh = np.arange(len(PROGS))
w = 0.34
b1 = axb.boxplot([hi[p].values for p in PROGS], positions=xh - w / 2, widths=w,
                 patch_artist=True, showfliers=False,
                 medianprops=dict(color=P["dark"], lw=1.2),
                 boxprops=dict(ec=P["dark"], lw=0.7),
                 whiskerprops=dict(color=P["dark"], lw=0.7),
                 capprops=dict(color=P["dark"], lw=0.7))
b2 = axb.boxplot([lo[p].values for p in PROGS], positions=xh + w / 2, widths=w,
                 patch_artist=True, showfliers=False,
                 medianprops=dict(color=P["dark"], lw=1.2),
                 boxprops=dict(ec=P["dark"], lw=0.7),
                 whiskerprops=dict(color=P["dark"], lw=0.7),
                 capprops=dict(color=P["dark"], lw=0.7))
for b in b1["boxes"]:
    b.set_facecolor(OI["blue"])
for b in b2["boxes"]:
    b.set_facecolor(OI["orange"])
for i, p in enumerate(PROGS):
    pv = nullp.loc[p, "p_value"]
    txt = "p < 0.001" if pv < 0.001 else f"p = {pv:.3f}"
    ytop = max(np.max(hi[p]), np.max(lo[p])) * 1.04
    axb.plot([xh[i] - w / 2, xh[i] + w / 2], [ytop, ytop], color=P["dark"], lw=0.8)
    axb.text(xh[i], ytop * 1.012, txt, ha="center", va="bottom", fontsize=6.8)
axb.set_xticks(xh)
axb.set_xticklabels([PNM[p] for p in PROGS])
axb.set_ylabel("Program score")
axb.set_ylim(top=axb.get_ylim()[1] * 1.16)
axb.legend([b1["boxes"][0], b2["boxes"][0]],
           ["Barrier-high (top quartile)", "Barrier-low"],
           frameon=False, loc="upper left", handlelength=1.0, handletextpad=0.4)
fs.style_ax(axb, "y")
fs.panel_label(axb, "B", x=-0.30, y=1.03)

axs = fig.add_subplot(subB[0, 1])
axs.scatter(spots["barrier"], spots["immune"], s=2.0, alpha=0.20,
            color=OI["blue"], edgecolors="none", rasterized=True)
rho, pv = spearmanr(spots["barrier"], spots["immune"])
pstr = "p < 0.001" if pv < 0.001 else f"p = {pv:.3f}"
axs.text(0.03, 0.97, f"ρ = {rho:.3f}\n{pstr}\nn = {len(spots):,} spots",
         transform=axs.transAxes, va="top", ha="left", fontsize=6.9,
         bbox=dict(boxstyle="round,pad=0.26", fc="white", ec=OI["gray"], lw=0.6, alpha=0.92))
axs.set_xlabel("Barrier composite score")
axs.set_ylabel("Immune composite\nscore", fontsize=7.8, labelpad=2)
fs.style_ax(axs, "both")

# ---------------- C 相关热图 ----------------
axC = fig.add_subplot(gs[1, 1])
P9 = ["immune_effector", "apm", "checkpoint", "myeloid", "fibroblast_caf",
      "endothelial", "immune_exclusion", "tcell_inflamed", "proliferation"]
X = spots[P9].values
C = np.eye(len(P9))
for i in range(len(P9)):
    for j in range(len(P9)):
        C[i, j] = spearmanr(X[:, i], X[:, j]).correlation
labels = [p.replace("_", " ") for p in P9]
im = axC.imshow(C, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
axC.set_xticks(range(len(P9)))
axC.set_yticks(range(len(P9)))
axC.set_xticklabels(labels, rotation=55, ha="right", fontsize=6.4)
axC.set_yticklabels(labels, fontsize=6.6)
for i in range(len(P9)):
    for j in range(len(P9)):
        axC.text(j, i, f"{C[i, j]:.2f}", ha="center", va="center", fontsize=5.4,
                 color="white" if abs(C[i, j]) > 0.58 else P["dark"])
cbC = fig.colorbar(im, ax=axC, fraction=0.042, pad=0.02)
cbC.ax.tick_params(labelsize=6.4)
cbC.outline.set_visible(False)
fs.style_ax(axC, "none")
fs.panel_label(axC, "C", x=-0.36, y=1.03)

fig.savefig(OUT / "fig7_spatial.png", dpi=300, facecolor="white")
plt.close(fig)
print("saved fig7_spatial.png")
