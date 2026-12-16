"""免疫治疗应答建模：嵌套患者级交叉验证 + 概率校准（计划书步骤 2、7）。

设计要点：
- 特征选择（SelectKBest）与超参调优嵌在折内，避免信息泄漏；
- 按患者划分（GroupKFold），同一患者全部样本进入同一折；
- 类别不平衡用 class_weight=balanced + 概率校准，不使用 SMOTE；
- 输出 OOF 预测概率用于 Bootstrap 置信区间与校准曲线。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.feature_selection import SelectKBest, VarianceThreshold, f_classif
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ..config import Config
from .calibration import wrap_calibrated
from .factory import build_base_model, feature_selection_grid, param_grid


@dataclass
class NestedCVResult:
    oof: pd.DataFrame            # patient_id, y, prob, fold
    cv_metrics: Dict[str, float] = field(default_factory=dict)
    best_params: Dict = field(default_factory=dict)
    final_model: Optional[object] = None
    feature_names: List[str] = field(default_factory=list)


def _make_pipeline(model_name: str, cfg: Config) -> Pipeline:
    base = build_base_model(model_name, class_weight=cfg.response_model.class_weight,
                            random_state=cfg.project.random_seed)
    return Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("var", VarianceThreshold(threshold=0.0)),
        ("scale", StandardScaler()),
        ("feat", SelectKBest(score_func=f_classif, k="all")),
        ("clf", base),
    ])


def _valid_k_grid(n_features: int) -> List:
    ks = [k for k in [10, 20, 40] if k < n_features]
    ks.append("all")
    return ks


class ResponseExperiment:
    def __init__(self, cfg: Config, model_name: Optional[str] = None):
        self.cfg = cfg
        self.model_name = (model_name or cfg.response_model.model_name).lower()
        self.calibration = cfg.response_model.calibration
        self.outer = cfg.response_model.nested_cv.outer_splits
        self.inner = cfg.response_model.nested_cv.inner_splits
        self.repeats = cfg.response_model.nested_cv.repeats
        self.seed = int(cfg.project.random_seed)
        self.feature_names: List[str] = []

    def _search(self, X, y, groups, base_pipeline: Pipeline) -> GridSearchCV:
        n_features = X.shape[1]
        grid = {"feat__k": _valid_k_grid(n_features)}
        grid.update(param_grid(self.model_name))
        cv = GroupKFold(self.inner)
        gs = GridSearchCV(base_pipeline, grid, scoring="roc_auc", cv=cv,
                          n_jobs=-1, refit=True, error_score="raise")
        gs.fit(X, y, groups=groups)
        return gs

    def run(self, X: pd.DataFrame, y: np.ndarray, patient_ids: np.ndarray) -> NestedCVResult:
        """运行嵌套交叉验证并拟最终模型。X 为数值特征矩阵（不含 patient_id）。"""
        self.feature_names = list(X.columns)
        Xv = X.values
        groups = patient_ids
        outer_cv = GroupKFold(self.outer)

        oof_rows: List[Dict] = []
        fold_aucs: List[float] = []

        for fold, (tr_idx, te_idx) in enumerate(outer_cv.split(Xv, y, groups=groups)):
            X_tr, X_te = Xv[tr_idx], Xv[te_idx]
            y_tr, y_te = y[tr_idx], y[te_idx]
            g_tr = groups[tr_idx]
            pipe = _make_pipeline(self.model_name, self.cfg)
            gs = self._search(X_tr, y_tr, g_tr, pipe)
            best = gs.best_estimator_
            # 在 outer-train 上校准后预测 outer-test（OOF）
            cal = wrap_calibrated(best, method=self.calibration, cv=3,
                                  random_state=self.seed + fold)
            cal.fit(X_tr, y_tr)
            prob = cal.predict_proba(X_te)[:, 1]
            from ..evaluation.metrics import binary_auc
            fold_aucs.append(binary_auc(y_te, prob))
            for i, idx in enumerate(te_idx):
                oof_rows.append({"patient_id": groups[idx], "y": int(y_te[i]),
                                 "prob": float(prob[i]), "fold": fold})

        oof = pd.DataFrame(oof_rows).sort_values("patient_id").reset_index(drop=True)
        # 最终模型：在全量数据上重新调参 + 校准
        final_pipe = _make_pipeline(self.model_name, self.cfg)
        gs_all = self._search(Xv, y, groups, final_pipe)
        final_best = gs_all.best_estimator_
        final_model = wrap_calibrated(final_best, method=self.calibration, cv=3,
                                      random_state=self.seed)
        final_model.fit(Xv, y)

        cv_metrics = {
            "cv_auc_mean": float(np.mean(fold_aucs)),
            "cv_auc_std": float(np.std(fold_aucs)),
            "n_outer": self.outer,
        }
        return NestedCVResult(oof=oof, cv_metrics=cv_metrics, best_params=gs_all.best_params_,
                              final_model=final_model, feature_names=self.feature_names)

    def predict(self, model, X: pd.DataFrame) -> np.ndarray:
        """对外部队列预测应答概率；特征对齐由调用方保证。"""
        return model.predict_proba(X.values)[:, 1]
