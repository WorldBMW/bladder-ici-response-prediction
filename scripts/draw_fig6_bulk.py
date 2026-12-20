# -*- coding: utf-8 -*-
"""图 6（bulk 谱系）：A 八条谱系 marker 评分与耐药程序分的 Spearman ρ；
B–D CAF / 髓系 / 上皮评分的散点与线性拟合。英文、180 mm、300 dpi。

A 通栏 + B/C/D 并排：8 行条形在 180 mm 内可读，3 个散点各约 55 mm。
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
    "font.size": 8.5,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 7.8,
})

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
M = ROOT / "results" / "metrics"
OUT = ROOT / "results" / "figures"
MM = 1 / 25.4


def fmt_p(p):
    if p < 0.001:
        return "p < 0.001"
    return f"p = {p:.3f}"


# ---------------- 数据 ----------------
sc = pd.read_csv(M / "lineage_marker_scores.csv")
res = pd.read_csv(M / "resistance_score_imvigor210.csv")
# 两表均由同一表达矩阵的列派生、逐行同序，直接按位置拼接（patient_id 中有 10285.0/10285.1
# 这类小数后缀，取整做键会碰撞）
assert len(sc) == len(res) and np.allclose(sc["patient_id"].values, res["patient_id"].values)
d = pd.concat([sc.reset_index(drop=True), res[["resistance_score"]].reset_index(drop=True)], axis=1)
print("merged n =", len(d))

LABEL = {
    "Fibroblast_CAF": "CAF",
    "Myeloid": "Myeloid",
    "Endothelial": "Endothelial",
    "T_cell": "T cell",
    "B_plasma": "B / plasma",
    "SPP1_macrophage": "SPP1+ macrophage",
    "Neutrophil": "Neutrophil",
    "Epithelial": "Epithelial",
}
cols = ["Fibroblast_CAF", "Myeloid", "Endothelial", "T_cell",
        "B_plasma", "SPP1_macrophage", "Neutrophil", "Epithelial"]
rows = []
for c in cols:
    rho, p = spearmanr(d["resistance_score"], d[c])
    rows.append((LABEL[c], rho, p))
bar = pd.DataFrame(rows, columns=["label", "rho", "p"]).sort_values("rho")

# ---------------- 画布 ----------------
W = 180 * MM
fig = plt.figure(figsize=(W, 148 * MM))
gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.45],
                      hspace=0.46, wspace=0.42,
                      left=0.205, right=0.975, top=0.945, bottom=0.085)

# ---- A：相关系数条形 ----
axA = fig.add_subplot(gs[0, :])
y = np.arange(len(bar))
colors = [OI["blue"] if v < 0 else OI["orange"] for v in bar["rho"]]
axA.barh(y, bar["rho"], color=colors, edgecolor="white", height=0.68)
axA.axvline(0, color=P["dark"], lw=0.9)
for i, (v, pv) in enumerate(zip(bar["rho"], bar["p"])):
    off = 0.018 if v >= 0 else -0.018
    axA.text(v + off, i, f"{v:.2f}", va="center",
             ha="left" if v >= 0 else "right", fontsize=7.6, color=P["dark"])
axA.set_yticks(y)
axA.set_yticklabels(bar["label"], fontsize=8)
axA.set_xlim(-0.40, 0.82)
axA.set_xlabel("Spearman ρ vs resistance program score (IMvigor210, n = 348)", fontsize=8.6)
fs.style_ax(axA, "x")
fs.panel_label(axA, "A", x=-0.115, y=1.02)

# ---- B–D：散点 + 拟合 ----
panels = [("Fibroblast_CAF", "CAF score"),
          ("Myeloid", "Myeloid score"),
          ("Epithelial", "Epithelial score")]
for k, (col, xlab) in enumerate(panels):
    ax = fig.add_subplot(gs[1, k])
    xv = d[col].values
    yv = d["resistance_score"].values
    rho, p = spearmanr(xv, yv)
    ax.scatter(xv, yv, s=7, alpha=0.42, color=OI["blue"] if col == "Epithelial" else OI["orange"],
               edgecolors="none")
    z = np.polyfit(xv, yv, 1)
    xs = np.linspace(xv.min(), xv.max(), 50)
    ax.plot(xs, np.polyval(z, xs), color=P["dark"], lw=1.4)
    ax.text(0.04, 0.96, f"ρ = {rho:.2f}\n{fmt_p(p)}", transform=ax.transAxes,
            va="top", ha="left", fontsize=8,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=OI["gray"], lw=0.6, alpha=0.92))
    ax.set_xlabel(xlab)
    if k == 0:
        ax.set_ylabel("Resistance program score")
    else:
        ax.set_yticklabels([])
    fs.style_ax(ax, "both")
    fs.panel_label(ax, "BCD"[k], x=-0.22, y=1.02)

fig.savefig(OUT / "fig6_bulk_lineage.png", dpi=300, facecolor="white")
plt.close(fig)
print("saved fig6_bulk_lineage.png")
