"""多重检验校正：BH / FDR（计划书：多重比较采用 BH/FDR 校正）。"""
from __future__ import annotations

import numpy as np


def fdr_bh(p_values) -> np.ndarray:
    """Benjamini–Hochberg 校正。"""
    p = np.asarray(p_values, dtype=float)
    n = len(p)
    if n == 0:
        return np.array([])
    order = np.argsort(p)
    ranked = p[order] * n / (np.arange(n) + 1)
    # 保证单调性
    adjusted = np.minimum.accumulate(ranked[::-1])[::-1]
    adjusted = np.clip(adjusted, 0, 1)
    out = np.empty(n)
    out[order] = adjusted
    return out
