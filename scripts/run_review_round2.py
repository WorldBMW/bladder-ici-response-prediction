"""第二轮审稿补充分析（仅基于已保存的 OOF 预测，不重训模型）。

对应审稿意见：
  M2  —— 各模型的概率校准对比（校准指标实现与 run_deep_dive.exp_calibration_dca 完全一致，
         以便复现正文 full_model 的 0.633 / HL p=0.040）；基于「交叉拟合 Platt 校准」的 DCA，
         回应“DCA 基于未校准概率、净获益可能被高估”的质疑。
  M4  —— 亚组 AUC + Bootstrap 95% CI 合并表（描述性，不作亚组间推断）。

输入 : outputs/metrics/paired_oof_predictions.csv, response_oof.csv, subgroup_auc_bootstrap_ci.csv
输出 : outputs/metrics/calibration_by_model.csv
       outputs/metrics/dca_calibrated.csv
       outputs/metrics/subgroup_with_ci.csv
       outputs/metrics/review_round2_summary.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

ROOT = Path(__file__).resolve().parents[1]
MET = ROOT / "outputs" / "metrics"
SEED = 42


def logit(p: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    p = np.clip(p, eps, 1 - eps)
    return np.log(p / (1 - p))


def calibration_stats(y: np.ndarray, p: np.ndarray) -> dict:
    """与 run_deep_dive.exp_calibration_dca 相同实现：L2 逻辑回归斜率、十分位分箱 HL、ECE。"""
    y = y.astype(int)
    p = p.astype(float)
    n = len(y)
    prev = y.mean()

    brier = float(np.mean((p - y) ** 2))
    brier_ref = float(prev * (1 - prev))
    brier_skill = 1 - brier / brier_ref

    lr = LogisticRegression(max_iter=2000).fit(logit(p).reshape(-1, 1), y)
    slope = float(lr.coef_[0, 0])
    intercept = float(lr.intercept_[0])

    bins = np.unique(np.quantile(p, np.linspace(0, 1, 11)))
    bin_id = np.digitize(p, bins[1:-1])
    hl_chi2, ece, n_bins = 0.0, 0.0, 0
    for b in sorted(np.unique(bin_id)):
        mask = bin_id == b
        nb = int(mask.sum())
        if nb == 0:
            continue
        obs = float(y[mask].mean())
        pred = float(p[mask].mean())
        exp1, exp0 = pred * nb, (1 - pred) * nb
        hl_chi2 += (y[mask].sum() - exp1) ** 2 / exp1 if exp1 > 0 else 0.0
        hl_chi2 += ((~y[mask].astype(bool)).sum() - exp0) ** 2 / exp0 if exp0 > 0 else 0.0
        ece += nb * abs(obs - pred)
        n_bins += 1
    hl_df = max(1, n_bins - 2)
    hl_p = float(1 - chi2.cdf(hl_chi2, hl_df))
    ece = ece / n

    return {
        "n": n, "events": int(y.sum()), "prevalence": float(prev),
        "auc": float(roc_auc_score(y, p)),
        "brier": brier, "brier_skill": float(brier_skill),
        "calibration_slope": slope, "calibration_intercept": intercept,
        "ece": float(ece), "hl_chi2": float(hl_chi2), "hl_df": int(hl_df), "hl_p": hl_p,
    }


def cross_fitted_platt(y: np.ndarray, p: np.ndarray, n_splits: int = 5) -> np.ndarray:
    """交叉拟合 Platt：4/5 OOF 拟合校准器，预测剩余 1/5，避免校准器样本内乐观。"""
    out = np.zeros_like(p, dtype=float)
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=SEED)
    x = logit(p).reshape(-1, 1)
    for tr, te in skf.split(x, y):
        lr = LogisticRegression(max_iter=2000).fit(x[tr], y[tr])
        out[te] = lr.predict_proba(x[te])[:, 1]
    return out


def net_benefit(y: np.ndarray, p: np.ndarray, thresholds: np.ndarray) -> pd.DataFrame:
    n = len(y)
    prev = float(y.mean())
    rows = []
    for t in thresholds:
        pred = p >= t
        tp = float(((pred) & (y == 1)).sum())
        fp = float(((pred) & (y == 0)).sum())
        rows.append({
            "threshold": float(t),
            "nb_model": tp / n - fp / n * t / (1 - t),
            "nb_all": prev - (1 - prev) * t / (1 - t),
            "nb_none": 0.0,
        })
    return pd.DataFrame(rows)


def positive_range(d: pd.DataFrame) -> list:
    m = (d["nb_model"] > d["nb_all"]) & (d["nb_model"] > 0)
    if not m.any():
        return []
    return [float(d.loc[m, "threshold"].min()), float(d.loc[m, "threshold"].max())]


def main() -> None:
    oof = pd.read_csv(MET / "paired_oof_predictions.csv")
    y = oof["y"].to_numpy().astype(int)
    prob_cols = [c for c in oof.columns if c.startswith("prob_")]

    rows = []
    for c in prob_cols:
        st = calibration_stats(y, oof[c].to_numpy())
        st["model"] = c.replace("prob_", "")
        rows.append(st)
    cal = pd.DataFrame(rows)[
        ["model", "n", "events", "prevalence", "auc", "brier", "brier_skill",
         "calibration_slope", "calibration_intercept", "ece", "hl_chi2", "hl_df", "hl_p"]
    ]
    cal.round(4).to_csv(MET / "calibration_by_model.csv", index=False, encoding="utf-8-sig")

    # 与既有 full_model 指标对账（应完全复现 0.633 / 0.040）
    old = json.loads((MET / "calibration_dca_metrics.json").read_text(encoding="utf-8"))
    full_row = cal.loc[cal.model == "full"].iloc[0]
    check = {
        "slope_pipeline": old["calibration_slope"], "slope_recomputed": float(full_row.calibration_slope),
        "hl_p_pipeline": old["hosmer_lemeshow_p"], "hl_p_recomputed": float(full_row.hl_p),
        "brier_pipeline": old["brier"], "brier_recomputed": float(full_row.brier),
    }

    thresholds = np.round(np.arange(0.05, 0.61, 0.05), 3)
    dca_rows, summary = [], {}
    for model in ["full", "clinical+biomarkers"]:
        p_raw = oof[f"prob_{model}"].to_numpy()
        p_cal = cross_fitted_platt(y, p_raw)
        d_raw, d_cal = net_benefit(y, p_raw, thresholds), net_benefit(y, p_cal, thresholds)
        st_cal = calibration_stats(y, p_cal)
        for i, t in enumerate(thresholds):
            dca_rows.append({
                "model": model, "threshold": float(t),
                "nb_raw": float(d_raw.loc[i, "nb_model"]),
                "nb_calibrated": float(d_cal.loc[i, "nb_model"]),
                "nb_treat_all": float(d_raw.loc[i, "nb_all"]),
                "nb_none": 0.0,
            })
        summary[model] = {
            "slope_raw": float(full_row.calibration_slope if model == "full" else
                               cal.loc[cal.model == model, "calibration_slope"].iloc[0]),
            "hl_p_raw": float(full_row.hl_p if model == "full" else
                              cal.loc[cal.model == model, "hl_p"].iloc[0]),
            "brier_raw": float(full_row.brier if model == "full" else
                               cal.loc[cal.model == model, "brier"].iloc[0]),
            "after_cross_fitted_calibration": {
                "slope": st_cal["calibration_slope"], "hl_p": st_cal["hl_p"],
                "brier": st_cal["brier"], "auc": st_cal["auc"],
            },
            "nb_positive_range_raw": positive_range(d_raw),
            "nb_positive_range_calibrated": positive_range(d_cal),
            "nb_at_0.20": {
                "raw": float(d_raw.loc[d_raw.threshold == 0.20, "nb_model"].iloc[0]),
                "calibrated": float(d_cal.loc[d_cal.threshold == 0.20, "nb_model"].iloc[0]),
                "treat_all": float(d_raw.loc[d_raw.threshold == 0.20, "nb_all"].iloc[0]),
            },
            "nb_at_0.30": {
                "raw": float(d_raw.loc[d_raw.threshold == 0.30, "nb_model"].iloc[0]),
                "calibrated": float(d_cal.loc[d_cal.threshold == 0.30, "nb_model"].iloc[0]),
                "treat_all": float(d_raw.loc[d_raw.threshold == 0.30, "nb_all"].iloc[0]),
            },
        }
    pd.DataFrame(dca_rows).round(4).to_csv(MET / "dca_calibrated.csv", index=False, encoding="utf-8-sig")

    sg = pd.read_csv(MET / "subgroup_auc_bootstrap_ci.csv")
    sg.round(4).to_csv(MET / "subgroup_with_ci.csv", index=False, encoding="utf-8-sig")

    out = {"reconciliation_with_pipeline": check, "dca": summary}
    (MET / "review_round2_summary.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("\n== calibration_by_model ==")
    print(cal.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
