# -*- coding: utf-8 -*-
"""敏感性：改用 ssGSEA 口径打分后，v2 的两轴归因是否稳定。"""
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT / 'scripts'))
from run_factorial_composition_v2 import build_design, group_split, r2_of  # noqa: E402

sims = pd.read_csv(ROOT / 'results/metrics/factorial_v2_sims.csv')
rows = []
for coh, g in sims.groupby('cohort'):
    for col, label in (('resistance', 'mean_log2CPM'), ('resistance_ssgsea', 'ssGSEA')):
        if col not in g or g[col].isna().all():
            continue
        X, blocks = build_design(g, ['p', 'arch', 'state', 'ifng'])
        y = g[col].values
        gs = group_split(X, blocks, y)
        rows.append(dict(cohort=coh, scoring=label, R2_full=round(r2_of(X, y), 4),
                         comp_share=round(gs['shapley_comp'] / (gs['shapley_comp'] + gs['shapley_tumor']), 4),
                         ratio=round(gs['shapley_comp'] / gs['shapley_tumor'], 2)))
out = pd.DataFrame(rows)
out.to_csv(ROOT / 'results/metrics/factorial_v2_scoring_sensitivity.csv', index=False,
           encoding='utf-8-sig')
print(out.to_string(index=False))
