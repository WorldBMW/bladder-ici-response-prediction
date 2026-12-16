"""概率校准：Platt scaling / Isotonic regression（计划书步骤 2）。

类别不平衡下模型概率常偏向多数类，需校准后才能用于阈值决策与 DCA。
不使用 SMOTE；仅 class_weight + 校准。
"""
from __future__ import annotations

from sklearn.calibration import CalibratedClassifierCV


def wrap_calibrated(base_estimator, method: str = "isotonic", cv: int = 3, random_state: int = 0):
    """用内部 CV 拟合校准器包装基模型；method=none 时直接返回原模型。"""
    method = (method or "none").lower()
    if method in ("none", "", None):
        return base_estimator
    if method == "platt":
        return CalibratedClassifierCV(estimator=base_estimator, method="sigmoid", cv=cv)
    if method == "isotonic":
        return CalibratedClassifierCV(estimator=base_estimator, method="isotonic", cv=cv)
    raise ValueError(f"未知校准方法: {method}")
