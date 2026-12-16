"""合成数据一致性测试：patient_id 对齐、应答率、表达矩阵维度。"""
import numpy as np

from bladder_ici.config import load_config
from bladder_ici.data.synthetic import generate_train_cohort, generate_external_cohort, generate_tcga_cohort


def test_train_cohort_alignment():
    cfg = load_config()
    c = generate_train_cohort(cfg)
    # 表达矩阵列名必须与 clinical patient_id 一致
    assert list(c.expr.columns) == list(c.clinical["patient_id"])
    # labels 与 clinical 同长
    assert len(c.labels) == len(c.clinical)
    # 应答率贴近配置
    rate = c.labels["response"].mean()
    assert 0.15 < rate < 0.35, rate


def test_external_alignment():
    cfg = load_config()
    c = generate_external_cohort(cfg)
    assert list(c.expr.columns) == list(c.clinical["patient_id"])
    assert "response" in c.labels.columns


def test_tcga_has_morphology_and_survival():
    cfg = load_config()
    c = generate_tcga_cohort(cfg)
    assert c.morphology is not None
    for col in ["tls_density", "tsr", "stroma_ratio"]:
        assert col in c.morphology.columns
    assert "os_months" in c.labels.columns
    # 表达列与 patient_id 对齐
    assert list(c.expr.columns) == list(c.morphology["patient_id"])
