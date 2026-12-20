# -*- coding: utf-8 -*-
"""审稿第三轮补充分析 - 第 0 步：环境与特征块体检。

只读：确认 IMvigor210 建模表可重建、39 特征与存档一致、各特征块归属。
"""
from __future__ import annotations
import sys, json
from pathlib import Path

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "pipelines"))

import numpy as np
import pandas as pd

import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.pipeline import build_response_table

cfg = load_config()
import logging
log = logging.getLogger("smoke")
logging.basicConfig(level=logging.INFO)

train = load_cohort("IMvigor210", cfg, log)
t = build_response_table(cfg, train)
print("X shape", t.X.shape, "y", t.y.shape, "pos", int(t.y.sum()))

import joblib
feat_names = joblib.load(ROOT / "outputs" / "models" / "response_feature_names.joblib")
print("saved feature names", len(feat_names))
print("identical order:", list(t.X.columns) == list(feat_names))

# 块归属：用 clinical / biomarkers 编码表的列反查
clin_cols = [c for c in t.X.columns if c in t.clinical.columns or any(c.startswith(x) for x in t.clinical.columns)]
print("\nclinical raw cols:", list(t.clinical.columns))
print("biomarker raw cols:", list(t.biomarkers.columns))
print("pathway cols:", [c for c in t.X.columns if c in ["immune_effector","apm","checkpoint","myeloid",
      "fibroblast_caf","endothelial","immune_exclusion","tcell_inflamed","proliferation",
      "resistance_score","response_score"]])
print("\nALL 39:")
for c in t.X.columns:
    print("  ", c)
