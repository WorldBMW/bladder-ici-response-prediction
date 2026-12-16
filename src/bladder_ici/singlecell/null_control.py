"""随机基因集阴性对照（计划书步骤 5）。

目的：将应答 signature 映射到细胞亚群时，避免高表达基因在任意细胞群中都显示富集。
做法：按 signature 基因在全体样本中的表达均值十分位分层，从每个分位层随机抽取
同等数量基因构建对照基因集；重复 N 次形成零分布，以观测富集分数的经验 p 值
判定富集是否特异。

该模块不依赖单细胞数据，可直接在 bulk 表达矩阵上运行（将"细胞群"替换为样本分组，
如应答者/非应答者），用于验证分析流程的正确性。
"""
from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import pandas as pd


def _gene_means(expr: pd.DataFrame) -> pd.Series:
    return expr.mean(axis=1)


def _decile_labels(means: pd.Series) -> pd.Series:
    deciles = means.rank(pct=True).apply(lambda x: min(int(x * 10), 9))
    return deciles


def _sample_matched(signature: List[str], all_genes: List[str],
                    deciles: pd.Series, rng: np.random.Generator) -> List[str]:
    """抽取与 signature 同规模、按表达十分位匹配的随机基因集。"""
    sig_set = set(signature)
    sig_deciles = deciles.loc[signature]
    pool = [g for g in all_genes if g not in sig_set]
    pool_deciles = deciles.loc[pool]
    chosen = []
    for d in sorted(sig_deciles.unique()):
        candidates = [g for g in pool if pool_deciles[g] == d]
        n_need = int((sig_deciles == d).sum())
        if len(candidates) == 0:
            continue
        replace = n_need > len(candidates)
        chosen.extend(rng.choice(candidates, size=min(n_need, len(candidates)) if not replace else n_need,
                                 replace=replace).tolist())
    # 若不足（分位层无候选），从全体池子补齐到 signature 规模
    if len(chosen) < len(signature):
        remain = [g for g in pool if g not in chosen]
        need = len(signature) - len(chosen)
        if remain:
            chosen.extend(rng.choice(remain, size=min(need, len(remain)), replace=need > len(remain)).tolist())
    return chosen[: len(signature)]


def enrichment_score(expr: pd.DataFrame, genes: List[str], group_mask: np.ndarray) -> float:
    """基因集在某样本群中的标准化富集得分（均值 z-score）。"""
    present = [g for g in genes if g in expr.index]
    if len(present) < 3:
        return float("nan")
    sub = expr.loc[present]
    mu = sub.mean(axis=1)
    sd = sub.std(axis=1).replace(0, np.nan)
    z = sub.sub(mu, axis=0).div(sd, axis=0)
    return float(z.loc[:, group_mask].mean().mean())  # 平均 z


def random_gene_set_enrichment(
    expr: pd.DataFrame,
    signature: List[str],
    group_masks: Dict[str, np.ndarray],
    n_permutations: int = 1000,
    random_state: int = 0,
) -> pd.DataFrame:
    """对每个分组计算观测富集分数与经验 p 值（双侧）。"""
    rng = np.random.default_rng(random_state)
    means = _gene_means(expr)
    deciles = _decile_labels(means)
    all_genes = list(expr.index)
    present_sig = [g for g in signature if g in expr.index]

    rows = []
    for name, mask in group_masks.items():
        observed = enrichment_score(expr, present_sig, mask)
        null_scores = []
        for _ in range(n_permutations):
            rset = _sample_matched(present_sig, all_genes, deciles, rng)
            null_scores.append(enrichment_score(expr, rset, mask))
        null_scores = np.array([x for x in null_scores if not np.isnan(x)])
        if len(null_scores) and not np.isnan(observed):
            # 双侧经验 p
            p = float(np.mean(np.abs(null_scores) >= abs(observed)))
        else:
            p = float("nan")
        rows.append({
            "group": name, "observed": observed,
            "null_mean": float(null_scores.mean()) if len(null_scores) else float("nan"),
            "null_std": float(null_scores.std()) if len(null_scores) else float("nan"),
            "p_value": p, "n_perm": int(len(null_scores)),
        })
    return pd.DataFrame(rows)
