# -*- coding: utf-8 -*-
"""第 6 步：缺失填充模拟（交叉拟合，训练队列内部完成）。

问题：外部队列 26/39 个特征缺失。论文把缺失值填 0，得到 AUC 0.462，并据此说
     "0 填充制造了外部评估假象"。但该对比同时改变了特征集（39 vs 11），归因不干净。
本步在 IMvigor210 内部做受控模拟（先按折拟合好模型，再只改测试集缺失方式）：
  (1) 完整特征
  (2) 按 GSE176307 的真实缺失模式置 0
  (3) 同模式置 NaN（管线内 SimpleImputer→训练集中位数）
  (4) 同模式置 NaN 且绕过填充（LightGBM 原生缺失）
  (5) 随机置 0 的比例曲线 k=5..35（每档 30 次重抽）

输出：r3_missingness_sim.csv / r3_missingness_curve.csv
"""
from __future__ import annotations
import sys, logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _r3_common as C

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.model_selection import StratifiedKFold

from bladder_ici.config import load_config
from bladder_ici.evaluation import metrics as M

logging.basicConfig(level=logging.INFO)
cfg = load_config()
log = logging.getLogger("step6")
OUT = C.ROOT / "outputs" / "metrics"
rng = np.random.default_rng(20261220)

train = C.load_cohort_cached("IMvigor210", cfg, log)
X, y, ids, feats = C.build_features(train, cfg)
Xv = X.values

cov = pd.read_csv(OUT / "external_feature_coverage_gap.csv")
missing_cols = [f for f in cov.loc[~cov["in_gse176307"].astype(bool), "feature"] if f in feats]
idx_missing = [feats.index(c) for c in missing_cols]
print("GSE176307 缺失列 %d / %d" % (len(missing_cols), len(feats)))

skf = StratifiedKFold(5, shuffle=True, random_state=42)
folds = list(skf.split(Xv, y))


def make_pipe():
    return Pipeline([
        ("imp", SimpleImputer(strategy="median")),
        ("sc", StandardScaler()),
        ("feat", SelectKBest(f_classif, k="all")),
        ("clf", LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=31,
                               class_weight="balanced", random_state=0, verbose=-1, n_jobs=4)),
    ])


def lgbm_only():
    return LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=31,
                          class_weight="balanced", random_state=0, verbose=-1, n_jobs=4)


log.info("按折拟合模型（5 折 × 2 套）…")
models = [(tr, te, make_pipe().fit(Xv[tr], y[tr]), lgbm_only().fit(Xv[tr], y[tr]))
          for tr, te in folds]
log.info("拟合完成")


def oof_auc(mode, k=None):
    oof = np.full(len(y), np.nan)
    for tr, te, pipe, lgb in models:
        Xte = Xv[te].copy()
        if mode == "pattern0":
            Xte[:, idx_missing] = 0.0
        elif mode == "patternNaN":
            Xte[:, idx_missing] = np.nan
        elif mode == "nativeNaN":
            Xte[:, idx_missing] = np.nan
        elif mode == "random0":
            Xte[:, rng.choice(len(feats), size=k, replace=False)] = 0.0
        if mode == "nativeNaN":
            oof[te] = lgb.predict_proba(Xte)[:, 1]
        else:
            oof[te] = pipe.predict_proba(Xte)[:, 1]
    return M.binary_auc(y, oof)


rows = []
for mode, label in [("complete", "完整特征"), ("pattern0", "缺失模式→置0"),
                    ("patternNaN", "缺失模式→NaN(中位数填充)"),
                    ("nativeNaN", "缺失模式→NaN(LightGBM原生)")]:
    if mode == "complete":
        a = [oof_auc("complete") for _ in range(3)]
    else:
        a = [oof_auc(mode)]
    rows.append({"condition": label, "mode": mode, "reps": len(a),
                 "auc_mean": float(np.mean(a)), "auc_min": float(np.min(a)),
                 "auc_max": float(np.max(a))})
    log.info("%-28s AUC=%.3f", label, np.mean(a))

S = pd.DataFrame(rows)
S.to_csv(OUT / "r3_missingness_sim.csv", index=False)

curve = []
for k in [5, 10, 15, 20, 26, 30, 35]:
    a = [oof_auc("random0", k) for _ in range(30)]
    curve.append({"k_zeroed": k, "frac": k / len(feats), "auc_mean": float(np.mean(a)),
                  "auc_p2_5": float(np.percentile(a, 2.5)),
                  "auc_p97_5": float(np.percentile(a, 97.5))})
    log.info("随机置0 k=%2d: AUC=%.3f (%.3f-%.3f)", k, np.mean(a),
             np.percentile(a, 2.5), np.percentile(a, 97.5))
CV = pd.DataFrame(curve)
CV.to_csv(OUT / "r3_missingness_curve.csv", index=False)

print("\n=== 缺失填充对照（5 折交叉拟合，IMvigor210 内部）===")
print(S.round(4).to_string(index=False))
print("\n=== 随机置 0 比例曲线 ===")
print(CV.round(4).to_string(index=False))
