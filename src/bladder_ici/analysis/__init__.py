"""分析层：跨模态关联、亚组分析、多重检验校正。"""
from . import association, subgroup, multiple_testing
from .association import group_difference, correlate_with_score
from .subgroup import subgroup_performance
from .multiple_testing import fdr_bh

__all__ = [
    "association", "subgroup", "multiple_testing",
    "group_difference", "correlate_with_score",
    "subgroup_performance", "fdr_bh",
]
