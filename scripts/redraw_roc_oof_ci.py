"""重画图 2 OOF ROC：叠加 95% CI 带并标注 CI，解决审稿人“图 2 缺 CI 标注”。

不改动 bladder_ici 包内 plot_roc；独立读取 response_oof.csv 重绘。
- CI 带：对 (y, prob) 做患者级 1000 次 bootstrap，在固定 FPR 网格上取 TPR 的 2.5/97.5 分位。
- 图例 AUC 及 95% CI 文字：直接读取 feature_ablation_oof.csv 中 full 行的存储值，
  确保图上数字与稿件表 2 完全一致（0.755 / 0.686–0.817）。
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve, auc, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
M = ROOT / "outputs" / "metrics"
OUT = ROOT / "outputs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

oof = pd.read_csv(M / "response_oof.csv")
y = oof["y"].astype(int).values
p = oof["prob"].astype(float).values

# 精确 CI：取自存储的 full_model 行（保证与稿件一致）
ab = pd.read_csv(M / "feature_ablation_oof.csv")
full = ab[ab["tag"] == "full"].iloc[0]
auc_pt = float(full["auc"])
auc_lo = float(full["auc_lower"])
auc_hi = float(full["auc_upper"])

rng = np.random.default_rng(42)
n = len(y)
fpr_grid = np.linspace(0.0, 1.0, 101)
tpr_boot = np.empty((1000, len(fpr_grid)))
auc_boot = np.empty(1000)
for i in range(1000):
    idx = rng.integers(0, n, size=n)
    yb, pb = y[idx], p[idx]
    if len(np.unique(yb)) < 2:
        tpr_boot[i] = fpr_grid
        auc_boot[i] = 0.5
        continue
    fb, tb, _ = roc_curve(yb, pb)
    tpr_boot[i] = np.interp(fpr_grid, fb, tb)
    auc_boot[i] = roc_auc_score(yb, pb)
tpr_lo = np.percentile(tpr_boot, 2.5, axis=0)
tpr_hi = np.percentile(tpr_boot, 97.5, axis=0)

fpr, tpr, _ = roc_curve(y, p)

fig, ax = plt.subplots(figsize=(6.27, 5.66))
ax.fill_between(fpr_grid, np.clip(tpr_lo, 0, 1), np.clip(tpr_hi, 0, 1),
                color="#2B6CB0", alpha=0.18, lw=0,
                label="95% CI (1000 bootstrap)")
ax.plot(fpr, tpr, color="#2B6CB0", lw=2.4,
        label=f"full_model OOF\n(AUC = {auc_pt:.3f}; 95% CI {auc_lo:.3f}–{auc_hi:.3f})")
ax.plot([0, 1], [0, 1], "--", color="#9CA3AF", lw=1.4, label="Reference (AUC = 0.500)")
ax.set_xlim(-0.01, 1.01); ax.set_ylim(-0.01, 1.01)
ax.set_xlabel("1 \u2212 Specificity")
ax.set_ylabel("Sensitivity")
ax.legend(loc="lower right", frameon=True, fancybox=False, fontsize=10)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.grid(True, color="#E2E8F0", lw=0.7, alpha=0.8)
fig.tight_layout()
fig.savefig(OUT / "roc_oof.png", dpi=300, facecolor="white")
plt.close(fig)
print("saved:", OUT / "roc_oof.png")
print(f"AUC={auc_pt:.3f} CI=[{auc_lo:.3f},{auc_hi:.3f}]  "
      f"band_auc_CI=[{np.percentile(auc_boot,2.5):.3f},{np.percentile(auc_boot,97.5):.3f}]")
