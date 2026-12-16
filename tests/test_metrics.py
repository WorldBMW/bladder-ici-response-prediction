"""指标与多重检验测试。"""
import numpy as np

from bladder_ici.analysis import fdr_bh
from bladder_ici.evaluation import binary_auc, binary_auprc, c_index


def test_auc_perfect_and_random():
    y = np.array([0, 0, 1, 1])
    assert binary_auc(y, np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    rng = np.random.default_rng(0)
    yr = rng.integers(0, 2, 2000)
    pr = rng.random(2000)
    assert abs(binary_auc(yr, pr) - 0.5) < 0.05


def test_fdr_bh_monotonic():
    p = np.array([0.001, 0.01, 0.04, 0.5, 0.9])
    q = fdr_bh(p)
    assert np.all(q <= 1) and np.all(q >= 0)
    # 原始顺序 p 越小，校正后不应更大
    assert q[0] <= q[1] <= q[2]


def test_c_index_basic():
    time = np.array([1, 2, 3, 4, 5])
    event = np.array([1, 1, 1, 1, 1])
    risk = np.array([5, 4, 3, 2, 1])  # 风险与生存时间负相关 → 完美
    assert abs(c_index(time, event, risk) - 1.0) < 1e-9
