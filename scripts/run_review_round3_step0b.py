# -*- coding: utf-8 -*-
"""第 0b 步：检查临床表列类型，重建与存档一致的 39 特征矩阵。"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "pipelines"))

import numpy as np, pandas as pd, joblib, logging
import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.pipeline import build_response_table

cfg = load_config(); log = logging.getLogger("b"); logging.basicConfig(level=logging.INFO)
train = load_cohort("IMvigor210", cfg, log)
t = build_response_table(cfg, train)

print("clinical dtypes:")
print(t.clinical.dtypes)
print("\nbiomarkers dtypes:")
print(t.biomarkers.dtypes)
print("\n样本值:")
for c in ["metastasis_sites", "immune_phenotype", "Sample collected pre-platinum"]:
    src = t.clinical if c in t.clinical.columns else t.biomarkers
    print(" ", c, src[c].unique()[:8])

feat_names = joblib.load(ROOT / "outputs" / "models" / "response_feature_names.joblib")
print("\nsaved names (%d):" % len(feat_names))
for f in feat_names: print("   ", f)
