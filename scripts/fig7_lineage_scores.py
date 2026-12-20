# -*- coding: utf-8 -*-
"""图 7：谱系 marker 富集评分与耐药程序分（IMvigor210, n=348）。"""
from __future__ import annotations
import logging
import sys
from pathlib import Path

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'pipelines'))

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, pearsonr
from sklearn.linear_model import LinearRegression

import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.features.pathways import pathway_scores
from bladder_ici.features.signatures import resistance_program_score

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

OUT_M = ROOT / "results" / "metrics"
OUT_F = ROOT / "results" / "figures"
OUT_F.mkdir(parents=True, exist_ok=True)

cfg = load_config()
log = logging.getLogger('fig7')
logging.basicConfig(level=logging.WARNING)
train = load_cohort('IMvigor210', cfg, log)
expr = train.expr.loc[lambda d: ~d.index.duplicated()].groupby(level=0).mean()
expr = expr.loc[:, ~expr.columns.duplicated()]
pw = pathway_scores(expr)
res = resistance_program_score(pw, include=['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion'],
                               exclude=['immune_effector', 'apm'])
sc = pd.read_csv(OUT_M / 'lineage_marker_scores.csv', index_col=0, dtype={0: str})
sc.index = sc.index.astype(str)
sc = sc.loc[~sc.index.duplicated()]
res.index = res.index.astype(str)
res = res.loc[~res.index.duplicated()]
common = sc.index.intersection(res.index)
sc = sc.loc[common]
res = res.loc[common]
print('sc', sc.shape, 'res', res.shape, 'common', len(common))
print('sc idx sample', list(sc.index[:3]), 'res idx sample', list(res.index[:3]))

ORDER = ['Fibroblast_CAF', 'Myeloid', 'SPP1_macrophage', 'Endothelial', 'T_cell',
         'B_plasma', 'Neutrophil', 'Epithelial']
LABEL = {'Fibroblast_CAF': 'CAF', 'Myeloid': '髓系', 'SPP1_macrophage': 'SPP1+ 巨噬',
         'Endothelial': '内皮', 'T_cell': 'T 细胞', 'B_plasma': 'B/浆细胞',
         'Neutrophil': '中性粒', 'Epithelial': '上皮'}
rows = []
for k in ORDER:
    rho, p = spearmanr(res.values, sc[k].values)
    rows.append({'lineage': k, 'rho': rho, 'p': p})
tab = pd.DataFrame(rows)
print(tab.round(4).to_string(index=False))

fig = plt.figure(figsize=(13.5, 4.3))
gs = fig.add_gridspec(1, 4, width_ratios=[1.5, 1, 1, 1], wspace=0.42)

# A: 森林
ax = fig.add_subplot(gs[0, 0])
colors = ['#C44E52' if r > 0 else '#4C72B0' for r in tab.rho]
ypos = np.arange(len(tab))[::-1]
ax.barh(ypos, tab.rho, color=colors, alpha=0.85, height=0.62)
ax.set_yticks(ypos)
ax.set_yticklabels([LABEL[k] for k in tab.lineage], fontsize=9)
ax.axvline(0, color='k', lw=0.8)
ax.set_xlabel('Spearman ρ vs 耐药程序分', fontsize=9)
ax.set_title('A  谱系富集评分与耐药程序分', fontsize=10, loc='left')
for y, r in zip(ypos, tab.rho):
    ax.text(r + (0.02 if r >= 0 else -0.02), y, '%.2f' % r, va='center',
            ha='left' if r >= 0 else 'right', fontsize=8)
ax.set_xlim(-0.4, 0.8)
ax.tick_params(axis='x', labelsize=8)

# B/C/D: 散点
for i, (k, col) in enumerate([('Fibroblast_CAF', '#C44E52'), ('Myeloid', '#DD8452'),
                              ('Epithelial', '#4C72B0')]):
    ax = fig.add_subplot(gs[0, i + 1])
    x = sc[k].values
    y = res.values
    rho, p = spearmanr(x, y)
    ax.scatter(x, y, s=12, alpha=0.55, color=col, edgecolors='none')
    z = np.polyfit(x, y, 1)
    xs = np.linspace(x.min(), x.max(), 50)
    ax.plot(xs, np.polyval(z, xs), color='k', lw=1.2)
    ax.set_xlabel('%s 评分' % LABEL[k], fontsize=9)
    ax.set_ylabel('耐药程序分' if i == 0 else '', fontsize=9)
    ax.set_title('%s  ρ=%.2f, p=%.1e' % ('BCD'[i], rho, p), fontsize=9, loc='left')
    ax.tick_params(labelsize=8)

fig.savefig(OUT_F / 'fig8_lineage_marker_scores.png', dpi=300, bbox_inches='tight')
print('saved', OUT_F / 'fig8_lineage_marker_scores.png')
tab.to_csv(OUT_M / 'fig7_lineage_rho.csv', index=False)
