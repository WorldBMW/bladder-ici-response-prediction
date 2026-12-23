# -*- coding: utf-8 -*-
"""用 IMvigor210 的 bulk 反卷积比例，给 v2 的组成坐标（上皮占比 p、间质:免疫配比）
做经验分布匹配，检验 v2 的 arch 三档是否覆盖真实组织区间。"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
fr = pd.read_csv(ROOT / 'results/metrics/deconv_v2c_fractions.csv')
sc = pd.read_csv(ROOT / 'results/metrics/resistance_score_imvigor210.csv')
cl = pd.read_csv(ROOT / 'data/processed/IMvigor210_master.csv')
d = fr.merge(sc, on='patient_id', how='inner').merge(
    cl[['patient_id', 'response', 'immune_phenotype']], on='patient_id', how='left')

epi = d['Epithelial_tumor_frac'] + d['Urothelium_normal_frac']
stroma = d['Fibroblast_CAF_frac'] + d['Endothelial_frac']
immune = d['Myeloid_frac'] + d['T_cell_frac'] + d['B_plasma_frac']
d['p'] = epi / (epi + stroma + immune)
nonepi = stroma + immune
d['stromal_share'] = np.where(nonepi > 0, stroma / nonepi, np.nan)

print('n =', len(d))
for col in ('p', 'stromal_share'):
    q = d[col].quantile([0, .1, .25, .5, .75, .9, 1]).round(3)
    print(col, dict(q))
print('\n上皮占比分布（p）:')
print(pd.cut(d['p'], [0, .05, .15, .30, .50, .70, 1.0]).value_counts().sort_index().to_string())
print('\n间质占非上皮比例分布:')
print(pd.cut(d['stromal_share'], [-.01, .1, .3, .5, .7, .9, 1.01]).value_counts()
      .sort_index().to_string())

print('\nv2 三档 arch 的 stromal_share 落点（按定义权重）:')
for name, w in {'immune_hot': dict(fib=0.03, endo=0.02, imm=0.95),
                'balanced(队列观测)': None,
                'stroma_rich': dict(fib=0.54, endo=0.14, imm=0.32)}.items():
    if w is None:
        s = d['stromal_share'].median()
        print(f'  {name}: {s:.3f} (IMvigor210 中位数)')
    else:
        print(f'  {name}: {(w["fib"] + w["endo"]) / (w["fib"] + w["endo"] + w["imm"]):.3f}')

print('\n耐药分与组成坐标的相关：')
for col in ('p', 'stromal_share'):
    sub = d[[col, 'resistance_score']].dropna()
    r = np.corrcoef(sub[col], sub['resistance_score'])[0, 1]
    print(f'  r({col}, score) = {r:+.3f}  (n={len(sub)})')

d[['patient_id', 'p', 'stromal_share', 'resistance_score']].to_csv(
    ROOT / 'results/metrics/bulk_composition_coordinates_imvigor210.csv',
    index=False, encoding='utf-8-sig')
