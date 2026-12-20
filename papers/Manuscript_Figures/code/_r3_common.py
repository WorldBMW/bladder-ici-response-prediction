# -*- coding: utf-8 -*-
"""审稿第三轮补充分析 - 公共构件。

目标：在与存档模型完全一致的特征口径（39 特征）下重建 IMvigor210 建模表，
并提供谱系评分等复用函数，供 step1–step5 共用。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
for p in (str(ROOT), str(ROOT / "src"), str(ROOT / "pipelines")):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np
import pandas as pd

from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.data import preprocess
from bladder_ici.features import pathway_scores

CAT_COLS = ["sex", "Race", "smoking", "metastasis_sites", "prior_platinum",
            "Sample collected pre-platinum", "prior_bcg", "immune_phenotype"]

LINEAGE_SETS = {
    "Epithelial": ["EPCAM", "KRT8", "KRT18", "KRT19", "CDH1", "KRT5", "KRT14", "KRT6A"],
    "Fibroblast_CAF": ["COL1A1", "COL1A2", "COL3A1", "DCN", "LUM", "FAP", "PDGFRB", "POSTN", "FN1"],
    "Endothelial": ["PECAM1", "VWF", "CDH5", "ENG", "CLDN5", "ESAM"],
    "Myeloid": ["CD68", "CSF1R", "AIF1", "LYZ", "ITGAM", "CD14", "C1QA", "C1QB", "FCGR2A"],
    "SPP1_macrophage": ["SPP1", "MMP9", "TREM2", "CD9", "GPNMB", "VEGFA"],
    "T_cell": ["CD3D", "CD3E", "CD2", "CD8A", "CD4", "GZMB", "PRF1", "GZMK"],
    "B_plasma": ["MS4A1", "CD79A", "CD19", "MZB1", "IGHG1", "IGKC"],
    "Neutrophil": ["FCGR3B", "CXCR2", "S100A8", "S100A9", "CSF3R"],
}

PROGRAMS = ["immune_effector", "apm", "checkpoint", "myeloid", "fibroblast_caf",
            "endothelial", "immune_exclusion", "tcell_inflamed", "proliferation",
            "resistance_score", "response_score"]

BLOCK3 = ["clinical", "biomarkers", "pathway_scores"]


def load_cohort_cached(cid: str, cfg=None, log=None):
    import logging
    cfg = cfg or load_config()
    log = log or logging.getLogger("r3")
    return load_cohort(cid, cfg, log)


def lineage_scores(expr: pd.DataFrame) -> pd.DataFrame:
    expr = expr.loc[~expr.index.duplicated()].groupby(level=0).mean()
    expr = expr.loc[:, ~expr.columns.duplicated()]
    out = {}
    for k, gl in LINEAGE_SETS.items():
        gl2 = [g for g in gl if g in expr.index]
        if len(gl2) >= 3:
            out[k] = expr.loc[gl2].mean(axis=0)
    return pd.DataFrame(out)


def build_features(cohort, cfg=None):
    """返回 (X39, y, ids, blocks)：
    X39 列顺序与 outputs/models/response_feature_names.joblib 完全一致。
    """
    import joblib
    cfg = cfg or load_config()
    feat_names = joblib.load(ROOT / "outputs" / "models" / "response_feature_names.joblib")

    clin = cohort.clinical.copy()
    bio = cohort.biomarkers.copy()
    for df in (clin, bio):
        cols = [c for c in df.columns if c in CAT_COLS]
        if cols:
            df2 = pd.get_dummies(df, columns=cols, drop_first=False)
            df.drop(columns=cols, inplace=True)
            for c in df2.columns:
                df[c] = df2[c].values
    clin = preprocess.drop_garbage_features(clin)

    pw = pathway_scores(cohort.expr).reset_index().rename(columns={"index": "patient_id"})
    pw["resistance_score"] = pw[["myeloid", "fibroblast_caf", "endothelial", "immune_exclusion"]].mean(axis=1) \
        - pw[["immune_effector", "apm"]].mean(axis=1)
    pw["response_score"] = pw[["immune_effector", "apm", "tcell_inflamed"]].mean(axis=1)
    pw = pw[["patient_id"] + PROGRAMS]

    merged = clin.merge(bio, on="patient_id", how="inner").merge(pw, on="patient_id", how="inner")
    merged = merged.merge(cohort.labels[["patient_id", "response"]], on="patient_id", how="inner")
    merged = merged.dropna(subset=["response"])

    missing = [c for c in feat_names if c not in merged.columns]
    if missing:
        raise KeyError(f"缺失特征列: {missing}")
    X = merged[feat_names].astype(float)
    X = preprocess.impute_missing(X)
    y = merged["response"].astype(int).values
    ids = merged["patient_id"].values
    return X, y, ids, list(feat_names)


def block_masks(feat_names, phenotype_in="biomarkers"):
    """返回 {block: [col,...]}。phenotype_in 控制免疫表型归属：
    'biomarkers'（现状）| 'pathway'（并入转录组块）| 'drop'。
    """
    pathway = [c for c in PROGRAMS if c in feat_names]
    pheno = [c for c in feat_names if c.startswith("immune_phenotype_")]
    bio_assay = [c for c in ("tmb", "neoantigen", "pdl1_ic", "pdl1_tc") if c in feat_names]
    clinical = [c for c in feat_names
                if c not in pathway and c not in pheno and c not in bio_assay]

    if phenotype_in == "biomarkers":
        biomarkers, pathway_block = bio_assay + pheno, list(pathway)
    elif phenotype_in == "pathway":
        biomarkers, pathway_block = list(bio_assay), pathway + pheno
    elif phenotype_in == "drop":
        biomarkers, pathway_block = list(bio_assay), list(pathway)
    else:
        raise ValueError(phenotype_in)
    return {"clinical": clinical, "biomarkers": biomarkers,
            "phenotype": pheno, "pathway_scores": pathway_block}
