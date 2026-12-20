"""重画三张问题图（统一 fig_style 科研风格、全英文、不重叠）：
  1) external_feature_coverage.png   —— 图4B，39 特征覆盖度
  2) delong_nri_idi.png              —— SF2，ΔAUC/NRI/IDI（去中英混排）
  3) sf3_calibration_combined.png    —— SF3，校准 + DCA（panel 尺寸一致）
  附带同步重画 calibration_oof.png / calibration_dca_quant.png 以保持源图风格一致。
所有数值均取自 outputs/metrics 已核验文件，不改动任何数字。
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys, json, re
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fig_style
fig_style.apply()

M = ROOT / "outputs" / "metrics"
F = ROOT / "outputs" / "figures"
P = fig_style.PALETTE


# ---------- 1. 图4B 特征覆盖度 ----------
def draw_feature_coverage():
    df = pd.read_csv(M / "external_feature_coverage_gap.csv")
    df["present"] = df["in_gse176307"].astype(bool)
    # present 在前、absent 在后，组内按原序（保持特征重要性相关顺序）
    present = df[df["present"]].copy()
    absent = df[~df["present"]].copy()
    d = pd.concat([present, absent], ignore_index=True)
    n = len(d)
    n_present = int(d["present"].sum())
    OI = fig_style.OKABE_ITO
    colors = [OI["blue"] if p else OI["orange"] for p in d["present"]]
    ys = np.arange(n)[::-1]

    fig, ax = plt.subplots(figsize=(6.27, 0.16 * n + 0.8))
    ax.barh(ys, np.ones(n), color=colors, alpha=0.92, edgecolor="white", lw=0.4)
    ax.set_yticks(ys)
    ax.set_yticklabels(d["feature"], fontsize=9)
    ax.set_xlim(0, 1)
    ax.set_xticks([])
    ax.set_xlabel(f"Features present in GSE176307: {n_present}/{n}\n"
                  f"(blue = real, orange = zero-filled)", fontsize=9.5)
    fig_style.style_ax(ax, grid_axis="none")
    for s in ["left", "bottom"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    fig.subplots_adjust(left=0.38, right=0.96, bottom=0.13, top=0.97)
    fig_style.save(fig, F / "external_feature_coverage.png")


# ---------- 2. SF2 ΔAUC / NRI / IDI ----------
def draw_delong():
    df = pd.read_csv(M / "model_comparison_stats.csv")
    # 去掉中文括号，得到纯英文比较标签
    df["comp_eng"] = df["comparison"].str.replace(r"\s*\([^)]*\)", "", regex=True)
    _short = {"clinical+biomarkers": "clin+bio", "pathway_only": "pathway",
              "clinical": "clin", "biomarkers": "bio"}
    def _shorten(s):
        for k, v in _short.items():
            s = s.replace(k, v)
        return s
    labels = [_shorten(c) for c in df["comp_eng"]]
    ys = np.arange(len(df))[::-1]

    fig, axes = plt.subplots(1, 3, figsize=(6.27, 4.2))
    data = [
        (axes[0], df["delta_auc"], df["delong_p"], "Δ AUC (a − b)",
         "DeLong: ΔAUC", P["blue"], P["red"], True),
        (axes[1], df["nri_continuous"], np.ones(len(df)) * np.nan,
         "continuous NRI", "NRI (continuous)", P["green"], P["green"], False),
        (axes[2], df["idi"], df["idi_p"], "IDI",
         "IDI", P["purple"], P["red"], True),
    ]
    for ax, vals, ps, xlab, title, base, sig_col, mark_sig in data:
        if mark_sig:
            cols = [sig_col if (p < 0.05) else base for p in ps]
        else:
            cols = [base] * len(vals)
        ax.barh(ys, vals, color=cols, alpha=0.9, edgecolor="white", lw=0.3, height=0.55)
        ax.axvline(0, color=P["gray"], lw=0.9)
        ax.set_yticks(ys)
        ax.set_yticklabels(labels, fontsize=8.5)
        ax.set_xlabel(xlab)
        ax.set_title(title, fontsize=11, pad=8)
        fig_style.style_ax(ax, grid_axis="x")
        xmax = float(np.nanmax(np.abs(vals)))
        pad = 0.03 * (xmax if xmax > 0 else 0.1)
        for i, (v, p) in enumerate(zip(vals, ps)):
            v = float(v)
            ha = "left" if v >= 0 else "right"
            off = pad if v >= 0 else -pad
            txt = f"{v:+.3f}"
            if mark_sig and (not np.isnan(p)) and p < 0.05:
                txt += f"\np={p:.3f}"
            ax.text(v + off, ys[i], txt, va="center", ha=ha, fontsize=7.5, color=P["dark"])
        ax.margins(x=0.18)
    fig.tight_layout()
    fig_style.save(fig, F / "delong_nri_idi.png")


# ---------- 3. SF3 校准 + DCA（直接从数据画，panel 尺寸一致） ----------
def draw_sf3():
    bins = pd.read_csv(M / "calibration_bins.csv")
    dca = pd.read_csv(M / "dca_net_benefit.csv")
    with open(M / "calibration_dca_metrics.json", encoding="utf-8") as fh:
        m = json.load(fh)

    fig = plt.figure(figsize=(6.27, 4.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0], hspace=0.55, wspace=0.30)

    # (A) 主校准曲线（横跨两列）
    axA = fig.add_subplot(gs[0, :])
    axA.plot([0, 1], [0, 1], "--", color=P["gray"], lw=1.4, label="Ideal")
    axA.plot(bins["pred_mean"], bins["obs_rate"], "-o", color=P["blue"], lw=LINEW,
             ms=6, label="Model")
    axA.set_xlabel("Mean predicted probability")
    axA.set_ylabel("Observed response rate")
    axA.set_xlim(0, 1); axA.set_ylim(0, 1)
    axA.legend(loc="lower right", frameon=True)
    fig_style.style_ax(axA)
    fig_style.panel_label(axA, "A", x=0.0, y=1.02)

    # (B1) 校准量化（带指标文本）
    axB1 = fig.add_subplot(gs[1, 0])
    axB1.plot([0, 1], [0, 1], "--", color=P["gray"], lw=1.2, label="Ideal")
    axB1.plot(bins["pred_mean"], bins["obs_rate"], "-o", color=P["red"], lw=1.8,
              ms=4.5, label="Model")
    txt = (f"Brier = {m['brier']:.3f}\n"
           f"slope = {m['calibration_slope']:.3f}\n"
           f"ECE = {m['ece']:.3f}\n"
           f"HL p = {m['hosmer_lemeshow_p']:.3f}")
    axB1.text(0.04, 0.96, txt, transform=axB1.transAxes, va="top", ha="left",
              fontsize=9, bbox=dict(boxstyle="round,pad=0.35", fc="white",
                                    ec=P["gray"], alpha=0.9))
    axB1.set_xlabel("Predicted probability")
    axB1.set_ylabel("Observed rate")
    axB1.set_xlim(0, 1); axB1.set_ylim(0, 1)
    axB1.legend(loc="lower right", fontsize=8.5, frameon=True)
    fig_style.style_ax(axB1)
    fig_style.panel_label(axB1, "B", x=0.0, y=1.02)

    # (B2) 决策曲线分析
    axB2 = fig.add_subplot(gs[1, 1])
    axB2.plot(dca["threshold"], dca["net_benefit_model"], color=P["blue"], lw=LINEW, label="Model")
    axB2.plot(dca["threshold"], dca["net_benefit_all"], "--", color=P["orange"], lw=1.6, label="Treat all")
    axB2.plot(dca["threshold"], dca["net_benefit_none"], ":", color=P["gray"], lw=1.6, label="Treat none")
    axB2.set_xlabel("Threshold probability")
    axB2.set_ylabel("Net benefit")
    # 图内不放标题（期刊规范），标题交给图注
    axB2.legend(loc="upper right", fontsize=8.5, frameon=True)
    fig_style.style_ax(axB2)
    fig_style.panel_label(axB2, "C", x=0.0, y=1.02)

    fig.tight_layout()
    fig.savefig(F / "sf3_calibration_combined.png", dpi=300, facecolor="white")
    plt.close(fig)
    print("saved:", F / "sf3_calibration_combined.png")


# ---------- 同步重画独立源图（保持风格一致） ----------
def draw_calibration_oof():
    bins = pd.read_csv(M / "calibration_bins.csv")
    fig, ax = plt.subplots(figsize=(6.27, 5.82))
    ax.plot([0, 1], [0, 1], "--", color=P["gray"], lw=1.4, label="Perfect")
    ax.plot(bins["pred_mean"], bins["obs_rate"], "-o", color=P["blue"], lw=LINEW, ms=6, label="Model")
    ax.set_xlabel("Mean predicted probability"); ax.set_ylabel("Fraction of positives")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.legend(loc="lower right", frameon=True)
    fig_style.style_ax(ax)
    fig.tight_layout()
    fig_style.save(fig, F / "calibration_oof.png")


if __name__ == "__main__":
    LINEW = 2.2
    draw_feature_coverage()
    draw_delong()
    draw_calibration_oof()
    draw_sf3()
    print("all done")
