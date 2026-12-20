"""修图：fig7B 单细胞富集热图（x标签裁切）+ SF9B SHAP 重要性柱状（左标签裁切）。
全部从已存 CSV 重画，不重跑分析。导出 PNG(300dpi)+PDF。"""
from __future__ import annotations
import warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import sys
sys.path.insert(0, str(Path(__file__).parent))
import fig_style as fs
fs.apply()
OI = fs.OKABE_ITO; P = fs.PALETTE
avail = {f.name for f in font_manager.fontManager.ttflist}
FONT = "Arial" if "Arial" in avail else "DejaVu Sans"
plt.rcParams["font.family"] = FONT

ROOT = Path(r"g:\predict\bladder-ici-response-prediction")
M = ROOT / "outputs" / "metrics"; OUT = ROOT / "outputs" / "figures"
CT_NICE = {"Epithelial_tumor":"Tumor epithel.","Macrophage":"Macrophage",
           "Neutrophil":"Neutrophil","Plasma":"Plasma","SPP1_macrophage":"SPP1+ mac.",
           "Smooth_muscle":"Smooth muscle","T_cell":"T cell"}


def redraw_heatmap():
    df = pd.read_csv(M / "scrna_enrichment_nulltest.csv")
    progs = ["immune_effector","apm","checkpoint","myeloid","fibroblast_caf",
             "endothelial","immune_exclusion","tcell_inflamed"]
    cts = ["Epithelial_tumor","Macrophage","Neutrophil","Plasma",
           "SPP1_macrophage","Smooth_muscle","T_cell"]
    mat = df.pivot_table(index="program", columns="cell_type", values="fold_enrichment")\
            .reindex(index=progs, columns=cts)
    fig, ax = plt.subplots(figsize=(8.0, 6.6))
    im = ax.imshow(mat.values, cmap="YlOrRd", aspect="auto", vmin=0)
    ax.set_xticks(range(len(cts))); ax.set_yticks(range(len(progs)))
    ax.set_xticklabels([CT_NICE[c] for c in cts], rotation=30, ha="right", fontsize=10)
    ax.set_yticklabels([p.replace("_", " ") for p in progs], fontsize=10)
    ax.set_xlabel("Cell type", fontsize=11); ax.set_ylabel("Program", fontsize=11)
    for i in range(len(progs)):
        for j in range(len(cts)):
            v = mat.values[i, j]
            col = "white" if v > 12 else P["dark"]
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=8.5, color=col)
    cb = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.02)
    cb.set_label("Fold enrichment", fontsize=10)
    # 关键：底部留足边距，避免标签裁切
    fig.subplots_adjust(left=0.18, right=0.96, top=0.97, bottom=0.18)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"scrna_program_enrichment_heatmap.{ext}", dpi=300,
                    facecolor="white")
    plt.close(fig); print("heatmap saved")


def redraw_shap_bar():
    df = pd.read_csv(M / "feature_importance_shap.csv")
    top = df.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8.0, 5.6))
    ax.barh(top["feature"], top["mean_abs_shap"], color=P["blue"], edgecolor="white", height=0.7)
    ax.set_xlabel("mean(|SHAP value|)", fontsize=11)
    ax.tick_params(axis="y", labelsize=10)
    # 左边距留足，长特征名不被裁
    fig.subplots_adjust(left=0.34, right=0.96, top=0.96, bottom=0.12)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    ax.grid(True, axis="x", color="#E2E8F0", lw=0.7, alpha=0.8)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"feature_importance_bar.{ext}", dpi=300,
                    facecolor="white")
    plt.close(fig); print("shap bar saved")


if __name__ == "__main__":
    redraw_heatmap()
    redraw_shap_bar()
    print("DONE quality fix (csv-based)")
