"""Round 2 重绘：图8B（非循环程序）+ 补充图（循环屏障程序）+ 单细胞补充表。
从已保存的 spatial_spot_scores.csv 与 adata.obs 读取，不重跑分析。"""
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
OI = fs.OKABE_ITO
P = fs.PALETTE

ROOT = Path(r"g:\predict\bladder-ici-response-prediction")
M = ROOT / "outputs" / "metrics"
OUT = ROOT / "outputs" / "figures"


def redraw_fig8b():
    spots = pd.read_csv(M / "spatial_spot_scores.csv")
    null = pd.read_csv(M / "spatial_barrier_specificity_nulltest.csv").set_index("program")
    spots["barrier"] = spots[["fibroblast_caf", "endothelial", "immune_exclusion"]].sum(axis=1)
    spots["immune"] = spots[["immune_effector", "tcell_inflamed", "apm"]].sum(axis=1)
    thr = spots["barrier"].quantile(0.75)
    spots["group"] = np.where(spots["barrier"] >= thr, "Barrier-high", "Barrier-low")
    # 主图只留 3 个不参与屏障分组定义的非循环免疫程序
    progs = ["immune_effector", "tcell_inflamed", "apm"]
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.8))
    ax = axes[0]
    hi = spots[spots["group"] == "Barrier-high"]
    lo = spots[spots["group"] == "Barrier-low"]
    dh = [hi[p].values for p in progs]
    dl = [lo[p].values for p in progs]
    x = np.arange(len(progs)); w = 0.36
    b1 = ax.boxplot(dh, positions=x - w / 2, widths=w, patch_artist=True, showfliers=False)
    b2 = ax.boxplot(dl, positions=x + w / 2, widths=w, patch_artist=True, showfliers=False)
    for b in b1["boxes"]: b.set_facecolor(OI["blue"]); b.set_edgecolor(P["dark"])
    for b in b2["boxes"]: b.set_facecolor(OI["orange"]); b.set_edgecolor(P["dark"])
    for m in b1["medians"] + b2["medians"]: m.set_color(P["dark"]); m.set_linewidth(1.4)
    for i, p in enumerate(progs):
        pv = null.loc[p, "p_value"]
        txt = "p<0.001" if pv < 0.001 else f"p={pv:.3f}"
        ytop = max(np.max(dh[i]), np.max(dl[i])) * 1.03
        ax.plot([x[i] - w / 2, x[i] + w / 2], [ytop, ytop], color=P["dark"], lw=1.0)
        ax.text(x[i], ytop * 1.01, txt, ha="center", va="bottom", fontsize=9)
    ax.set_xticks(x); ax.set_xticklabels([pp.replace("_", " ") for pp in progs], fontsize=10)
    ax.set_ylabel("Program score")
    ax.legend([b1["boxes"][0], b2["boxes"][0]], ["Barrier-high (top quartile)", "Barrier-low"],
              frameon=False, fontsize=9, loc="upper left")
    fs.style_ax(ax, "y")

    ax2 = axes[1]
    ax2.scatter(spots["barrier"], spots["immune"], s=4, alpha=0.22, color=OI["blue"], edgecolors="none")
    rho, pv = spearmanr(spots["barrier"], spots["immune"])
    pstr = "p<0.001" if pv < 0.001 else f"p={pv:.2e}"
    ax2.text(0.03, 0.96, f"Spearman ρ = {rho:.3f}\n{pstr}\n(n = {len(spots)} spots)",
             transform=ax2.transAxes, va="top", fontsize=10,
             bbox=dict(boxstyle="round", fc="white", ec=OI["gray"], alpha=0.92))
    ax2.set_xlabel("Barrier composite score"); ax2.set_ylabel("Immune composite score")
    fs.style_ax(ax2, "both")
    fig.tight_layout(w_pad=2.5)
    fs.save(fig, OUT / "spatial_barrier_vs_immune.png")

    # 补充图：3 个屏障程序（参与分组定义，循环），移入补充材料
    bprogs = ["fibroblast_caf", "endothelial", "immune_exclusion"]
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    dh = [hi[p].values for p in bprogs]; dl = [lo[p].values for p in bprogs]
    x = np.arange(len(bprogs))
    b1 = ax.boxplot(dh, positions=x - w / 2, widths=w, patch_artist=True, showfliers=False)
    b2 = ax.boxplot(dl, positions=x + w / 2, widths=w, patch_artist=True, showfliers=False)
    for b in b1["boxes"]: b.set_facecolor(OI["blue"]); b.set_edgecolor(P["dark"])
    for b in b2["boxes"]: b.set_facecolor(OI["orange"]); b.set_edgecolor(P["dark"])
    for m in b1["medians"] + b2["medians"]: m.set_color(P["dark"])
    for i, p in enumerate(bprogs):
        pv = null.loc[p, "p_value"]
        txt = "p<0.001" if pv < 0.001 else f"p={pv:.3f}"
        ytop = max(np.max(dh[i]), np.max(dl[i])) * 1.04
        ax.plot([x[i] - w / 2, x[i] + w / 2], [ytop, ytop], color=P["dark"], lw=1.0)
        ax.text(x[i], ytop * 1.012, txt, ha="center", va="bottom", fontsize=9)
    ax.set_xticks(x); ax.set_xticklabels([pp.replace("_", " ") for pp in bprogs])
    ax.set_ylabel("Program score")
    # 图例放上方居中，避免压住 p 值标注（图内不放标题，标题见图注）
    ax.legend([b1["boxes"][0], b2["boxes"][0]], ["Barrier-high", "Barrier-low"],
              frameon=False, fontsize=9, loc="lower center",
              bbox_to_anchor=(0.5, -0.18), ncol=2)
    fs.style_ax(ax, "y")
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"sf_barrier_programs_circular.{ext}", dpi=300,
                    bbox_inches="tight", facecolor="white")
    plt.close(fig)


def make_scrna_tables():
    import scanpy as sc
    adata = sc.read_h5ad(ROOT / "data" / "processed" / "scrna_gse135337_reannotated.h5ad")
    obs = adata.obs
    order = ["BC1", "BC2", "BC3", "BC4", "BC5", "BC6", "BC7", "BCN"]
    # 每样本 QC
    qc = obs.groupby("sample").agg(
        n_cells=("cell_id", "size"),
        median_n_genes=("n_genes", "median"),
        median_total_counts=("total_counts", "median"),
        median_pct_mt=("pct_counts_mt", "median"),
    ).reindex(order).round(1)
    qc.to_csv(M / "scrna_sample_qc.csv")
    # 样本 × 细胞类型计数（宽表）
    ct = pd.crosstab(obs["sample"], obs["cell_type"]).reindex(index=order).fillna(0).astype(int)
    ct_order = ["Epithelial_tumor", "Neutrophil", "SPP1_macrophage", "Macrophage",
                "T_cell", "Plasma", "Smooth_muscle"]
    ct = ct.reindex(columns=[c for c in ct_order if c in ct.columns], fill_value=0)
    ct["Total"] = ct.sum(axis=1)
    ct.to_csv(M / "scrna_sample_celltype_counts.csv")
    print("saved scrna_sample_qc.csv and scrna_sample_celltype_counts.csv")
    print(qc.to_string())
    print(ct.to_string())


if __name__ == "__main__":
    redraw_fig8b()
    make_scrna_tables()
    print("ROUND2 DONE")
