# -*- coding: utf-8 -*-
"""全因子组成扰动结果图：v1（仅上皮占比）vs v2（占比 + 间质:免疫配比）。"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
OUT = ROOT / 'outputs/figures'
OUT.mkdir(parents=True, exist_ok=True)

v1 = json.loads((ROOT / 'results/metrics/factorial_verdict.json').read_text(encoding='utf-8'))
v2 = json.loads((ROOT / 'results/metrics/factorial_v2_verdict.json').read_text(encoding='utf-8'))
v2 = sorted(v2, key=lambda r: 0 if r['cohort'] == 'GSE169379' else 1)
eff = pd.read_csv(ROOT / 'results/metrics/factorial_v2_effect_sizes.csv')
comp = pd.read_csv(ROOT / 'results/metrics/scrna_sample_composition.csv')

fig, axes = plt.subplots(2, 2, figsize=(13, 9.5))
fig.suptitle('全因子组成扰动：v1（仅上皮占比）与 v2（占比＋间质:免疫配比）的方差归因',
             fontsize=15, fontweight='bold', y=0.98)

# A: v1 primary window
ax = axes[0, 0]
coh = ['GSE169379', 'GSE135337']
rows = [next(x for x in v1 if x['cohort'] == c and x['window'] == 'primary_p_le_0.70') for c in coh]
share = {'组成(上皮占比 p)': [r['share_p'] for r in rows],
         '肿瘤细胞身份': [r['share_state'] for r in rows],
         '肿瘤 IFN-γ': [r['share_ifng'] for r in rows]}
x = np.arange(len(coh)); bottom = np.zeros(len(coh))
colors = ['#3d6fb4', '#e08b3c', '#c0504d']
for (k, v), c in zip(share.items(), colors):
    ax.bar(x, v, 0.55, bottom=bottom, label=k, color=c, edgecolor='white')
    for xi, (b, vv) in enumerate(zip(bottom, v)):
        ax.text(xi, b + vv / 2, f'{vv:.0%}', ha='center', va='center', color='white', fontsize=11)
    bottom += np.array(v)
ax.set_xticks(x); ax.set_xticklabels(coh); ax.set_ylim(0, 1)
ax.set_ylabel('Shapley R² 份额')
ax.set_title('v1：组成轴＝上皮占比（0.20–0.70）', fontsize=12)
ax.legend(fontsize=9, loc='upper right', framealpha=0.9)

# B: v2
ax = axes[0, 1]
share = {'组成：上皮占比 p': [r['four_factor']['p'] for r in v2],
         '组成：间质:免疫配比': [r['four_factor']['arch'] for r in v2],
         '肿瘤细胞身份': [r['four_factor']['state'] for r in v2],
         '肿瘤 IFN-γ': [r['four_factor']['ifng'] for r in v2]}
x = np.arange(len(v2)); bottom = np.zeros(len(v2))
colors = ['#3d6fb4', '#7ba7d7', '#e08b3c', '#c0504d']
for (k, v), c in zip(share.items(), colors):
    ax.bar(x, v, 0.55, bottom=bottom, label=k, color=c, edgecolor='white')
    for xi, (b, vv) in enumerate(zip(bottom, v)):
        if vv > 0.04:
            ax.text(xi, b + vv / 2, f'{vv:.0%}', ha='center', va='center',
                    color='white', fontsize=10)
    bottom += np.array(v)
ax.set_xticks(x); ax.set_xticklabels([f"{r['cohort']}\n组成合计 {r['group_share_comp']:.0%}"
                                      for r in v2])
ax.set_ylim(0, 1); ax.set_ylabel('Shapley R² 份额')
ax.set_title('v2：组成轴＝占比＋配比（4 因素全因子）', fontsize=12)
ax.legend(fontsize=9, loc='upper right', framealpha=0.9)

# C: 实测样本组成
ax = axes[1, 0]
for coh_name, marker, color in (('GSE169379', 'o', '#3d6fb4'), ('GSE135337', 's', '#e08b3c')):
    d = comp[comp.cohort == coh_name]
    ax.scatter(d.p, d.stromal_share, s=70, marker=marker, alpha=0.8, label=coh_name, color=color)
ax.axvspan(0.20, 0.70, color='#cccccc', alpha=0.35, label='原稿假定的“真实组织区间”')
for y, lab in ((0.05, 'immune_hot'), (0.68, 'stroma_rich')):
    ax.axhline(y, ls='--', lw=1, color='#666')
    ax.text(0.02, y + 0.02, f'v2 arch={lab}', fontsize=9, color='#444')
ax.set_xlabel('上皮占比 p'); ax.set_ylabel('间质占非上皮比例')
ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02)
ax.set_title('两个单细胞队列的实测样本组成（26+8 例）', fontsize=12)
ax.legend(fontsize=9, loc='center right')

# D: 效应量
ax = axes[1, 1]
order = ['p', 'arch', 'state', 'ifng']
labels = {'p': '上皮占比 p', 'arch': '间质:免疫配比', 'state': '肿瘤细胞身份', 'ifng': '肿瘤 IFN-γ'}
w = 0.36
for i, coh_name in enumerate(coh):
    d = eff[eff.cohort == coh_name].set_index('factor').loc[order]
    ax.bar(np.arange(4) + (i - 0.5) * w, d['in_sd'], w, label=coh_name,
           color=['#3d6fb4', '#e08b3c'][i], edgecolor='white')
ax.set_xticks(np.arange(4)); ax.set_xticklabels([labels[k] for k in order], fontsize=10)
ax.set_ylabel('逐级跨度 / 队列内 SD')
ax.set_title('各因素的效应量（跨度，标准化）', fontsize=12)
ax.axhline(1.0, ls=':', color='#999', lw=1)
ax.legend(fontsize=9)

fig.text(0.5, 0.005,
         '注：v1 把“组织构成”只当作上皮总量，低估了组成轴；v2 加入间质:免疫配比后组成轴转为主导，'
         '但配比维度在 GSE135337 中缺失（该队列无 CAF/内皮注释）。',
         ha='center', fontsize=9, color='#555')
fig.tight_layout(rect=[0, 0.02, 1, 0.96])
p = OUT / 'fig_composition_factorial_v1_v2.png'
fig.savefig(p, dpi=220)
print('saved', p)
