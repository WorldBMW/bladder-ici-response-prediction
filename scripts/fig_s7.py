# -*- coding: utf-8 -*-
"""S7 外部验证图。"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
M = ROOT / 'results/metrics'
OUT = ROOT / 'outputs/figures/fig_s7_external_validation.png'
d = json.loads((M / 's7_external_validation.json').read_text(encoding='utf-8'))

order = ['IMvigor210', 'GSE176307', 'TCGA_BLCA']
label = {'IMvigor210': 'IMvigor210\n(ICI, n=348)', 'GSE176307': 'BACI/GSE176307\n(ICI, n=88)',
         'TCGA_BLCA': 'TCGA-BLCA\n(no ICI, n=408)'}
cols = ['#4C72B0', '#DD8452', '#55A868']

fig, ax = plt.subplots(2, 2, figsize=(12.8, 9.0))

a = ax[0, 0]
x = np.arange(3)
w = 0.36
a.bar(x - w / 2, [d[k]['rho_stromal'] for k in order], w, color=cols, label='full score')
a.bar(x + w / 2, [d[k]['rho_stromal_masked'] for k in order], w, color=cols, alpha=0.45,
      hatch='//', label='marker-masked score')
for i, k in enumerate(order):
    a.text(i - w / 2, d[k]['rho_stromal'] + 0.02, f"{d[k]['rho_stromal']:.3f}", ha='center', fontsize=9)
    a.text(i + w / 2, d[k]['rho_stromal_masked'] + 0.02, f"{d[k]['rho_stromal_masked']:.3f}", ha='center', fontsize=9)
a.set_xticks(x)
a.set_xticklabels([label[k] for k in order], fontsize=9)
a.set_ylim(0, 1)
a.set_ylabel("Spearman $\\rho$ (stromal share, resistance score)")
a.legend(fontsize=8, loc='lower right')
a.set_title('A  composition–score coupling replicates in 3 bulk cohorts', fontsize=11)

a = ax[0, 1]
keys = ['composition', 'tumour_state', 'ifng', 'clinical']
names = ['composition', 'tumour state', 'IFN-$\\gamma$', 'clinical']
bottom = np.zeros(3)
cmap = ['#C44E52', '#8172B2', '#4C72B0', '#55A868']
for j, k in enumerate(keys):
    vals = np.array([d[c]['decomposition']['shapley'].get(k, 0.0) for c in order])
    a.bar(x, vals, 0.55, bottom=bottom, label=names[j], color=cmap[j])
    for i, v in enumerate(vals):
        if v > 0.05:
            a.text(i, bottom[i] + v / 2, f'{v:.2f}', ha='center', va='center', color='w', fontsize=9)
    bottom += vals
a.set_xticks(x)
a.set_xticklabels([label[k] for k in order], fontsize=9)
a.set_ylabel('Shapley $R^2$ share (resistance score)')
a.legend(fontsize=8, ncol=2)
a.set_title('B  observed-layer attribution', fontsize=11)

a = ax[1, 0]
ici = ['IMvigor210', 'GSE176307']
x2 = np.arange(2)
w2 = 0.35
comp_r = [d[k]['response_decomposition']['shapley']['composition'] for k in ici]
clin_r = [d[k]['response_decomposition']['shapley'].get('clinical', 0.0) for k in ici]
a.bar(x2 - w2 / 2, comp_r, w2, color='#C44E52', label='composition')
a.bar(x2 + w2 / 2, clin_r, w2, color='#55A868', label='clinical (TMB / PD-L1)')
for i in range(2):
    a.text(i - w2 / 2, comp_r[i] + 0.004, f'{comp_r[i]:.3f}', ha='center', fontsize=9)
    a.text(i + w2 / 2, clin_r[i] + 0.004, f'{clin_r[i]:.3f}', ha='center', fontsize=9)
a.set_xticks(x2)
a.set_xticklabels(['IMvigor210\n(n=234)', 'BACI\n(n=86)'], fontsize=9)
a.set_ylabel('Shapley $R^2$ share (response)')
a.set_title('C  composition does NOT explain benefit (replicated)', fontsize=11)
a.legend(fontsize=8)

a = ax[1, 1]
strat = d['GSE176307']['stratification']
ks = ['low', 'mid', 'high']
vals = [strat[k]['resp'] for k in ks]
ns = [strat[k]['n'] for k in ks]


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (c - h, c + h)


err = np.array([[v - wilson(round(v * n), n)[0] for v, n in zip(vals, ns)],
                [wilson(round(v * n), n)[1] - v for v, n in zip(vals, ns)]])
a.bar(ks, vals, 0.5, color='#8172B2', yerr=err, capsize=5)
for i, (v, n) in enumerate(zip(vals, ns)):
    a.text(i, v + 0.045, f'{v:.2f}\nn={n}', ha='center', fontsize=9)
a.set_ylim(0, 0.42)
a.set_ylabel('response rate (95% CI)')
a.set_xlabel('epithelial-prominence tercile')
a.set_title("D  inverted-U rule NOT replicated in BACI ($\\chi^2$ p=%.2f)" % d['GSE176307']['strat_chi2']['p'],
            fontsize=11)

plt.tight_layout()
plt.savefig(OUT, dpi=200)
print('saved', OUT)
