# -*- coding: utf-8 -*-
"""三队列合并图：两轴归因、四因素份额、实测上皮占比分布。"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
M = ROOT / 'results/metrics'
OUT = ROOT / 'outputs/figures/fig_three_cohort_factorial.png'

recs = []
for f, label in [('factorial_v2b_verdict.json', None), ('factorial_v3_gse222315_verdict.json', None)]:
    d = json.loads((M / f).read_text(encoding='utf-8'))
    items = d if isinstance(d, list) else [d['results']['resistance']]
    for s in items:
        if isinstance(s, dict) and s.get('scoring') in (None, 'resistance'):
            recs.append(s)
df = pd.DataFrame(recs).drop_duplicates(subset=['cohort'])
order = ['GSE169379', 'GSE135337', 'GSE222315']
df['cohort'] = pd.Categorical(df.cohort, order, ordered=True)
df = df.sort_values('cohort')
short = {'GSE169379': 'GSE169379\n(25 patients)', 'GSE135337': 'GSE135337\n(8 samples)',
         'GSE222315': 'GSE222315\n(13 samples)'}

comp = pd.read_csv(M / 'gse222315_sample_composition.csv')

fig, ax = plt.subplots(1, 3, figsize=(16.5, 4.9), gridspec_kw=dict(width_ratios=[1.15, 1.25, 1.1]))

a = ax[0]
x = np.arange(len(df))
c_share = df.group_share_comp.values
a.bar(x, c_share, 0.55, color='#DD8452', label='composition axis {p, arch}')
a.bar(x, 1 - c_share, 0.55, bottom=c_share, color='#4C72B0', label='tumour axis {state, IFN-$\\gamma$}')
for i, (v, r) in enumerate(zip(c_share, df.ratio_comp_over_tumor)):
    a.text(i, v / 2, f'{v * 100:.1f}%', ha='center', va='center', color='w', fontsize=11,
           fontweight='bold')
    a.text(i, 1.03, f'{r:.1f}×', ha='center', fontsize=10)
a.set_xticks(x)
a.set_xticklabels([short[c] for c in df.cohort], fontsize=9)
a.set_ylim(0, 1.1)
a.set_ylabel('two-axis Shapley share')
a.legend(fontsize=8, loc='lower right')
a.set_title('A  composition axis vs tumour axis (label = ratio)', fontsize=11)

a = ax[1]
facs = ['p', 'arch', 'state', 'ifng']
labs = ['epithelial\nfraction p', 'stromal–immune\narchitecture', 'tumour\nstate', 'IFN-$\\gamma$']
w = 0.26
for k, coh in enumerate(df.cohort):
    vals = [df.iloc[k].four_factor[f] for f in facs]
    a.bar(np.arange(4) + (k - 1) * w, vals, w, label=coh)
a.set_xticks(np.arange(4))
a.set_xticklabels(labs, fontsize=9)
a.set_ylabel('four-factor Shapley share')
a.legend(fontsize=8)
a.set_title('B  which factor carries the variance', fontsize=11)

a = ax[2]
v = np.sort(comp.epi_frac.values)
a.scatter(v, np.arange(len(v)), s=28, color='#55A868')
a.axvspan(0.05, 0.70, color='#4C72B0', alpha=0.12, label='design grid 0.05–0.70')
a.set_xscale('log')
a.set_xlabel('epithelial fraction per sample (log scale)')
a.set_ylabel('sample rank')
a.axvline(np.median(v), ls='--', c='k', lw=1)
a.text(np.median(v) * 1.15, 1, f'median {np.median(v):.3f}', fontsize=8)
a.legend(fontsize=8, loc='lower right')
a.set_title('C  GSE222315: 13 samples span 0.1%–97%', fontsize=11)

plt.tight_layout()
plt.savefig(OUT, dpi=200)
print('saved', OUT)
print(df[['cohort', 'n_sims', 'group_share_comp', 'ratio_comp_over_tumor', 'R2_full']].to_string(index=False))
print(comp.describe().to_string())

