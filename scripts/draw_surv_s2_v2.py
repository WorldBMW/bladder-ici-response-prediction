# -*- coding: utf-8 -*-
"""补充图 S2 重绘：A 三队列 C-index；B 三队列 HR（对数轴）。180 mm 宽 300 dpi。"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
plt.rcParams["font.family"] = "DejaVu Sans"
OUT = r"G:\predict\bladder-ici-response-prediction\results\figures\survival_cindex_hr_v2.png"

cohorts = ["UC_GENOME", "TCGA-BLCA", "GSE32894"]
subs = ["n=153, ICI", "n=406, non-ICI", "n=224"]
cidx = [0.533, 0.554, 0.551]
hr = [0.437, 4.172, 0.618]
p = [0.458, 0.345, 0.586]

BLUE, ORANGE, GREY = "#2C6FA8", "#C4511F", "#3A3A3A"
fig = plt.figure(figsize=(7.09, 3.05), dpi=300)
axA = fig.add_axes([0.075, 0.175, 0.345, 0.70])
axB = fig.add_axes([0.560, 0.175, 0.400, 0.70])

x = np.arange(3)

# ---- A: C-index ----
axA.axhline(0.5, color="#B03A2E", ls="--", lw=0.9, zorder=1)
axA.plot(x, cidx, ls="none", marker="o", ms=6, mfc=GREY, mec="white", mew=0.6, zorder=3)
for xi, v in zip(x, cidx):
    axA.text(xi, v + 0.0045, f"{v:.3f}", ha="center", va="bottom", fontsize=6.0, color="#1A1A1A")
axA.text(2.28, 0.5008, "0.50", fontsize=5.6, color="#B03A2E", ha="right", va="bottom")
axA.set_ylim(0.478, 0.600)
axA.set_xlim(-0.55, 2.55)
axA.set_yticks([0.50, 0.525, 0.550, 0.575, 0.600])
axA.set_xticks(x)
axA.set_xticklabels([f"{c}\n{s}" for c, s in zip(cohorts, subs)], fontsize=5.6)
axA.set_ylabel("C-index (continuous score)", fontsize=6.6, labelpad=3)
axA.tick_params(axis="y", labelsize=5.8, length=2, pad=1.5)
axA.tick_params(axis="x", length=0, pad=2)
for s in ["top", "right"]:
    axA.spines[s].set_visible(False)
for s in ["left", "bottom"]:
    axA.spines[s].set_color("#999999")
axA.grid(True, axis="y", color="#EBEBEB", lw=0.5, zorder=0)
axA.set_title("A", loc="left", fontsize=9, fontweight="bold", pad=5)

# ---- B: HR ----
axB.axvline(1.0, color="#B03A2E", ls="--", lw=0.9, zorder=1)
cols = [BLUE if v < 1 else ORANGE for v in hr]
axB.plot(hr, x, ls="none", marker="o", ms=6, mfc="white", zorder=2,
         mec="#666666", mew=0.7)
for v, yi, c, pv in zip(hr, x, cols, p):
    axB.plot([v], [yi], marker="o", ms=6, color=c, zorder=3)
    axB.text(v, yi - 0.30, f"{v:.2f} (p={pv:.2f})", ha="center", va="bottom",
             fontsize=5.6, color=c)
axB.set_xscale("log")
axB.set_xlim(0.30, 11.0)
axB.set_ylim(-0.55, 2.55)
axB.set_xticks([0.4, 0.6, 1.0, 2.0, 4.0, 8.0])
axB.set_xticklabels(["0.4", "0.6", "1", "2", "4", "8"], fontsize=5.8)
axB.minorticks_off()
axB.set_yticks(x)
axB.set_yticklabels([f"{c}\n{s}" for c, s in zip(cohorts, subs)], fontsize=5.6)
axB.invert_yaxis()
axB.set_xlabel("Hazard ratio per +1 score unit (log scale)", fontsize=6.6, labelpad=3)
axB.tick_params(axis="x", length=2, pad=1.5)
axB.tick_params(axis="y", length=0, pad=2)
for s in ["top", "right"]:
    axB.spines[s].set_visible(False)
for s in ["left", "bottom"]:
    axB.spines[s].set_color("#999999")
axB.grid(True, axis="x", color="#EBEBEB", lw=0.5, zorder=0)
axB.set_title("B", loc="left", fontsize=9, fontweight="bold", pad=5)

fig.savefig(OUT, dpi=300, facecolor="white")
print("saved", OUT)
