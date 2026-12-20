"""核实 + 精确复现 S7 校准表，并把 7 模型的分箱切点/明细补落盘。
读 outputs/metrics/paired_oof_predictions.csv，用 run_review_round2.calibration_stats 的
完全相同口径重算，对比 calibration_by_model.csv / calibration_dca_metrics.json。
"""
from __future__ import annotations
import json, importlib.util, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

ROOT = Path(r"g:\predict\bladder-ici-response-prediction")
MET = ROOT / "outputs" / "metrics"

def logit(p, eps=1e-6):
    p = np.clip(p, eps, 1 - eps); return np.log(p / (1 - p))

def calibration_stats_with_bins(y, p):
    """与 run_review_round2.calibration_stats 逐字一致，额外返回 bins 与 bin 明细。"""
    y = y.astype(int); p = p.astype(float); n = len(y); prev = y.mean()
    brier = float(np.mean((p - y) ** 2))
    brier_ref = float(prev * (1 - prev)); brier_skill = 1 - brier / brier_ref
    lr = LogisticRegression(max_iter=2000).fit(logit(p).reshape(-1, 1), y)
    slope = float(lr.coef_[0, 0]); intercept = float(lr.intercept_[0])
    bins = np.unique(np.quantile(p, np.linspace(0, 1, 11)))
    bin_id = np.digitize(p, bins[1:-1])
    hl_chi2, ece, n_bins = 0.0, 0.0, 0
    rows = []
    for b in sorted(np.unique(bin_id)):
        mask = bin_id == b; nb = int(mask.sum())
        if nb == 0: continue
        obs = float(y[mask].mean()); pred = float(p[mask].mean())
        exp1, exp0 = pred * nb, (1 - pred) * nb
        hl_chi2 += (y[mask].sum() - exp1) ** 2 / exp1 if exp1 > 0 else 0.0
        hl_chi2 += ((~y[mask].astype(bool)).sum() - exp0) ** 2 / exp0 if exp0 > 0 else 0.0
        ece += nb * abs(obs - pred); n_bins += 1
        rows.append({"bin": int(b), "n": nb, "events": int(y[mask].sum()),
                     "pred_mean": pred, "obs_rate": obs, "gap": abs(obs - pred)})
    hl_df = max(1, n_bins - 2)
    hl_p = float(1 - chi2.cdf(hl_chi2, hl_df)); ece = ece / n
    return {"n": n, "events": int(y.sum()), "prevalence": float(prev),
            "auc": float(roc_auc_score(y, p)), "brier": brier, "brier_skill": float(brier_skill),
            "calibration_slope": slope, "calibration_intercept": intercept,
            "ece": float(ece), "hl_chi2": float(hl_chi2), "hl_df": int(hl_df), "hl_p": hl_p,
            "n_bins_actual": n_bins, "bins_raw": bins.tolist(), "bins_detail": rows}

oof = pd.read_csv(MET / "paired_oof_predictions.csv")
y = oof["y"].to_numpy().astype(int)
prob_cols = [c for c in oof.columns if c.startswith("prob_")]
print("models:", prob_cols, "| n =", len(y))

# 读已落盘的表值（真值）
tbl = pd.read_csv(MET / "calibration_by_model.csv") if (MET / "calibration_by_model.csv").exists() else None
json_metrics = json.loads((MET / "calibration_dca_metrics.json").read_text(encoding="utf-8")) if (MET / "calibration_dca_metrics.json").exists() else {}

print("\n=== 逐模型复现对比（真值 table vs 重算 recompute）===")
print(f"{'model':20s} {'HL_tbl':>8s} {'HL_rec':>8s} {'ECE_tbl':>8s} {'ECE_rec':>8s} {'bins':>5s}")
all_bins_rows = []
for c in prob_cols:
    st = calibration_stats_with_bins(y, oof[c].to_numpy())
    model = c.replace("prob_", "")
    hl_t = ece_t = float("nan")
    if tbl is not None and (tbl.model == model).any():
        r = tbl.loc[tbl.model == model].iloc[0]
        hl_t, ece_t = float(r.hl_chi2), float(r.ece)
    print(f"{model:20s} {hl_t:8.3f} {st['hl_chi2']:8.3f} {ece_t:8.4f} {st['ece']:8.4f} {st['n_bins_actual']:5d}")
    for rr in st["bins_detail"]:
        rr2 = {"model": model}; rr2.update(rr); all_bins_rows.append(rr2)

print("\n=== full 模型对账 json（正文校准指标）===")
st = calibration_stats_with_bins(y, oof["prob_full"].to_numpy())
print(f"  json HL_chi2={json_metrics.get('hosmer_lemeshow_chi2'):.4f}  recompute={st['hl_chi2']:.4f}")
print(f"  json HL_p    ={json_metrics.get('hosmer_lemeshow_p'):.4f}  recompute={st['hl_p']:.4f}")
print(f"  json ECE     ={json_metrics.get('ece'):.4f}  recompute={st['ece']:.4f}")
print(f"  json Brier   ={json_metrics.get('brier'):.4f}  recompute={st['brier']:.4f}")
print(f"  json slope   ={json_metrics.get('calibration_slope'):.4f}  recompute={st['calibration_slope']:.4f}")
print(f"  full bins_raw (quantile cutpoints after unique): {[round(x,5) for x in st['bins_raw']]}")

# 补落盘：7 模型分箱明细 + 切点
bins_df = pd.DataFrame(all_bins_rows)
bins_df.to_csv(MET / "calibration_bins_by_model.csv", index=False, encoding="utf-8-sig")
cut_rows = []
for c in prob_cols:
    st = calibration_stats_with_bins(y, oof[c].to_numpy())
    cut_rows.append({"model": c.replace("prob_",""), "n_bins_actual": st["n_bins_actual"],
                     "cutpoints": ";".join(f"{x:.6g}" for x in st["bins_raw"])})
pd.DataFrame(cut_rows).to_csv(MET / "calibration_cutpoints_by_model.csv", index=False, encoding="utf-8-sig")
print("\n落盘: calibration_bins_by_model.csv, calibration_cutpoints_by_model.csv")
print("DONE")
