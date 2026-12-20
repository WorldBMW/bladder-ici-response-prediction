# -*- coding: utf-8 -*-
"""图 5（单细胞）：A 样本×细胞类型组成；B 程序×细胞类型 fold 富集热图；
C fibroblast_caf 在肿瘤上皮的置换零分布。英文、180 mm、300 dpi。

左列 A（上）C（下），右列 B 通高——避免三列并排把面板压扁。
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

sys.path.insert(0, str(Path(__file__).parent))
import fig_style as fs

fs.apply()
OI = fs.OKABE_ITO
P = fs.PALETTE

plt.rcParams.update({
    "font.size": 8,
    "axes.labelsize": 8.6,
    "xtick.labelsize": 7.6,
    "ytick.labelsize": 7.6,
    "legend.fontsize": 6.8,
})

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
M = ROOT / "results" / "metrics"
OUT = ROOT / "results" / "figures"
MM = 1 / 25.4

# ---------------- 数据 ----------------
comp = pd.read_csv(M / "scrna_celltype_composition.csv")
null = pd.read_csv(M / "scrna_enrichment_nulltest.csv")

SAMPLES = ["BC1", "BC2", "BC3", "BC4", "BC5", "BC6", "BC7", "BCN"]
CTS = ["Epithelial_tumor", "Neutrophil", "SPP1_macrophage", "Macrophage",
       "T_cell", "Plasma", "Smooth_muscle"]
CT_NM = {"Epithelial_tumor": "Tumor epithelial", "Neutrophil": "Neutrophil",
         "SPP1_macrophage": "SPP1+ macrophage", "Macrophage": "Macrophage",
         "T_cell": "T cell", "Plasma": "Plasma cell", "Smooth_muscle": "Smooth muscle"}
PAL = [OI["sky"], OI["orange"], OI["blue"], OI["green"], OI["pink"], OI["vermil"], OI["gray"]]

mat = (comp.pivot_table(index="sample", columns="cell_type", values="n",
                        fill_value=0, aggfunc="sum")
       .reindex(index=SAMPLES, columns=CTS, fill_value=0))
frac = mat.div(mat.sum(axis=1), axis=0)

# ---------------- 画布 ----------------
fig = plt.figure(figsize=(180 * MM, 172 * MM))
gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.32], height_ratios=[1.0, 1.0],
                      wspace=0.30, hspace=0.72,
                      left=0.085, right=0.965, top=0.955, bottom=0.145)

# ---- A 组成 ----
axA = fig.add_subplot(gs[0, 0])
x = np.arange(len(SAMPLES))
bottom = np.zeros(len(SAMPLES))
for j, ct in enumerate(CTS):
    v = frac[ct].values
    axA.bar(x, v, bottom=bottom, width=0.72, color=PAL[j], edgecolor="white",
            lw=0.35, label=CT_NM[ct])
    bottom += v
axA.set_xticks(x)
axA.set_xticklabels(SAMPLES)
axA.set_ylim(0, 1.02)
axA.set_ylabel("Cell-type fraction")
axA.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2,
           frameon=False, handlelength=1.0, columnspacing=0.9, handletextpad=0.4)
fs.style_ax(axA, "y")
fs.panel_label(axA, "A", x=-0.16, y=1.03)

# ---- C 零分布 ----
axC = fig.add_subplot(gs[1, 0])
row = null[(null["program"] == "fibroblast_caf") & (null["cell_type"] == "Epithelial_tumor")].iloc[0]
obs, nm, ns = row["observed"], row["null_mean"], row["null_std"]
xs = np.linspace(0, max(obs + 0.4, nm + 3.6 * ns), 400)
pdf = np.exp(-0.5 * ((xs - nm) / ns) ** 2) / (ns * np.sqrt(2 * np.pi))
axC.fill_between(xs, pdf, color=OI["sky"], alpha=0.55, lw=0, label="Null distribution")
axC.axvline(nm, color=OI["gray"], ls="--", lw=1.2, label="Null mean")
axC.axvline(obs, color=OI["orange"], lw=2.0, label="Observed")
axC.text(0.98, 0.34,
         f"fold = {row['fold_enrichment']:.3f}\nempirical p = {row['p_value']:.3f}\n"
         f"n = 31,886 epithelial cells",
         transform=axC.transAxes, ha="right", va="top", fontsize=7,
         bbox=dict(boxstyle="round,pad=0.28", fc="white", ec=OI["gray"], lw=0.6, alpha=0.92))
axC.set_xlabel("Mean expression of gene set")
axC.set_ylabel("Density")
axC.legend(loc="upper left", frameon=False, handlelength=1.2, handletextpad=0.4)
fs.style_ax(axC, "both")
fs.panel_label(axC, "C", x=-0.16, y=1.03)

# ---- B 富集热图 ----
axB = fig.add_subplot(gs[:, 1])
PROGS = ["immune_effector", "apm", "checkpoint", "myeloid", "fibroblast_caf",
         "endothelial", "immune_exclusion", "tcell_inflamed"]
hm = (null.pivot_table(index="program", columns="cell_type", values="fold_enrichment")
      .reindex(index=PROGS, columns=CTS))
V = hm.values
im = axB.imshow(V, cmap="YlOrRd", aspect="auto", vmin=0)
axB.set_xticks(range(len(CTS)))
axB.set_xticklabels([CT_NM[c] for c in CTS], rotation=32, ha="right")
axB.set_yticks(range(len(PROGS)))
axB.set_yticklabels([p.replace("_", " ") for p in PROGS])
axB.set_xlabel("Cell type")
vmax = np.nanmax(V)
for i in range(V.shape[0]):
    for j in range(V.shape[1]):
        v = V[i, j]
        if np.isnan(v):
            continue
        col = "white" if v > 0.55 * vmax else P["dark"]
        axB.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=7.2, color=col)
cb = fig.colorbar(im, ax=axB, fraction=0.035, pad=0.02)
cb.set_label("Fold enrichment", fontsize=8)
cb.ax.tick_params(labelsize=7)
fs.style_ax(axB, "none")
fs.panel_label(axB, "B", x=-0.28, y=1.005)

fig.savefig(OUT / "fig5_scrna_programs.png", dpi=300, facecolor="white")
plt.close(fig)
print("saved fig5_scrna_programs.png")
