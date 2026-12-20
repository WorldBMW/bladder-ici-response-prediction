"""可视化：ROC、PRC、校准曲线、DCA、KM 曲线、热图。

中文图注使用 Microsoft YaHei（configs 指定）；缺失时自动回退，不报错。
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence

import matplotlib
matplotlib.use("Agg")  # 无头环境安全
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.metrics import precision_recall_curve, roc_curve


def setup_style(font: str = "Microsoft YaHei", style: str = "whitegrid", dpi: int = 300):
    sns.set_theme(style=style)
    plt.rcParams["figure.dpi"] = dpi
    plt.rcParams["savefig.dpi"] = dpi
    # 禁用 tight：输出物理尺寸精确 = figsize，便于统一全图宽度；
    # 需要紧凑边距的在 savefig 前 fig.tight_layout()
    plt.rcParams["savefig.bbox"] = None
    # 中文字体：尝试指定字体，失败则回退默认
    plt.rcParams["font.sans-serif"] = [font, "SimHei", "Arial Unicode MS", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def _save(fig, path: Optional[str | Path]) -> Optional[Path]:
    if path is None:
        return None
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(p)
    plt.close(fig)
    return p


def plot_roc(y, prob, label: str = "model", title: str = "ROC",
             path: Optional[str | Path] = None):
    fpr, tpr, _ = roc_curve(y, prob)
    auc = np.trapezoid(tpr, fpr)
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot(fpr, tpr, label=f"{label} (AUC={auc:.3f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4)
    ax.set_xlabel("1 - Specificity"); ax.set_ylabel("Sensitivity")
    ax.set_title(title); ax.legend(loc="lower right")
    return _save(fig, path)


def plot_prc(y, prob, label: str = "model", title: str = "Precision-Recall",
             path: Optional[str | Path] = None):
    prec, rec, _ = precision_recall_curve(y, prob)
    ap = np.trapezoid(prec[::-1], rec[::-1])
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot(rec, prec, label=f"{label} (AP={ap:.3f})")
    ax.axhline(np.mean(y), color="k", ls="--", alpha=0.4, label="baseline")
    ax.set_xlabel("Recall"); ax.set_ylabel("Precision")
    ax.set_title(title); ax.legend(loc="lower left")
    return _save(fig, path)


def plot_calibration(y, prob, title: str = "Calibration", n_bins: int = 10,
                     path: Optional[str | Path] = None):
    from sklearn.calibration import calibration_curve
    try:
        frac, mean = calibration_curve(y, prob, n_bins=n_bins, strategy="quantile")
    except Exception:
        mean, frac = np.array([]), np.array([])
    fig, ax = plt.subplots(figsize=(5, 5))
    if len(mean):
        ax.plot(mean, frac, "o-", label="model")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4, label="perfect")
    ax.set_xlabel("Mean predicted probability"); ax.set_ylabel("Fraction of positives")
    ax.set_title(title); ax.legend(loc="lower right")
    return _save(fig, path)


def plot_dca(y, prob, title: str = "Decision Curve Analysis",
             path: Optional[str | Path] = None):
    from ..evaluation.metrics import decision_curve
    df = decision_curve(y, prob)
    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.plot(df["threshold"], df["net_benefit"], label="model")
    ax.plot(df["threshold"], df["net_benefit_all"], "k--", alpha=0.5, label="treat all")
    ax.plot(df["threshold"], df["net_benefit_none"], color="gray", label="treat none")
    ax.set_xlabel("Threshold probability"); ax.set_ylabel("Net benefit")
    ax.set_title(title); ax.legend()
    return _save(fig, path)


def plot_km(time, event, strata, title: str = "Kaplan-Meier",
            path: Optional[str | Path] = None):
    from lifelines import KaplanMeierFitter
    fig, ax = plt.subplots(figsize=(6, 4.5))
    strata = pd.Series(strata)
    for name, sub_idx in strata.groupby(strata).groups.items():
        kmf = KaplanMeierFitter()
        t = pd.Series(time, index=strata.index).loc[sub_idx]
        e = pd.Series(event, index=strata.index).loc[sub_idx]
        kmf.fit(t, event_observed=e, label=f"group={name} (n={len(t)})")
        kmf.plot_survival_function(ax=ax)
    ax.set_xlabel("Time (months)"); ax.set_ylabel("Survival probability")
    ax.set_title(title)
    return _save(fig, path)


def plot_heatmap(df: pd.DataFrame, title: str = "", center_zero: bool = True,
                 path: Optional[str | Path] = None, figsize=(8, 6)):
    fig, ax = plt.subplots(figsize=figsize)
    center = 0 if center_zero else None
    sns.heatmap(df, center=center, cmap="RdBu_r", ax=ax)
    ax.set_title(title)
    return _save(fig, path)
