"""亚组分析（计划书步骤 7：按 PD-L1 高低、既往铂类治疗、组织学类型分层）。"""
from __future__ import annotations

import pandas as pd

from ..evaluation.metrics import binary_auc, binary_auprc


def subgroup_performance(y, prob, subgroup: pd.Series) -> pd.DataFrame:
    """在各亚组内计算 AUC / AUPRC。"""
    y = pd.Series(y, index=subgroup.index)
    prob = pd.Series(prob, index=subgroup.index)
    rows = []
    for name, idx in subgroup.groupby(subgroup).groups.items():
        yy = y.loc[idx].values
        pp = prob.loc[idx].values
        rows.append({"subgroup": str(name), "n": int(len(yy)),
                     "n_positive": int(yy.sum()),
                     "auc": binary_auc(yy, pp), "auprc": binary_auprc(yy, pp)})
    return pd.DataFrame(rows)
