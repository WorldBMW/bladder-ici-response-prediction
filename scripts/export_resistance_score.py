# -*- coding: utf-8 -*-
"""导出 IMvigor210 每样本耐药程序分（供图 6 散点重绘使用）。"""
from __future__ import annotations
import logging
import sys
from pathlib import Path

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'pipelines'))

import pandas as pd

import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.features.pathways import pathway_scores
from bladder_ici.features.signatures import resistance_program_score

log = logging.getLogger('export')
logging.basicConfig(level=logging.INFO)
cfg = load_config()

train = load_cohort('IMvigor210', cfg, log)
expr = train.expr
expr = expr.loc[~expr.index.duplicated()].groupby(level=0).mean()
expr = expr.loc[:, ~expr.columns.duplicated()]
print('expr', expr.shape)

pw = pathway_scores(expr)
res = resistance_program_score(
    pw, include=['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion'],
    exclude=['immune_effector', 'apm'])

out = pd.DataFrame({'patient_id': res.index.astype(str), 'resistance_score': res.values})
out.to_csv(ROOT / 'results' / 'metrics' / 'resistance_score_imvigor210.csv', index=False)
print(out.head().to_string())
print('n =', len(out), 'missing =', out['resistance_score'].isna().sum())
