"""阴性对照（随机基因集 + 空间置换）测试。"""
import numpy as np

from bladder_ici.config import load_config
from bladder_ici.data.synthetic import generate_train_cohort
from bladder_ici.features.gene_sets import GENE_SETS
from bladder_ici.singlecell import random_gene_set_enrichment
from bladder_ici.spatial import colocalization_test, generate_demo_spots


def test_random_gene_set_enrichment_specific():
    cfg = load_config()
    c = generate_train_cohort(cfg)
    y = c.labels.set_index("patient_id")["response"].reindex(c.expr.columns).astype(int).values
    masks = {"responder": y == 1, "non_responder": y == 0}
    res = random_gene_set_enrichment(
        c.expr, signature=GENE_SETS["immune_effector"],
        group_masks=masks, n_permutations=100, random_state=0)
    # 应答者观测富集应高于零分布均值
    row_r = res.set_index("group").loc["responder"]
    assert row_r["observed"] > row_r["null_mean"]
    assert row_r["p_value"] < 0.1  # 合成信号下应显著


def test_spatial_colocalization_detects_signal():
    spots = generate_demo_spots(random_state=0)
    res = colocalization_test(spots, target_cols=["caf_score", "spp1_score"],
                              n_permutations=100, random_state=0)
    # 注入正相关 → 高危组 target 均值应高于低危组，且经验 p 较小
    for _, r in res.iterrows():
        assert r["observed_high_minus_low"] > 0
        assert r["p_value"] < 0.1
