"""ssGSEA 打分测试。"""
import numpy as np
import pandas as pd

from bladder_ici.config import load_config
from bladder_ici.data.synthetic import generate_train_cohort
from bladder_ici.features import pathway_scores
from bladder_ici.features.gene_sets import GENE_SETS


def test_ssgsea_shape_and_finite():
    cfg = load_config()
    c = generate_train_cohort(cfg)
    scores = pathway_scores(c.expr)  # samples x gene_sets
    assert scores.shape[0] == c.expr.shape[1]
    assert scores.shape[1] >= 5
    assert np.isfinite(scores.values).all()


def test_resistance_signal_direction():
    """应答者的免疫效应程序分应高于非应答者（合成数据注入了信号）。"""
    cfg = load_config()
    c = generate_train_cohort(cfg)
    scores = pathway_scores(c.expr)
    y = c.labels.set_index("patient_id")["response"].reindex(scores.index).values
    r = y == 1
    assert scores.loc[r, "immune_effector"].mean() > scores.loc[~r, "immune_effector"].mean()
    assert scores.loc[r, "apm"].mean() > scores.loc[~r, "apm"].mean()
