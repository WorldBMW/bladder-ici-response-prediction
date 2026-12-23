# -*- coding: utf-8 -*-
"""新稿 Figure 1：研究设计（组成扰动—可识别性—观测层归因）。"""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(r'G:\predict\bladder-ici-response-prediction\outputs\figures\fig1_design_v3.png')
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['font.size'] = 8

fig, ax = plt.subplots(figsize=(11.2, 6.4), dpi=220)
ax.set_xlim(0, 112)
ax.set_ylim(0, 64)
ax.axis('off')

C = {'a': '#2f6fa8', 'b': '#c8622a', 'c': '#2f8a63', 'd': '#8a3b73'}


def panel(x, y, w, h, title, color, items):
    gap_auto = (h - 9.2) / max(len(items), 1)
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.6,rounding_size=1.0',
                                linewidth=1.1, edgecolor=color, facecolor='white'))
    ax.add_patch(FancyBboxPatch((x, y + h - 4.4), w, 4.4, boxstyle='round,pad=0.6,rounding_size=1.0',
                                linewidth=0, facecolor=color))
    ax.text(x + w / 2, y + h - 2.2, title, ha='center', va='center',
            color='white', fontsize=9, fontweight='bold')
    ty = y + h - 7.2
    for txt, bold, gap in items:
        ax.text(x + 1.6, ty, txt, ha='left', va='top', fontsize=7.2,
                fontweight='bold' if bold else 'normal', color='#1a1a1a')
        ty -= gap_auto


panel(1.5, 30, 25, 32, 'A  Data', C['a'], [
    ('Single-cell (3 cohorts)', True, 3.0),
    ('GSE169379   67,988 nuclei', False, 2.6),
    ('GSE135337   40,346 cells', False, 2.6),
    ('GSE222315   102,232 cells', False, 3.4),
    ('Bulk (3 cohorts)', True, 3.0),
    ('IMvigor210   n = 348', False, 2.6),
    ('GSE176307    n = 88 (86)', False, 2.6),
    ('TCGA-BLCA    n = 408', False, 2.6),
    ('marker-based annotation', False, 2.6),
    ('5 compartments, margin 0.15', False, 2.6),
])

panel(29, 30, 27, 32, 'B  Factorial pseudo-bulk', C['b'], [
    ('Factors perturbed independently', True, 3.0),
    ('epithelial fraction  0.15-0.70', False, 2.6),
    ('   (cohort 3: 0.05-0.70)', False, 2.6),
    ('stromal:immune architecture  3', False, 2.6),
    ('tumour identity  4 states', False, 2.6),
    ('IFN-g programme  3 tertiles', False, 3.2),
    ('4 x 3 x 4 x 3 = 144 conditions', True, 2.6),
    ('x 10 replicates, 5,000 cells', False, 2.6),
    ('= 1,440 pseudo-bulk / cohort', False, 2.6),
    ('(1,800 in GSE222315)', False, 2.6),
])

panel(58.5, 30, 26, 32, 'C  Identifiability', C['c'], [
    ('Spike-in calibration', True, 3.0),
    ('400 specific genes + NNLS', False, 2.6),
    ('+ isotonic recalibration', False, 2.6),
    ('r 0.96-0.99, RMSE 0.03', False, 3.0),
    ('limits', True, 3.0),
    ('epithelial floor 0.064', False, 2.6),
    ('5 harmonisation schemes fail', False, 2.6),
    ('bulk epithelial IQR = 0.000', False, 2.6),
    ('-> relative shares only', False, 2.6),
])

panel(87, 30, 23.5, 32, 'D  Attribution', C['d'], [
    ('Controlled (3 cohorts)', True, 3.0),
    ('composition 78.7 / 92.3 / 98.4%', False, 2.6),
    ('architecture 72.7-97.7%', False, 2.6),
    ('epithelium 0.7-6.5%', False, 3.2),
    ('Observational (3 bulks)', True, 3.0),
    ('composition block 0.38-0.42', False, 2.6),
    ('masked genes: rho 0.69-0.78', False, 2.6),
    ('response: 0.02 vs clinical 0.13', False, 2.6),
])

# 底部：主张与边界
ax.add_patch(FancyBboxPatch((1.5, 1.2), 109, 26.5, boxstyle='round,pad=0.6,rounding_size=1.0',
                            linewidth=1.1, edgecolor='#444444', facecolor='#fbfbfb'))
ax.text(56, 26.5, 'What the score reads, and what it does not', ha='center', va='center',
        fontsize=9.5, fontweight='bold', color='#1a1a1a')

ax.text(6, 21.5, 'Composition axis', ha='left', va='center', fontsize=7.8, fontweight='bold', color=C['b'])
ax.text(6, 18.6, 'explains 78.7 / 92.3 / 98.4% of score variance in the three single-cell cohorts',
        ha='left', va='center', fontsize=7.6)
ax.text(6, 15.8, '92.3 and 98.4% survive ssGSEA rescoring; 64.3% in GSE169379 (1.8x tumour axis)',
        ha='left', va='center', fontsize=7.6, color='#8a3b73')
ax.text(6, 13.0, 'stromal:immune architecture, not epithelial fraction, carries the axis',
        ha='left', va='center', fontsize=7.6)

ax.text(6, 9.4, 'Response axis', ha='left', va='center', fontsize=7.8, fontweight='bold', color=C['a'])
ax.text(6, 6.5, 'composition contributes 1.9 / 2.5% of response variance; clinical variables 12.5 / 17.1%',
        ha='left', va='center', fontsize=7.6)
ax.text(6, 3.8, 'epithelial-prominence strata do not replicate (P = 0.66 local, 0.29 official matrix)',
        ha='left', va='center', fontsize=7.6)

for x0, x1 in [(26.5, 29), (56, 58.5), (84.5, 87)]:
    ax.add_patch(FancyArrowPatch((x0 + 0.4, 47.5), (x1 - 0.2, 47.5), arrowstyle='-|>',
                                 mutation_scale=11, linewidth=1.1, color='#555555'))

plt.tight_layout(pad=0.3)
fig.savefig(OUT, bbox_inches='tight', facecolor='white')
print('saved', OUT)


