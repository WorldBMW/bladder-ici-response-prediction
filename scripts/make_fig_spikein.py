# -*- coding: utf-8 -*-
"""S1 校准结果图：回收精度 + 为什么原反卷积会塌缩。"""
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
rec = pd.read_csv(ROOT / 'results/metrics/spikein_v3_recovery_isotonic.csv')
v1 = pd.read_csv(ROOT / 'results/metrics/spikein_summary.csv')
v2 = pd.read_csv(ROOT / 'results/metrics/spikein_v2_summary.csv')
v3 = json.loads((ROOT / 'results/metrics/spikein_final_calibration.json').read_text(encoding='utf-8'))
te = rec[rec.set == 'test']

fig = plt.figure(figsize=(13.5, 9.0))
gs = fig.add_gridspec(2, 3, hspace=0.38, wspace=0.32)
fig.suptitle('S1 spike-in 校准：bulk 组成能否被还原（留出集 200 个伪 bulk）', fontsize=15,
             fontweight='bold')

panels = [('epithelial', '上皮占比', '#3d6fb4'), ('stromal', '间质占比', '#c0504d'),
          ('immune', '免疫占比', '#4f8f5b')]
for ax_i, (key, label, color) in enumerate(panels):
    ax = fig.add_subplot(gs[0, ax_i])
    t, e = te[f'true_{key}'], te[f'est_{key}']
    ax.scatter(t, e, s=16, alpha=0.55, color=color, edgecolors='none')
    lim = [0, max(t.max(), e.max()) * 1.05]
    ax.plot(lim, lim, 'k--', lw=1)
    m = v3['test_metrics'][key]
    ax.set_title(f'{label}  r={m["r"]:.3f}  RMSE={m["rmse"]:.3f}', fontsize=12)
    ax.set_xlabel('真实比例'); ax.set_ylabel('估计比例')
    ax.set_xlim(lim); ax.set_ylim(lim)

# Bland-Altman：上皮（最难的一室）
ax = fig.add_subplot(gs[1, 0])
diff = te['est_epithelial'] - te['true_epithelial']
mean = (te['est_epithelial'] + te['true_epithelial']) / 2
ax.scatter(mean, diff, s=16, alpha=0.55, color='#3d6fb4', edgecolors='none')
ax.axhline(diff.mean(), color='#333', lw=1)
ax.axhline(diff.mean() + 1.96 * diff.std(), color='#999', ls='--', lw=1)
ax.axhline(diff.mean() - 1.96 * diff.std(), color='#999', ls='--', lw=1)
ax.set_title('上皮占比：Bland–Altman', fontsize=12)
ax.set_xlabel('真实与估计的均值'); ax.set_ylabel('估计 − 真实')

# 间质占比（论文真正要用的坐标）
ax = fig.add_subplot(gs[1, 1])
t, e = te['true_stromal_share'], te['est_stromal_share']
ax.scatter(t, e, s=16, alpha=0.55, color='#7b5aa6', edgecolors='none')
ax.plot([0, 1], [0, 1], 'k--', lw=1)
m = v3['test_metrics']['stromal_share']
ax.set_title(f'间质占非上皮比例  r={m["r"]:.3f}  RMSE={m["rmse"]:.3f}', fontsize=12)
ax.set_xlabel('真实比例'); ax.set_ylabel('估计比例')
ax.set_xlim(0, 1); ax.set_ylim(0, 1)

# 三套签名矩阵的 RMSE 对比（解释原反卷积塌缩）
ax = fig.add_subplot(gs[1, 2])
configs = [('834 基因\n全表达谱签名\ncond=19.2', v1[v1.method == 'nnls'], '#b0b0b0'),
           ('121 特异基因\nNNLS\ncond=5.4', v2[v2.method == 'nnls'], '#e08b3c'),
           ('400 特异基因\nNNLS+保序重校准\ncond=5.3', None, '#3d6fb4')]
names = ['epithelial', 'stromal', 'immune']
labels = ['上皮', '间质', '免疫']
w = 0.26
for i, (lab, df, color) in enumerate(configs):
    if df is None:
        vals = [v3['test_metrics'][n]['rmse'] for n in names]
    else:
        vals = [float(df[df.target == n].rmse.iloc[0]) for n in names]
    ax.bar(np.arange(3) + (i - 1) * w, vals, w, label=lab, color=color, edgecolor='white')
    for j, v in enumerate(vals):
        ax.text(j + (i - 1) * w, v + 0.005, f'{v:.3f}', ha='center', fontsize=8)
ax.axhline(0.08, color='#c0504d', ls=':', lw=1.2)
ax.text(2.42, 0.085, '判据 0.08', color='#c0504d', fontsize=8, ha='right')
ax.set_xticks(range(3)); ax.set_xticklabels(labels)
ax.set_ylabel('RMSE')
ax.set_ylim(0, 0.40)
ax.set_title('三种签名矩阵的回收误差', fontsize=12)
ax.legend(fontsize=7.5, loc='upper right')

fig.text(0.5, 0.01,
         '注：伪 bulk 由未参与签名构建的另一半患者细胞按 Dirichlet 比例混合（5,000 细胞/样本，300 个）；'
         '重校准的斜率截距只在调参集拟合，图中精度全部来自留出集。',
         ha='center', fontsize=8.5, color='#555')
p = OUT / 'fig_spikein_calibration.png'
fig.savefig(p, dpi=220, bbox_inches='tight')
print('saved', p)
