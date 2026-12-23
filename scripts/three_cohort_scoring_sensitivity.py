# -*- coding: utf-8 -*-
"""统一重算三队列的 ssGSEA 口径敏感性（基于修正后的 144/180 条件仿真）。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT / 'scripts'))
from run_factorial_composition_v2 import build_design, group_split, r2_of  # noqa: E402

M = ROOT / 'results/metrics'
rows = []
for f, coh in [('factorial_v2b_sims.csv', None), ('factorial_v3_gse222315_sims.csv', None)]:
    df = pd.read_csv(M / f)
    for name, g in df.groupby('cohort'):
        for col in ['resistance', 'resistance_ssgsea']:
            if col not in g.columns or g[col].isna().all():
                continue
            gg = g.dropna(subset=[col])
            X, blocks = build_design(gg, ['p', 'arch', 'state', 'ifng'])
            gs = group_split(X, blocks, gg[col].values)
            share = gs['shapley_comp'] / (gs['shapley_comp'] + gs['shapley_tumor'])
            rows.append(dict(cohort=name, scoring=col, n_sims=len(gg),
                             share_comp=round(share, 4),
                             ratio=round(gs['shapley_comp'] / gs['shapley_tumor'], 2),
                             R2=round(r2_of(X, gg[col].values), 4)))
out = pd.DataFrame(rows)
print(out.to_string(index=False))
out.to_csv(M / 'three_cohort_scoring_sensitivity.csv', index=False, encoding='utf-8-sig')
print(json.dumps(out.to_dict('records'), ensure_ascii=False))
