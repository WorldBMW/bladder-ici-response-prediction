"""跨模态关联分析（计划书步骤 4）。

在 TCGA-BLCA 影像—转录组配对样本内：
- 按转录组程序评分中位数划分高/低组；
- 检验形态学特征在组间的差异（Mann-Whitney U）；
- 计算形态学特征与程序分的 Spearman 相关；
- 不做跨队列连续变量直接相关（IMvigor210 与 TCGA 批次不同）。
"""
from __future__ import annotations

from typing import List

import numpy as np
import pandas as pd
from scipy import stats

from .multiple_testing import fdr_bh


def group_difference(score: pd.Series, high_low: pd.Series,
                     features: pd.DataFrame) -> pd.DataFrame:
    """按 high_low 分组比较各形态学特征（Mann-Whitney U）。"""
    df = features.copy()
    df["_group"] = high_low.reindex(df.index).values
    rows = []
    for col in features.columns:
        if not pd.api.types.is_numeric_dtype(df[col]):
            continue
        x_high = df.loc[df["_group"] == 1, col].dropna()
        x_low = df.loc[df["_group"] == 0, col].dropna()
        if len(x_high) < 3 or len(x_low) < 3:
            continue
        try:
            u, p = stats.mannwhitneyu(x_high, x_low, alternative="two-sided")
        except Exception:
            p = np.nan
        rows.append({"feature": col, "n_high": len(x_high), "n_low": len(x_low),
                     "median_high": float(x_high.median()),
                     "median_low": float(x_low.median()),
                     "p_value": float(p)})
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["fdr"] = fdr_bh(out["p_value"])
    return out.sort_values("p_value")


def correlate_with_score(score: pd.Series, features: pd.DataFrame,
                         method: str = "spearman") -> pd.DataFrame:
    """形态学特征与程序分的相关（默认 Spearman，对批次更稳健）。"""
    rows = []
    s = score.reindex(features.index)
    for col in features.columns:
        if not pd.api.types.is_numeric_dtype(features[col]):
            continue
        mask = s.notna() & features[col].notna()
        if mask.sum() < 5:
            continue
        if method == "spearman":
            rho, p = stats.spearmanr(s[mask], features.loc[mask, col])
        else:
            rho, p = stats.pearsonr(s[mask], features.loc[mask, col])
        rows.append({"feature": col, "rho": float(rho), "p_value": float(p),
                     "n": int(mask.sum())})
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["fdr"] = fdr_bh(out["p_value"])
    return out.sort_values("p_value")
