"""Bootstrap 置信区间（计划书：Bootstrap 估计置信区间并进行模型间比较）。

按患者（行）有放回重抽样，对任意指标函数估计置信区间。
"""
from __future__ import annotations

from typing import Callable, Dict, Sequence

import numpy as np
import pandas as pd

from . import metrics as M


def bootstrap_ci(y_true: Sequence[int], y_prob: Sequence[float],
                 metric_fn: Callable[[np.ndarray, np.ndarray], float],
                 n_resamples: int = 1000, alpha: float = 0.05,
                 random_state: int = 0) -> Dict[str, float]:
    rng = np.random.default_rng(random_state)
    y_true = np.asarray(y_true); y_prob = np.asarray(y_prob)
    n = len(y_true)
    point = metric_fn(y_true, y_prob)
    vals = []
    for _ in range(n_resamples):
        idx = rng.integers(0, n, size=n)
        yb = y_true[idx]; pb = y_prob[idx]
        if len(np.unique(yb)) < 2:
            continue
        vals.append(metric_fn(yb, pb))
    if not vals:
        return {"point": float(point), "lower": float("nan"), "upper": float("nan")}
    lo, hi = np.quantile(vals, [alpha / 2, 1 - alpha / 2])
    return {"point": float(point), "lower": float(lo), "upper": float(hi)}


def bootstrap_binary_metrics(y_true, y_prob, n_resamples: int = 1000, alpha: float = 0.05,
                             random_state: int = 0) -> Dict[str, Dict[str, float]]:
    out = {}
    for name, fn in [("auc", M.binary_auc), ("auprc", M.binary_auprc)]:
        out[name] = bootstrap_ci(y_true, y_prob, fn, n_resamples, alpha, random_state)
    return out


def compare_models(y_true, prob_a, prob_b, n_resamples: int = 1000,
                   alpha: float = 0.05, random_state: int = 0) -> Dict[str, float]:
    """配对 Bootstrap 比较两个模型的 AUC 差异（H0: AUC_A = AUC_B）。"""
    rng = np.random.default_rng(random_state)
    y_true = np.asarray(y_true); pa = np.asarray(prob_a); pb = np.asarray(prob_b)
    n = len(y_true)
    diffs = []
    for _ in range(n_resamples):
        idx = rng.integers(0, n, size=n)
        yb = y_true[idx]
        if len(np.unique(yb)) < 2:
            continue
        diffs.append(M.binary_auc(yb, pa[idx]) - M.binary_auc(yb, pb[idx]))
    diffs = np.array(diffs)
    lo, hi = np.quantile(diffs, [alpha / 2, 1 - alpha / 2])
    p = 2 * min(np.mean(diffs <= 0), np.mean(diffs >= 0))
    return {"auc_diff": float(np.mean(diffs)), "lower": float(lo), "upper": float(hi),
            "p_value": float(p)}
