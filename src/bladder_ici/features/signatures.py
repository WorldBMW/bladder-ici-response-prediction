"""从通路打分合成高层程序分（耐药程序分、应答程序分），并组装特征块。

计划书步骤 2：以知识引导的通路/程序打分为主特征块；
步骤 4/6：以转录组程序评分中位数划分高/低组，检验形态学/空间关联。
"""
from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd


def resistance_program_score(
    pathway_df: pd.DataFrame,
    include: List[str],
    exclude: List[str],
    combine: str = "mean",
) -> pd.Series:
    """合成耐药程序分 = included 程序的均值 - excluded 程序的均值。

    Parameters
    ----------
    pathway_df : DataFrame, shape (n_samples, n_gene_sets)，列名为基因集名
    include/exclude : 基因集名列表
    combine : 'mean' 当前仅支持均值合成

    Returns
    -------
    Series, index=样本
    """
    cols = set(pathway_df.columns)
    inc = [c for c in include if c in cols]
    exc = [c for c in exclude if c in cols]
    if not inc:
        raise ValueError(f"include 基因集均不在通路矩阵中: {include}")
    score = pathway_df[inc].mean(axis=1)
    if exc:
        score = score - pathway_df[exc].mean(axis=1)
    score.name = "resistance_score"
    return score


def response_program_score(pathway_df: pd.DataFrame) -> pd.Series:
    """合成应答程序分 = immune_effector + apm + tcell_inflamed 的均值。"""
    cols = {"immune_effector", "apm", "tcell_inflamed"}
    avail = [c for c in cols if c in pathway_df.columns]
    s = pathway_df[avail].mean(axis=1) if avail else pd.Series(0.0, index=pathway_df.index)
    s.name = "response_score"
    return s


def high_low_split(score: pd.Series, method: str = "median") -> pd.Series:
    """按中位数（或分位数）划分高/低组，返回 1=高 / 0=低。"""
    if method == "median":
        thr = score.median()
    else:
        thr = score.quantile(float(method))
    return (score > thr).astype(int).rename("high_group")


def assemble_feature_blocks(
    clinical: pd.DataFrame,
    biomarkers: pd.DataFrame,
    pathway_df: pd.DataFrame,
    blocks: List[str],
) -> pd.DataFrame:
    """按配置的 feature_blocks 组装建模特征矩阵（按 patient_id 对齐）。"""
    pieces: Dict[str, pd.DataFrame] = {
        "clinical": clinical,
        "biomarkers": biomarkers,
        "pathway_scores": pathway_df,
    }
    dfs = []
    for b in blocks:
        if b in pieces:
            dfs.append(pieces[b])
        else:
            raise KeyError(f"未知特征块: {b}；可选: {list(pieces)}")
    if not dfs:
        raise ValueError("未选择任何特征块")
    # 以 patient_id 为键对齐
    merged = dfs[0]
    for d in dfs[1:]:
        merged = merged.merge(d, on="patient_id", how="inner", suffixes=("", "_dup"))
    # 去除重复列
    merged = merged.loc[:, ~merged.columns.duplicated()]
    return merged
