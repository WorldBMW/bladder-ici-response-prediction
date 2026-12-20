# -*- coding: utf-8 -*-
"""Figure: composition perturbation (three-factor in silico experiment)."""
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = r'G:\predict\bladder-ici-response-prediction'
sims = pd.read_csv(ROOT + r'\results\metrics\composition_perturbation_sims.csv')

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8,
                     'axes.linewidth': 0.7, 'axes.spines.top': False,
                     'axes.spines.right': False})

fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.0))
ax = axes[0, 0]
colors = {'GSE169379': '#1f4e79', 'GSE135337': '#c0504d'}
for coh, g in sims.groupby('cohort'):
    comp = g[g.axis == 'composition']
    mu, sd = comp['resistance'].mean(), comp['resistance'].std(ddof=1)
    m = comp.groupby('level')['resistance'].mean()
    s = comp.groupby('level')['resistance'].std(ddof=1)
    x = m.index.astype(float)
    ax.errorbar(x, (m - mu) / sd, yerr=s / sd, marker='o', ms=3, lw=1.1,
                capsize=2, color=colors[coh], label=coh)
ax.set_xlabel('Epithelial (tumour) cell fraction')
ax.set_ylabel('Resistance score (SD of simulations)')
ax.set_title('a  Tissue composition', loc='left', fontweight='bold')
ax.legend(frameon=False, fontsize=7, loc='upper right')
ax.axhline(0, color='0.8', lw=0.6, zorder=0)

ax = axes[0, 1]
g = sims[sims.cohort == 'GSE169379']
comp = g[g.axis == 'composition']
mu, sd = comp['resistance'].mean(), comp['resistance'].std(ddof=1)
order = ['CDH12_Epithelial', 'Intermediate_Epithelial', 'Cycling_Epithelial', 'KRT13_KRT17_Epithelial']
short = {'CDH12_Epithelial': 'CDH12', 'Intermediate_Epithelial': 'Interm.',
         'Cycling_Epithelial': 'Cycling', 'KRT13_KRT17_Epithelial': 'KRT13/17'}
for ax_i, (axis_name, mk, col, lab) in enumerate([
        ('tumor_identity', 'o', '#2e75b6', 'epithelium 88%'),
        ('tumor_identity_lowepi', 's', '#9dc3e6', 'epithelium 30%')]):
    s = g[g.axis == axis_name].groupby('level')['resistance']
    m, e = s.mean(), s.std(ddof=1)
    xs = [order.index(k) if k in order else 0 for k in m.index]
    ax.errorbar(xs, (m.values - mu) / sd, yerr=(e.values / sd), marker=mk, ms=3.5,
                lw=1.1, capsize=2, color=col, label=lab)
ax.set_xticks(range(len(order)))
ax.set_xticklabels([short[o] for o in order], rotation=20, ha='right')
ax.set_ylabel('Resistance score (SD)')
ax.set_title('b  Tumour-cell identity', loc='left', fontweight='bold')
ax.legend(frameon=False, fontsize=7)
ax.axhline(0, color='0.8', lw=0.6, zorder=0)

ax = axes[1, 0]
s = g[g.axis == 'tumor_ifng'].groupby('level')['resistance']
m, e = s.mean(), s.std(ddof=1)
ax.errorbar(range(len(m)), (m.values - mu) / sd, yerr=e.values / sd, marker='o', ms=3.5,
            lw=1.1, capsize=2, color='#548235')
ax.set_xticks(range(len(m)))
ax.set_xticklabels(['Q%d' % (i + 1) for i in range(len(m))])
ax.set_xlabel('Epithelial IFN-\u03b3 / effector program (tercile)')
ax.set_ylabel('Resistance score (SD)')
ax.set_title('c  Tumour-cell IFN-\u03b3 state', loc='left', fontweight='bold')
ax.axhline(0, color='0.8', lw=0.6, zorder=0)

ax = axes[1, 1]
ax_csv = pd.read_csv(ROOT + r'\results\metrics\composition_perturbation_axes.csv')
comp = g[g.axis == 'composition']
scale = comp['resistance'].std(ddof=1)
def span(axis_name):
    s = ax_csv[(ax_csv.cohort == 'GSE169379') & (ax_csv.axis == axis_name)]
    return float(s['span'].iloc[0]) / scale
vals = [span('composition'), span('tumor_identity'), span('tumor_ifng')]
labs = ['composition', 'tumour\nidentity', 'tumour\nIFN-\u03b3']
ax.bar(range(3), vals, color=['#1f4e79', '#2e75b6', '#548235'], width=0.6)
for i, v in enumerate(vals):
    ax.text(i, v + 0.1, '%.1f' % v, ha='center', fontsize=7)
ax.set_xticks(range(3))
ax.set_xticklabels(labs, fontsize=7)
ax.set_ylabel('Span (SD of composition axis)')
ax.set_title('d  Effect size by factor', loc='left', fontweight='bold')

fig.tight_layout()
fig.savefig(ROOT + r'\outputs\figures\fig10_composition_perturbation.png', dpi=400)
fig.savefig(ROOT + r'\results\figures\fig10_composition_perturbation.png', dpi=400)
print('saved')
print('scale = %.4f' % scale)
for l, v in zip(labs, vals):
    print(l.replace(chr(10), ' '), round(v, 2))
