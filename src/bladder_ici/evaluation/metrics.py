"""模型评价指标（计划书步骤 7）。

应答：AUC 与 AUPRC（AP）并重，辅以准确率/F1/平衡准确率、Brier；
生存：C-index、时间依赖 AUC；
增量：NRI / IDI；
可视化数据：校准曲线分箱、DCA 净获益。
"""
from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, average_precision_score,
                             balanced_accuracy_score, brier_score_loss, f1_score,
                             roc_auc_score)


# ---------------- 二分类 ----------------

def _finite_mask(y_true, y_prob):
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    mask = np.isfinite(y_true) & np.isfinite(y_prob)
    return y_true[mask], y_prob[mask]


def binary_auc(y_true: Sequence[int], y_prob: Sequence[float]) -> float:
    y_true, y_prob = _finite_mask(y_true, y_prob)
    if len(y_true) == 0 or len(np.unique(y_true)) < 2:
        return float("nan")
    return float(roc_auc_score(y_true, y_prob))


def binary_auprc(y_true, y_prob) -> float:
    y_true, y_prob = _finite_mask(y_true, y_prob)
    if len(y_true) == 0 or len(np.unique(y_true)) < 2:
        return float("nan")
    return float(average_precision_score(y_true, y_prob))


def binary_metrics(y_true, y_prob, threshold: float = 0.5) -> Dict[str, float]:
    y_true, y_prob = _finite_mask(y_true, y_prob)
    y_pred = (y_prob >= threshold).astype(int)
    out = {
        "auc": binary_auc(y_true, y_prob),
        "auprc": binary_auprc(y_true, y_prob),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
    }
    try:
        out["brier"] = float(brier_score_loss(y_true, y_prob))
    except Exception:
        out["brier"] = float("nan")
    return out


def calibration_curve(y_true, y_prob, n_bins: int = 10) -> Tuple[np.ndarray, np.ndarray]:
    """返回 (mean_predicted, fraction_positive)；用分位数等宽分箱。"""
    from sklearn.calibration import calibration_curve
    y_true = np.asarray(y_true); y_prob = np.asarray(y_prob)
    if len(np.unique(y_true)) < 2:
        return np.array([]), np.array([])
    try:
        frac, mean = calibration_curve(y_true, y_prob, n_bins=n_bins, strategy="quantile")
        return mean, frac
    except Exception:
        return np.array([]), np.array([])


# ---------------- 生存 ----------------

def c_index(time, event, risk_score) -> float:
    """Harrell's C-index（高 risk → 高风险）。"""
    from lifelines.utils import concordance_index
    return float(concordance_index(time, -np.asarray(risk_score), event))


def time_dependent_auc(time, event, risk_score, times: Sequence[float] | None = None
                       ) -> pd.DataFrame:
    """简化的累积时间依赖 AUC：在每个时间点 t，病例=事件发生于≤t，对照=生存>t。

    注：未做 IPCW 删失加权，作为探索性指标；正式发表建议用 sksurv / timeROC。
    """
    time = np.asarray(time, dtype=float)
    event = np.asarray(event, dtype=int)
    risk = np.asarray(risk_score, dtype=float)
    if times is None:
        times = np.quantile(time[event == 1], [0.25, 0.5, 0.75])
    rows = []
    for t in times:
        case = (time <= t) & (event == 1)
        control = time > t
        if case.sum() == 0 or control.sum() == 0:
            rows.append({"time": float(t), "auc": float("nan"),
                         "n_case": int(case.sum()), "n_control": int(control.sum())})
            continue
        y = np.concatenate([np.ones(case.sum()), np.zeros(control.sum())])
        s = np.concatenate([risk[case], risk[control]])
        rows.append({"time": float(t), "auc": binary_auc(y, s),
                     "n_case": int(case.sum()), "n_control": int(control.sum())})
    return pd.DataFrame(rows)


# ---------------- 增量价值 NRI / IDI ----------------

def nri(y_true, prob_new, prob_ref, threshold: float = 0.5) -> Dict[str, float]:
    """净重新分类改善（NRI），基于阈值二分类的重分类表。"""
    y_true = np.asarray(y_true)
    pred_new = (np.asarray(prob_new) >= threshold).astype(int)
    pred_ref = (np.asarray(prob_ref) >= threshold).astype(int)
    cases = y_true == 1
    controls = y_true == 0
    # 病例中：新模型上调（ref 0→new 1）记 +1，下调记 -1
    up_case = np.mean((pred_new[cases] == 1) & (pred_ref[cases] == 0)) if cases.sum() else 0.0
    down_case = np.mean((pred_new[cases] == 0) & (pred_ref[cases] == 1)) if cases.sum() else 0.0
    up_ctrl = np.mean((pred_new[controls] == 1) & (pred_ref[controls] == 0)) if controls.sum() else 0.0
    down_ctrl = np.mean((pred_new[controls] == 0) & (pred_ref[controls] == 1)) if controls.sum() else 0.0
    nri_val = (up_case - down_case) - (up_ctrl - down_ctrl)
    return {"nri": float(nri_val), "up_case": float(up_case), "down_case": float(down_case),
            "up_control": float(up_ctrl), "down_control": float(down_ctrl)}


def idi(y_true, prob_new, prob_ref) -> Dict[str, float]:
    """综合判别改善（IDI）= 病例组预测差均值 - 对照组预测差均值。"""
    y_true = np.asarray(y_true)
    d_new = np.asarray(prob_new) - np.asarray(prob_ref)
    cases = y_true == 1; controls = y_true == 0
    s_case = d_new[cases].mean() if cases.sum() else 0.0
    s_ctrl = d_new[controls].mean() if controls.sum() else 0.0
    return {"idi": float(s_case - s_ctrl), "mean_diff_case": float(s_case),
            "mean_diff_control": float(s_ctrl)}


# ---------------- 决策曲线 ----------------

def decision_curve(y_true, y_prob, thresholds: Sequence[float] | None = None) -> pd.DataFrame:
    """决策曲线分析（DCA）：计算各阈值下的净获益 NB。"""
    y_true = np.asarray(y_true); y_prob = np.asarray(y_prob)
    n = len(y_true)
    if thresholds is None:
        thresholds = np.linspace(0.05, 0.95, 19)
    rows = []
    prev = y_true.mean()
    for t in thresholds:
        pred = (y_prob >= t).astype(int)
        tp = ((pred == 1) & (y_true == 1)).sum()
        fp = ((pred == 1) & (y_true == 0)).sum()
        nb = tp / n - fp / n * (t / (1 - t))
        nb_all = prev - (1 - prev) * (t / (1 - t))
        rows.append({"threshold": float(t), "net_benefit": float(nb),
                     "net_benefit_all": float(nb_all), "net_benefit_none": 0.0})
    return pd.DataFrame(rows)
