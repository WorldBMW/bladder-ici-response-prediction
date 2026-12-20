"""2026-12-20 图件核对后的三处修正（数值一律取自已核验指标文件，不重算、不改数字）：

  图 2  Figure2_calibration.png  —— 合并重复面板：A 校准曲线 + 指标框，B 决策曲线分析
  图 4  Figure4_survival.png     —— HR/p 标注统一为三位有效数字（0.437 / 4.17 / 0.618；p=0.458 / 0.345 / 0.586）
  图 8  Figure8_subgroup_forest.png —— 图例移至左下，避免压住 TMB<8 组的 95% CI（数值直接取 subgroup_with_ci.csv）

输出到 papers/Manuscript_Figures/（稿件图主目录），并同步一份到 outputs/figures/。
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import json
import shutil
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "outputs" / "metrics").is_dir())
import sys
sys.path.insert(0, str(ROOT / "scripts"))
import fig_style
fig_style.apply()

M = ROOT / "outputs" / "metrics"
OUT = ROOT / "outputs" / "figures"
MF = ROOT / "papers" / "Manuscript_Figures"
BAK = MF / "_backup_20261220"
P = fig_style.PALETTE
LINEW = fig_style.LINEW


# ---------------------------------------------------------------- 图 2 校准 + DCA
def fig2():
    bins = pd.read_csv(M / "calibration_bins.csv")
    dca = pd.read_csv(M / "dca_net_benefit.csv")
    with open(M / "calibration_dca_metrics.json", encoding="utf-8") as fh:
        m = json.load(fh)

    fig, (axA, axB) = plt.subplots(1, 2, figsize=(6.9, 3.05))

    axA.plot([0, 1], [0, 1], "--", color=P["gray"], lw=1.4, label="Ideal")
    axA.plot(bins["pred_mean"], bins["obs_rate"], "-o", color=P["blue"], lw=LINEW,
             ms=5, label="Model")
    txt = (f"Brier = {m['brier']:.3f}\n"
           f"slope = {m['calibration_slope']:.3f}\n"
           f"ECE = {m['ece']:.3f}\n"
           f"HL p = {m['hosmer_lemeshow_p']:.3f}")
    axA.text(0.04, 0.96, txt, transform=axA.transAxes, va="top", ha="left", fontsize=8.5,
             bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=P["gray"], alpha=0.95))
    axA.set_xlabel("Predicted probability")
    axA.set_ylabel("Observed response rate")
    axA.set_xlim(0, 1); axA.set_ylim(0, 1)
    axA.legend(loc="lower right", fontsize=8.5, frameon=True)
    fig_style.style_ax(axA)
    fig_style.panel_label(axA, "A")

    axB.plot(dca["threshold"], dca["net_benefit_model"], color=P["blue"], lw=LINEW, label="Model")
    axB.plot(dca["threshold"], dca["net_benefit_all"], "--", color=P["orange"], lw=1.6, label="Treat all")
    axB.plot(dca["threshold"], dca["net_benefit_none"], ":", color=P["gray"], lw=1.6, label="Treat none")
    axB.set_xlabel("Threshold probability")
    axB.set_ylabel("Net benefit")
    axB.legend(loc="lower left", fontsize=8.5, frameon=True)
    fig_style.style_ax(axB)
    fig_style.panel_label(axB, "B")

    fig.tight_layout()
    fig.savefig(MF / "Figure2_calibration.png", dpi=300, facecolor="white")
    shutil.copyfile(MF / "Figure2_calibration.png", OUT / "sf3_calibration_combined.png")
    plt.close(fig)
    print("saved Figure2_calibration.png")


# ---------------------------------------------------------------- 图 4 生存分析
def fig4():
    d = pd.read_csv(M / "resistance_score_cohort_consistency.csv")
    t = pd.read_csv(M / "tcga_univariate_survival.csv")
    tc = t[t["feature"] == "resistance_score"].iloc[0]

    rows = [("UC_GENOME", "n=153, ICI", d[d["cohort"] == "UC_GENOME"].iloc[0], P["blue"]),
            ("TCGA-BLCA", "n=406, non-ICI", None, P["orange"]),
            ("GSE32894", "n=224", d[d["cohort"] == "GSE32894"].iloc[0], P["blue"])]
    lab = [f"{n}\n{s}" for n, s, _, _ in rows]
    cidx = [rows[0][2]["c_index"], tc["c_index"], rows[2][2]["c_index"]]
    hr = [rows[0][2]["hr"], tc["hr"], rows[2][2]["hr"]]
    pv = [rows[0][2]["logrank_p"], tc["logrank_p"], rows[2][2]["logrank_p"]]
    cols = [r[3] for r in rows]

    fig, (axA, axB) = plt.subplots(1, 2, figsize=(7.4, 3.5),
                                   gridspec_kw=dict(width_ratios=[1.1, 1.0], wspace=0.60))

    x = np.arange(3)
    axA.axhline(0.5, ls="--", color=P["red"], lw=1.2, alpha=0.7)
    axA.scatter(x, cidx, s=55, color=P["dark"], zorder=3)
    for i, v in enumerate(cidx):
        axA.annotate(f"{v:.3f}", (i, v), textcoords="offset points", xytext=(0, 11),
                     ha="center", fontsize=9)
    axA.set_xticks(x); axA.set_xticklabels(lab, fontsize=8)
    axA.set_ylim(0.487, 0.606)
    axA.set_ylabel("C-index (continuous score)", fontsize=11)
    axA.text(2.45, 0.5025, "0.50", color=P["red"], fontsize=8, ha="right")
    axA.set_xlim(-0.6, 2.6)
    fig_style.style_ax(axA, "y")
    fig_style.panel_label(axA, "A", x=-0.15)

    y = np.arange(3)[::-1]
    axB.set_xscale("log")
    axB.axvline(1.0, ls="--", color=P["red"], lw=1.2, alpha=0.7)
    axB.scatter(hr, y, s=95, color=cols, zorder=3, edgecolor="white", linewidth=0.6)
    for h, p, v in zip(hr, pv, y):
        axB.annotate(f"{h:.3g} (p={p:.3f})", (h, v), textcoords="offset points",
                     xytext=(0, 13), ha="center", va="bottom", fontsize=8.5,
                     color=P["blue"] if h < 1 else P["orange"])
    axB.set_yticks(y); axB.set_yticklabels(lab, fontsize=8)
    axB.set_xlim(0.3, 9.0); axB.set_ylim(-0.7, 2.85)
    axB.set_xlabel("Hazard ratio (+1 score unit, log scale)", fontsize=10)
    axB.set_xticks([0.4, 0.6, 1, 2, 4, 8])
    axB.set_xticklabels(["0.4", "0.6", "1", "2", "4", "8"], fontsize=8.5)
    fig_style.style_ax(axB, "x")
    fig_style.panel_label(axB, "B", x=-0.15)

    fig.subplots_adjust(left=0.105, right=0.955, bottom=0.215, top=0.885)
    fig.savefig(MF / "Figure4_survival.png", dpi=300, facecolor="white")
    shutil.copyfile(MF / "Figure4_survival.png", OUT / "resistance_score_survival_combined.png")
    plt.close(fig)
    print("saved Figure4_survival.png")


# ---------------------------------------------------------------- 图 8 亚组森林
def fig8():
    d = pd.read_csv(M / "subgroup_with_ci.csv")
    order = ["TMB<8", "TMB>=8", "desert", "excluded", "inflamed", "Y", "N", "M", "F"]
    nm = {"TMB<8": "TMB: <8 mut/Mb", "TMB>=8": "TMB: ≥8 mut/Mb",
          "desert": "Immune phenotype: desert", "excluded": "Immune phenotype: excluded",
          "inflamed": "Immune phenotype: inflamed", "Y": "Prior BCG: Yes", "N": "Prior BCG: No",
          "M": "Sex: Male", "F": "Sex: Female"}
    rows = []
    for _, r in d.iterrows():
        rows.append((nm[r["subgroup"]], f"{nm[r['subgroup']]} (n={int(r['n'])})", int(r["n"]),
                     r["auc"], r["lo"], r["hi"]))
    res = pd.DataFrame(rows, columns=["key", "label", "n", "auc", "lo", "hi"])
    res["ord"] = res["key"].map({nm[k]: i for i, k in enumerate(order)})
    res = res.sort_values("ord").reset_index(drop=True)

    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    y = np.arange(len(res))[::-1]
    ax.errorbar(res["auc"], y, xerr=[res["auc"] - res["lo"], res["hi"] - res["auc"]],
                fmt="o", color=P["blue"], ecolor=P["blue"], elinewidth=1.6, capsize=4, ms=6)
    ax.axvline(0.5, ls="--", color=P["gray"], lw=1.3, label="Chance (AUC=0.5)")
    ax.set_yticks(y); ax.set_yticklabels(res["label"], fontsize=9.5)
    ax.set_xlabel("OOF AUC (95% CI, bootstrap)")
    ax.set_xlim(0, 1.02)
    for yy, v in zip(y, res["auc"]):
        ax.text(1.03, yy, f"{v:.3f}", va="center", ha="left", fontsize=9, clip_on=False)
    ax.legend(frameon=False, loc="lower left", fontsize=9)
    fig_style.style_ax(ax, "x")
    fig.tight_layout()
    fig.savefig(MF / "Figure8_subgroup_forest.png", dpi=300, facecolor="white")
    shutil.copyfile(MF / "Figure8_subgroup_forest.png", OUT / "subgroup_auc_forest.png")
    plt.close(fig)
    print("saved Figure8_subgroup_forest.png")


if __name__ == "__main__":
    BAK.mkdir(exist_ok=True)
    for f in ["Figure2_calibration.png", "Figure4_survival.png", "Figure8_subgroup_forest.png"]:
        src = MF / f
        if src.exists() and not (BAK / f).exists():
            shutil.copyfile(src, BAK / f)
    fig2()
    fig4()
    fig8()
    print("done; backups in", BAK)
