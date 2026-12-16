"""模型工厂：构建应答分类的基学习器（计划书：LR/RF/SVM/LightGBM 等基线）。

lightgbm 为可选依赖；缺失时自动回退到 sklearn 的 HistGradientBoostingClassifier，
保证管线在最小依赖下仍可运行。
"""
from __future__ import annotations

import logging
from typing import Any, Dict

from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC


def build_base_model(name: str, class_weight: str = "balanced", random_state: int = 0):
    name = name.lower()
    if name in ("logistic", "lr"):
        return LogisticRegression(max_iter=2000, class_weight=class_weight, random_state=random_state)
    if name in ("random_forest", "rf"):
        return RandomForestClassifier(n_estimators=300, class_weight=class_weight,
                                      random_state=random_state, n_jobs=-1)
    if name in ("svm", "svc"):
        return SVC(probability=True, class_weight=class_weight, random_state=random_state)
    if name == "lightgbm":
        try:
            from lightgbm import LGBMClassifier
            return LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=31,
                                  class_weight=class_weight, random_state=random_state,
                                  verbose=-1, n_jobs=-1)
        except ImportError:
            logging.getLogger("bladder_ici").warning(
                "lightgbm 未安装，回退为 sklearn HistGradientBoostingClassifier。")
            return HistGradientBoostingClassifier(max_iter=400, learning_rate=0.05,
                                                  l2_regularization=1.0, random_state=random_state)
    if name in ("hist_gbm", "gbm"):
        return HistGradientBoostingClassifier(max_iter=400, learning_rate=0.05,
                                              l2_regularization=1.0, random_state=random_state)
    raise ValueError(f"未知模型名: {name}")


def param_grid(name: str) -> Dict[str, Any]:
    """内层调参网格（与 build_base_model 对应）。键为 pipeline 中估计器的参数。"""
    name = name.lower()
    if name in ("logistic", "lr"):
        return {"clf__C": [0.01, 0.1, 1.0, 10.0]}
    if name in ("random_forest", "rf"):
        return {"clf__max_depth": [None, 4, 8]}
    if name in ("svm", "svc"):
        return {"clf__C": [0.1, 1.0, 10.0], "clf__gamma": ["scale", 0.1]}
    if name in ("lightgbm", "hist_gbm", "gbm"):
        # 注意：sklearn HistGradientBoostingClassifier 的 max_depth 不接受 -1（用 None 表示不限），
        # 这里只用有限深度以兼容 lightgbm 与 sklearn 回退。
        return {"clf__learning_rate": [0.03, 0.05], "clf__max_depth": [3, 5]}
    return {}


def feature_selection_grid() -> Dict[str, Any]:
    """SelectKBest 的 k 网格（嵌在折内，避免信息泄漏）。"""
    return {"feat__k": [10, 20, 40, "all"]}
