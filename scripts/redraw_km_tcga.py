"""重绘 SF5 (TCGA-BLCA KM)：英文标签 + 风险人数表 + log-rank p。
从管线加载 TCGA_BLCA 并计算耐药程序分（与 run_extra_experiments 一致），不依赖已存中间文件。"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sys
sys.path.insert(0, str(Path(__file__).parent))
import fig_style as fs
fs.apply()
OI = fs.OKABE_ITO; P = fs.PALETTE

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipelines"))
import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.features import pathway_scores, resistance_program_score
from bladder_ici.utils import logging as blog
from lifelines import KaplanMeierFitter
from lifelines.statistics import logrank_test

OUT = ROOT / "outputs" / "figures"


def km_at_risk(times, events, cutpoints):
    """在各 cutpoint 处仍处于风险集的样本数。"""
    n = len(times)
    counts = []
    for t in cutpoints:
        counts.append(int(np.sum(times >= t)))
    return counts


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    c = load_cohort("TCGA_BLCA", cfg, log)
    pw = pathway_scores(c.expr)
    rp = cfg.features.resistance_program
    res = resistance_program_score(pw, include=list(rp.include), exclude=list(rp.exclude), combine=rp.combine)
    df = c.labels.merge(res.rename("resistance_score").reset_index(), on="patient_id", how="inner")
    df = df.dropna(subset=["os_months", "os_event", "resistance_score"]).copy()
    df["os_event"] = df["os_event"].astype(int)
    med = df["resistance_score"].median()
    df["group"] = np.where(df["resistance_score"] >= med, "High resistance score", "Low resistance score")
    print("TCGA KM n =", len(df), "| high =", (df.group == "High resistance score").sum(),
          "| low =", (df.group == "Low resistance score").sum())

    T_high = df[df.group == "High resistance score"]["os_months"].values
    E_high = df[df.group == "High resistance score"]["os_event"].values
    T_low = df[df.group == "Low resistance score"]["os_months"].values
    E_low = df[df.group == "Low resistance score"]["os_event"].values

    kmf_h = KaplanMeierFitter().fit(T_high, E_high, label="High resistance score")
    kmf_l = KaplanMeierFitter().fit(T_low, E_low, label="Low resistance score")
    lr = logrank_test(T_high, E_high, T_low, E_low)
    pval = lr.p_value
    pstr = "p<0.001" if pval < 0.001 else f"p={pval:.3f}"

    fig = plt.figure(figsize=(6.27, 5.13))
    gs = fig.add_gridspec(2, 1, height_ratios=[3.2, 1.0], hspace=0.02)
    ax = fig.add_subplot(gs[0])
    ax_risk = fig.add_subplot(gs[1], sharex=ax)

    kmf_h.plot_survival_function(ax=ax, color=OI["orange"], lw=2.2, ci_show=False)
    kmf_l.plot_survival_function(ax=ax, color=OI["blue"], lw=2.2, ci_show=False)
    # 删失标记
    for kmf, col in [(kmf_h, OI["orange"]), (kmf_l, OI["blue"])]:
        cen_t = kmf.event_table[kmf.event_table["censored"] > 0].index
        s = kmf.survival_function_at_times(cen_t).values
        ax.plot(cen_t, s, "|", color=col, ms=7, mew=1.4)
    ax.text(0.97, 0.95, f"log-rank {pstr}\nmedian split (n={len(df)})",
            transform=ax.transAxes, ha="right", va="top", fontsize=10,
            bbox=dict(boxstyle="round", fc="white", ec=OI["gray"], alpha=0.9))
    ax.set_ylabel("Overall survival probability")
    ax.set_xlabel("")
    ax.set_xlim(0, max(df["os_months"].max(), 1))
    ax.set_ylim(0, 1.02)
    ax.legend(loc="lower left", frameon=False, fontsize=10)
    fs.style_ax(ax, "y")
    plt.setp(ax.get_xticklabels(), visible=False)

    # 风险人数表
    cutpoints = np.arange(0, int(df["os_months"].max()) + 12, 12)
    cutpoints = cutpoints[cutpoints <= df["os_months"].max() + 0.01]
    if cutpoints[-1] < df["os_months"].max():
        cutpoints = np.append(cutpoints, int(df["os_months"].max()))
    risk_h = km_at_risk(T_high, E_high, cutpoints)
    risk_l = km_at_risk(T_low, E_low, cutpoints)
    fig.subplots_adjust(left=0.13, right=0.97, top=0.97, bottom=0.10)
    ax_risk.axis("off")
    for i, t in enumerate(cutpoints):
        ax_risk.text(t, 0.70, str(risk_h[i]), ha="center", va="center", fontsize=9, color=OI["orange"])
        ax_risk.text(t, 0.30, str(risk_l[i]), ha="center", va="center", fontsize=9, color=OI["blue"])
    ax_risk.text(-0.10, 0.70, "High", ha="right", va="center", fontsize=9, color=OI["orange"], transform=ax_risk.transAxes)
    ax_risk.text(-0.10, 0.30, "Low", ha="right", va="center", fontsize=9, color=OI["blue"], transform=ax_risk.transAxes)
    ax_risk.set_xlim(ax.get_xlim())
    ax_risk.text(0.5, -0.35, "Number at risk", ha="center", va="center", fontsize=10,
                 color=P["dark"], transform=ax_risk.transAxes)
    ax.set_xlabel("Time (months)")

    fig.savefig(OUT / "km_tcga_resistance.png", dpi=300, facecolor="white")
    print("km saved | p =", pval)


if __name__ == "__main__":
    main()
