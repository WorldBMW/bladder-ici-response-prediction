# -*- coding: utf-8 -*-
"""谱系 marker 富集评分 + 与耐药/程序分的相关与偏相关。

替代已证明退化的绝对比例去卷积（v2a/v2b/v2c 都退化为 CAF≈0.91）。
只做方向性推断：谱系富集是否与耐药程序分同向。
"""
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

OUT_M = ROOT / "results" / "metrics"
cfg = load_config()
log = logging.getLogger('lineage')
logging.basicConfig(level=logging.INFO)

train = load_cohort('IMvigor210', cfg, log)
expr = train.expr
expr = expr.loc[~expr.index.duplicated()].groupby(level=0).mean()
expr = expr.loc[:, ~expr.columns.duplicated()]
print('expr', expr.shape)

# ---- 程序分 ----
pw = pathway_scores(expr)
print('programs', list(pw.columns))
res = resistance_program_score(
    pw, include=['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion'],
    exclude=['immune_effector', 'apm'])
print('resistance_score', res.describe().round(3).to_dict())

# ---- 谱系 marker 评分 ----
GENE_SETS = {
    'Epithelial': ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'CDH1', 'KRT5', 'KRT14', 'KRT6A'],
    'Fibroblast_CAF': ['COL1A1', 'COL1A2', 'COL3A1', 'DCN', 'LUM', 'FAP', 'PDGFRB', 'POSTN', 'FN1'],
    'Endothelial': ['PECAM1', 'VWF', 'CDH5', 'ENG', 'CLDN5', 'ESAM'],
    'Myeloid': ['CD68', 'CSF1R', 'AIF1', 'LYZ', 'ITGAM', 'CD14', 'C1QA', 'C1QB', 'FCGR2A'],
    'SPP1_macrophage': ['SPP1', 'MMP9', 'TREM2', 'CD9', 'GPNMB', 'VEGFA'],
    'T_cell': ['CD3D', 'CD3E', 'CD2', 'CD8A', 'CD4', 'GZMB', 'PRF1', 'GZMK'],
    'B_plasma': ['MS4A1', 'CD79A', 'CD19', 'MZB1', 'IGHG1', 'IGKC'],
    'Neutrophil': ['FCGR3B', 'CXCR2', 'S100A8', 'S100A9', 'CSF3R'],
}
raw = {}
used = {}
missing = {}
for k, gl in GENE_SETS.items():
    gl2 = [g for g in gl if g in expr.index]
    missing[k] = [g for g in gl if g not in expr.index]
    if len(gl2) < 3:
        print('skip', k, gl2)
        continue
    raw[k] = expr.loc[gl2].mean(axis=0)
    used[k] = gl2
sc = pd.DataFrame(raw)
print('\n谱系评分（marker log 均值）:')
print(sc.describe().round(2).to_string())
print('\n使用基因数:', {k: len(v) for k, v in used.items()})
print('缺失基因:', {k: v for k, v in missing.items() if v})
sc.to_csv(OUT_M / 'lineage_marker_scores.csv')

# ---- 相关：resistance_score ~ 谱系评分 ----
rows = []
for k in sc.columns:
    rho, p = spearmanr(res.values, sc[k].values)
    rows.append({'target': 'resistance_score', 'predictor': k, 'test': 'spearman',
                 'rho': float(rho), 'p_value': float(p), 'n': len(res)})
# 程序分本身 ~ 对应谱系（验证程序分确实是谱系读数）
for prog in ['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion', 'immune_effector']:
    if prog not in pw.columns:
        continue
    for k in sc.columns:
        rho, p = spearmanr(pw[prog].values, sc[k].values)
        rows.append({'target': 'program:' + prog, 'predictor': k, 'test': 'spearman',
                     'rho': float(rho), 'p_value': float(p), 'n': len(pw)})
corr = pd.DataFrame(rows)
print('\n=== resistance_score ~ 谱系评分 ===')
print(corr[corr.target == 'resistance_score'][['predictor', 'rho', 'p_value']].round(4).to_string(index=False))
print('\n=== 各程序分 ~ 谱系评分（看程序分是否真是谱系读数）===')
piv = corr[corr.target.str.startswith('program:')].pivot(index='target', columns='predictor', values='rho')
print(piv.round(3).to_string())


# ---- 偏相关 ----
def partial_corr(x, y, controls):
    dat = pd.concat([x.rename('x'), y.rename('y'),
                     pd.concat(controls, axis=1)], axis=1).dropna()
    Xc = dat.iloc[:, 2:].values
    rx = LinearRegression().fit(Xc, dat['x'].values).predict(Xc)
    ry = LinearRegression().fit(Xc, dat['y'].values).predict(Xc)
    r, p = pearsonr(dat['x'].values - rx, dat['y'].values - ry)
    n = len(dat)
    # Fisher z 的近似 p 用 pearson 的自由度
    return float(r), float(p), n


prows = []
for k in ['Myeloid', 'SPP1_macrophage', 'Fibroblast_CAF', 'Endothelial']:
    if k not in sc.columns:
        continue
    r, p, n = partial_corr(res, sc[k], [sc['Epithelial']])
    prows.append({'target': 'resistance_score', 'predictor': k,
                  'controls': 'Epithelial', 'partial_r': r, 'p_value': p, 'n': n})
    r, p, n = partial_corr(res, sc[k], [sc['Epithelial'], sc['Fibroblast_CAF'], sc['T_cell']])
    prows.append({'target': 'resistance_score', 'predictor': k,
                  'controls': 'Epithelial+CAF+T_cell', 'partial_r': r, 'p_value': p, 'n': n})
part = pd.DataFrame(prows)
print('\n=== 偏相关（控制上皮等）===')
print(part.round(4).to_string(index=False))

out = pd.concat([corr.assign(test='spearman'), part.assign(test='partial')], ignore_index=True)
out.to_csv(OUT_M / 'lineage_program_correlation.csv', index=False)

# ---- CLR（成分数据）----
print('\n=== 谱系评分间 Spearman ===')
print(sc.corr(method='spearman').round(3).to_string())
print('\n=== 程序分间 Spearman ===')
print(pw.corr(method='spearman').round(3).to_string())
print('\nDONE -> lineage_marker_scores.csv / lineage_program_correlation.csv')
