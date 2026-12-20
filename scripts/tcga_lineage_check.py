# -*- coding: utf-8 -*-
"""跨队列一致性：TCGA-BLCA bulk 上重复「谱系富集评分 vs 耐药程序分」。"""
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
from scipy.stats import spearmanr

from bladder_ici.features.pathways import pathway_scores
from bladder_ici.features.signatures import resistance_program_score

OUT_M = ROOT / "results" / "metrics"

t = pd.read_csv(ROOT / "data" / "raw" / "TCGA_BLCA" / "expression.csv", index_col=0)
t.index = t.index.astype(str)
t = t.groupby(level=0).mean()
print('TCGA', t.shape, 'value mean %.2f' % t.values.mean())
logcpm = np.log2(t + 1.0)

pw = pathway_scores(logcpm[logcpm.mean(axis=1) > 0.1])
res = resistance_program_score(pw, include=['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion'],
                               exclude=['immune_effector', 'apm'])
print('res', res.describe().round(3).to_dict())

GENE_SETS = {
    'Epithelial': ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'CDH1', 'KRT5', 'KRT14', 'KRT6A'],
    'Fibroblast_CAF': ['COL1A1', 'COL1A2', 'COL3A1', 'DCN', 'LUM', 'FAP', 'PDGFRB', 'POSTN', 'FN1'],
    'Endothelial': ['PECAM1', 'VWF', 'CDH5', 'ENG', 'CLDN5', 'ESAM'],
    'Myeloid': ['CD68', 'CSF1R', 'AIF1', 'LYZ', 'ITGAM', 'CD14', 'C1QA', 'C1QB', 'FCGR2A'],
    'SPP1_macrophage': ['SPP1', 'MMP9', 'TREM2', 'CD9', 'GPNMB', 'VEGFA'],
    'T_cell': ['CD3D', 'CD3E', 'CD2', 'CD8A', 'CD4', 'GZMB', 'PRF1', 'GZMK'],
    'B_plasma': ['MS4A1', 'CD79A', 'CD19', 'MZB1', 'IGHG1', 'IGKC'],
}
rows = []
sc = {}
for k, gl in GENE_SETS.items():
    gl2 = [g for g in gl if g in logcpm.index]
    if len(gl2) < 3:
        print('skip', k)
        continue
    s = logcpm.loc[gl2].mean(axis=0)
    sc[k] = s
    rho, p = spearmanr(res.values, s.values)
    rows.append({'cohort': 'TCGA_BLCA', 'lineage': k, 'n_markers': len(gl2),
                 'rho': float(rho), 'p_value': float(p), 'n': int(len(res))})
tab = pd.DataFrame(rows).sort_values('rho', ascending=False)
print('\n=== TCGA-BLCA: resistance_score ~ 谱系评分 ===')
print(tab.round(4).to_string(index=False))
tab.to_csv(OUT_M / 'tcga_lineage_correlation.csv', index=False)
pd.DataFrame(sc).to_csv(OUT_M / 'tcga_lineage_scores.csv')

# 偏相关（控制上皮）
from sklearn.linear_model import LinearRegression
from scipy.stats import pearsonr
dat = pd.DataFrame(sc)
dat['res'] = res.values
for k in ['Fibroblast_CAF', 'Myeloid', 'SPP1_macrophage', 'Endothelial']:
    if k not in dat or 'Epithelial' not in dat:
        continue
    Xc = dat[['Epithelial']].values
    rx = LinearRegression().fit(Xc, dat[k].values).predict(Xc)
    ry = LinearRegression().fit(Xc, dat['res'].values).predict(Xc)
    r, p = pearsonr(dat[k].values - rx, dat['res'].values - ry)
    print('  偏相关 %-16s | Epithelial: r=%.3f p=%.2e' % (k, r, p))
