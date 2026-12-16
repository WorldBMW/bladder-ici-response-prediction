"""单样本 ssGSEA 打分（计划书步骤 2：知识引导通路/程序特征）。

实现参考 Barbie et al. (2009) 的排序加权积分法，纯 numpy/pandas，无外部依赖。
输入约定：表达矩阵行=基因（symbol），列=样本；值建议为 log2(TPM+1)。
输出：基因集 x 样本 的打分矩阵，已在样本内归一化到可比尺度。
"""
from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from .gene_sets import GENE_SETS


def ssgsea(
    expr: pd.DataFrame,
    gene_sets: Optional[Dict[str, List[str]]] = None,
    alpha: float = 0.25,
    min_size: int = 5,
    normalize: bool = True,
) -> pd.DataFrame:
    """单样本 ssGSEA。

    Parameters
    ----------
    expr : DataFrame, shape (n_genes, n_samples)
        表达矩阵，行索引为基因 symbol。
    gene_sets : dict {name: [genes]} ，默认使用 features.gene_sets.GENE_SETS
    alpha : 排序权重指数（Barbie 2009 取 0.25）
    min_size : 基因集最少命中基因数，低于则跳过
    normalize : 是否在样本内按最大 ES 归一化（使不同基因集可比）

    Returns
    -------
    DataFrame, shape (n_gene_sets, n_samples)
    """
    if gene_sets is None:
        gene_sets = GENE_SETS

    expr = expr.astype(float)
    # 清理行索引：丢弃 NaN symbol；重复 symbol 取均值，保证 index 唯一（否则
    # _enrichment_per_sample 里 loc[order] 会因重复标签返回更多行导致形状不匹配）
    expr = expr.loc[~pd.isna(expr.index)]
    if expr.index.duplicated().any():
        expr = expr.groupby(level=0, sort=False).mean()
    # 每列按表达升序排序得到排名（1..G）
    ranks = expr.rank(axis=0, method="average")
    n_genes = ranks.shape[0]

    results: Dict[str, pd.Series] = {}
    for name, gs in gene_sets.items():
        members = [g for g in gs if g in ranks.index]
        if len(members) < min_size:
            continue
        es_per_sample = _enrichment_per_sample(ranks, members, n_genes, alpha)
        results[name] = es_per_sample

    if not results:
        raise ValueError("没有任何基因集命中足够基因，请检查表达矩阵的基因 symbol 是否匹配。")

    score_df = pd.DataFrame(results).T  # gene_sets x samples
    score_df.columns = expr.columns

    if normalize:
        # 样本内按最大 ES 归一化 → (0, 1]，不同基因集可比
        max_abs = score_df.abs().max(axis=0).replace(0, np.nan)
        score_df = score_df.divide(max_abs, axis=1).fillna(0.0)

    return score_df


def _enrichment_per_sample(
    ranks: pd.DataFrame, members: List[str], n_genes: int, alpha: float
) -> pd.Series:
    """对每个样本计算 ssGSEA 富集得分（取 running-sum 的极差）。
    每个样本独立丢弃表达缺失（rank 为 NaN）的基因，否则 numpy 的 power/sum 会
    把 NaN 传播到 ES，最终归一化后变成全 0（如 Z-score 数据含大量缺失时）。"""
    member_set = set(members)
    es_values = {}
    for col in ranks.columns:
        col_ranks = ranks[col].dropna()  # 排除该样本无表达的基因
        n_g = len(col_ranks)
        order = col_ranks.sort_values().index
        in_set = order.isin(member_set)
        n_hits = int(in_set.sum())
        n_miss = n_g - n_hits
        if n_g == 0 or n_hits == 0 or n_miss <= 0:
            es_values[col] = 0.0
            continue
        r = col_ranks.loc[order].values  # 升序排名（已无 NaN）
        weights = np.power(r, alpha) * in_set  # 仅 hits 有权重
        total_hit_weight = float(weights.sum())
        if total_hit_weight == 0:
            es_values[col] = 0.0
            continue
        p_hit = np.cumsum(weights) / total_hit_weight
        p_miss = np.cumsum(~in_set) / n_miss
        running = p_hit - p_miss
        # Barbie 09: ES = max - min（极差），捕获上/下方向富集
        es = running.max() - running.min()
        es_values[col] = float(es)
    return pd.Series(es_values)


def pathway_scores(
    expr: pd.DataFrame,
    gene_set_names: Optional[List[str]] = None,
    **kwargs,
) -> pd.DataFrame:
    """便捷函数：仅对指定基因集子集打分，返回 samples x gene_sets。"""
    if gene_set_names is not None:
        sub = {n: GENE_SETS[n] for n in gene_set_names if n in GENE_SETS}
    else:
        sub = GENE_SETS
    df = ssgsea(expr, gene_sets=sub, **kwargs)
    out = df.T  # samples x gene_sets
    out.index.name = "patient_id"
    return out
