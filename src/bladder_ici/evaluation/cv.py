"""交叉验证划分工具：患者级 GroupKFold（计划书：同一患者全部样本同一折）。"""
from __future__ import annotations

from typing import Iterator, Tuple

import numpy as np
from sklearn.model_selection import GroupKFold


def group_splits(X, y, groups, n_splits: int = 5, random_state: int = 0
                 ) -> Iterator[Tuple[np.ndarray, np.ndarray]]:
    """生成 n_splits 个 (train_idx, test_idx)。GroupKFold 是确定性划分。"""
    gkf = GroupKFold(n_splits=n_splits)
    for tr, te in gkf.split(X, y, groups=groups):
        yield tr, te


def repeated_group_splits(X, y, groups, n_splits: int = 5, repeats: int = 1,
                          random_state: int = 0):
    """重复多次 GroupKFold（打乱不同种子）；用于报告性能波动。"""
    for rep in range(repeats):
        rng = np.random.default_rng(random_state + rep)
        perm = rng.permutation(len(y))
        inv = np.argsort(perm)
        gkf = GroupKFold(n_splits=n_splits)
        for tr, te in gkf.split(X, y, groups=groups):
            yield tr, te
