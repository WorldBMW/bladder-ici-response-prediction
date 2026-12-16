"""端到端特征构建：从队列到建模表（供各 pipeline 脚本复用）。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from .config import Config
from .data import Cohort, preprocess
from .features import (assemble_feature_blocks, pathway_scores,
                       resistance_program_score, response_program_score)


@dataclass
class BuiltTable:
    X: pd.DataFrame           # 数值特征（不含 patient_id / response）
    y: np.ndarray             # 应答标签 1/0
    patient_ids: np.ndarray
    feature_names: List[str]
    pathway_df: pd.DataFrame  # samples x gene_sets + 程序分（含 patient_id）
    resistance_score: pd.Series
    clinical: pd.DataFrame
    biomarkers: pd.DataFrame
    labels: pd.DataFrame
    is_demo: bool


def build_response_table(cfg: Config, cohort: Cohort) -> BuiltTable:
    """把一个队列组装为应答建模特征表。"""
    # 1) 通路打分（samples x gene_sets）
    pathway_df = pathway_scores(cohort.expr).reset_index().rename(columns={"index": "patient_id"})
    pw = pathway_df.set_index("patient_id")
    rp = cfg.features.resistance_program
    resistance = resistance_program_score(pw, include=list(rp.include), exclude=list(rp.exclude),
                                          combine=rp.combine).reset_index()
    resistance.columns = ["patient_id", "resistance_score"]
    resp = response_program_score(pw).reset_index()
    resp.columns = ["patient_id", "response_score"]
    pathway_full = pathway_df.merge(resistance, on="patient_id").merge(resp, on="patient_id")

    # 2) 临床/标志物编码（保留 patient_id）；丢弃清洗伪影列（如错误分箱的 age one-hot）
    clinical_enc = preprocess.drop_garbage_features(preprocess.encode_categorical(cohort.clinical))
    biomarkers_enc = preprocess.encode_categorical(cohort.biomarkers)

    # 3) 按配置组装特征块
    blocks = list(cfg.response_model.feature_blocks)
    feat = assemble_feature_blocks(clinical_enc, biomarkers_enc, pathway_full, blocks)

    # 4) 对齐标签：应答建模只 merge response，避免生存终点（OS/PFS）泄漏进特征
    if "response" not in cohort.labels.columns:
        raise ValueError(f"队列 {cohort.id} 缺少 response 标签，无法用于应答建模")
    lab = cohort.labels[["patient_id", "response"]].copy()
    merged = feat.merge(lab, on="patient_id", how="inner")
    # 排除应答标签缺失的样本（如 IMvigor210 中疗效不可评估 NE 的病例）
    merged = merged.dropna(subset=["response"])
    y = merged["response"].astype(int).values
    patient_ids = merged["patient_id"].values
    X = merged.drop(columns=["patient_id", "response"])
    X = preprocess.impute_missing(X)
    return BuiltTable(
        X=X, y=y, patient_ids=patient_ids, feature_names=list(X.columns),
        pathway_df=pathway_full, resistance_score=resistance.set_index("patient_id")["resistance_score"],
        clinical=cohort.clinical, biomarkers=cohort.biomarkers, labels=cohort.labels,
        is_demo=cohort.is_demo,
    )


def align_to_reference(X_reference: pd.DataFrame, X_target: pd.DataFrame) -> pd.DataFrame:
    """把外部队列特征列对齐到训练队列（缺失补 0）。"""
    return preprocess.align_features(X_reference, X_target)
