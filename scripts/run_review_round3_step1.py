# -*- coding: utf-8 -*-
"""第 1 步：校验重建特征矩阵，并复现 full_model 的 OOF AUC。

判据：若重建口径正确，嵌套 5x5 CV 的 OOF AUC 应接近存档的 0.755。
"""
from __future__ import annotations
import sys, logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _r3_common as C

import numpy as np
import pandas as pd
from bladder_ici.config import load_config
from bladder_ici.models import ResponseExperiment
from bladder_ici.evaluation import binary_metrics

logging.basicConfig(level=logging.INFO)
cfg = load_config()
log = logging.getLogger("step1")

train = C.load_cohort_cached("IMvigor210", cfg, log)
X, y, ids, feats = C.build_features(train, cfg)
print("X", X.shape, "y mean", round(float(y.mean()), 4), "pos", int(y.sum()))
print("列顺序与存档一致:", feats == list(X.columns))

out = C.ROOT / "outputs" / "metrics"
X.to_csv(out / "r3_X39.csv", index=False)
pd.DataFrame({"patient_id": ids, "y": y}).to_csv(out / "r3_y.csv", index=False)
print("已保存 r3_X39.csv / r3_y.csv")

exp = ResponseExperiment(cfg, model_name="lightgbm")
res = exp.run(X, y, ids)
met = binary_metrics(res.oof["y"], res.oof["prob"])
print("重建口径 full_model OOF AUC = %.4f  AP = %.4f" % (met["auc"], met["auprc"]))
res.oof.to_csv(out / "r3_oof_full_repro.csv", index=False)
