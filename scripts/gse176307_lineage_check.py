# -*- coding: utf-8 -*-
"""GSE176307（ICI 治疗队列）：谱系富集评分与应答的关联。"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

OUT_M = ROOT / "results" / "metrics"

e = pd.read_csv(ROOT / "data" / "raw" / "GSE176307" / "expression.csv", index_col=0)
print('expr', e.shape, 'range %.2f..%.2f' % (np.nanmin(e.values), np.nanmax(e.values)))
print('idx', list(e.index[:4]), 'cols', list(e.columns[:4]))
e.index = e.index.astype(str)
e = e.groupby(level=0).mean()
lab = pd.read_csv(ROOT / "data" / "raw" / "GSE176307" / "labels.csv")
lab['patient_id'] = lab['patient_id'].astype(str)
lab = lab.dropna(subset=['response']).set_index('patient_id')
common = e.columns.astype(str).intersection(lab.index)
print('matched samples', len(common))
e = e.loc[:, common]
lab = lab.loc[common]
print('应答率 %.3f (n=%d)' % (lab['response'].mean(), len(lab)))

logexpr = np.log2(e + 1.0)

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
y = lab['response'].values.astype(int)
rows = []
sc = {}
for k, gl in GENE_SETS.items():
    gl2 = [g for g in gl if g in logexpr.index]
    if len(gl2) < 3:
        print('skip', k, gl2)
        continue
    s = logexpr.loc[gl2].mean(axis=0).values
    sc[k] = s
    auc = roc_auc_score(y, s)
    auc = max(auc, 1 - auc)
    sc_ = StandardScaler().fit_transform(s.reshape(-1, 1))
    lr = LogisticRegression(max_iter=2000).fit(sc_, y)
    beta = float(lr.coef_[0][0])
    # Wald p
    from scipy.stats import norm
    p = float(2 * norm.sf(abs(beta) / 1.0)) if False else None
    rows.append({'cohort': 'GSE176307', 'lineage': k, 'n_markers': len(gl2),
                 'auc': float(auc), 'beta_per_sd': beta, 'or_per_sd': float(np.exp(beta))})
tab = pd.DataFrame(rows).sort_values('auc', ascending=False)
print('\n=== GSE176307（n=%d，应答率 %.2f）：谱系评分 vs 应答 ===' % (len(y), y.mean()))
print(tab.round(4).to_string(index=False))
tab.to_csv(OUT_M / 'gse176307_lineage_response.csv', index=False)

# 评分间相关 + 与耐药程序分
print('\n=== 评分间 Spearman（GSE176307） ===')
print(pd.DataFrame(sc).corr(method='spearman').round(3).to_string())
