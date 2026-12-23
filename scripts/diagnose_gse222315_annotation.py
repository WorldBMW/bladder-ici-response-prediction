# -*- coding: utf-8 -*-
"""注释口径诊断：绝对 logCPM 打分 vs 细胞内秩打分。

内部验证：同一患者的 BCa 与 NAT 相比，肿瘤标本的上皮比例应更高（配对一致性）。
哪个口径在配对比较里更一致、类间边际更大，就用哪个出最终注释。
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
NPZ = ROOT / 'data/processed/gse222315_counts.npz'
COMPART = {
    'Epithelial': ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'KRT7', 'KRT13', 'KRT17', 'KRT20', 'ELF3'],
    'Fibroblast': ['COL1A1', 'COL1A2', 'COL3A1', 'FAP', 'ACTA2', 'PDGFRB', 'POSTN', 'LUM', 'DCN'],
    'Endothelial': ['PECAM1', 'VWF', 'CDH5', 'CLDN5', 'FLT1', 'EMCN', 'RAMP2'],
    'Myeloid': ['CD68', 'CD163', 'C1QA', 'C1QB', 'CSF1R', 'ITGAM', 'AIF1', 'TYROBP', 'LYZ'],
    'Lymphocyte': ['PTPRC', 'CD3D', 'CD3E', 'CD2', 'CD8A', 'IL7R', 'CD52', 'MS4A1', 'TRBC1'],
}

z = np.load(NPZ, allow_pickle=True)
M = csr_matrix((z['data'], z['indices'], z['indptr']),
               shape=(len(z['indptr']) - 1, len(z['genes'])))
genes = [str(g) for g in z['genes']]
lib = z['lib'].astype(float)
smp = z['sample'].astype(int)
smp_names = [str(x) for x in z['sample_names']]
X = M.toarray().astype(np.float32)

cols = {c: [genes.index(g) for g in gs if g in genes] for c, gs in COMPART.items()}
print({c: len(v) for c, v in cols.items()})


def score_abs():
    lg = np.log2(X / np.maximum(lib, 1)[:, None] * 1e6 + 1.0)
    return np.column_stack([lg[:, cols[c]].mean(axis=1) for c in COMPART]), 'logcpm'


def score_rank():
    # 细胞内秩（跨 145 个基因），只看该基因在细胞内的相对位置，抵消文库大小与测序深度差异
    order = np.argsort(np.argsort(-X, axis=1), axis=1).astype(np.float32)
    r = (order.shape[1] - order) / order.shape[1]
    return np.column_stack([r[:, cols[c]].mean(axis=1) for c in COMPART]), 'rank'


def score_z():
    lg = np.log2(X / np.maximum(lib, 1)[:, None] * 1e6 + 1.0)
    zz = (lg - lg.mean(axis=0)) / (lg.std(axis=0) + 1e-6)
    return np.column_stack([zz[:, cols[c]].mean(axis=1) for c in COMPART]), 'gene_z'


rows = []
for name, fn in [('abs', score_abs), ('rank', score_rank), ('gene_z', score_z)]:
    sc, tag = fn()
    srt = np.sort(sc, axis=1)
    margin = srt[:, -1] - srt[:, -2]
    best = np.argmax(sc, axis=1)
    tab = pd.DataFrame({'sample': [smp_names[i] for i in smp], 'ct': [list(COMPART)[b] for b in best]})
    frac = tab.groupby('sample')['ct'].value_counts(normalize=True).unstack(fill_value=0)
    epi = frac.get('Epithelial', pd.Series(0, index=frac.index))
    pairs = {}
    for s in frac.index:
        if '_BCa' in s:
            pat = s.split('_')[0]
            nat = [x for x in frac.index if x.startswith(pat) and '_NAT' in x]
            if nat:
                pairs[pat] = (round(float(epi[s]), 3), round(float(epi[nat[0]]), 3))
    agree = int((np.array([v[0] > v[1] for v in pairs.values()])).sum())
    rows.append(dict(method=name, median_margin=round(float(np.median(margin)), 4),
                     ambiguous_share=round(float((margin < 0.15).mean()), 4),
                     paired_BCa_gt_NAT=f'{agree}/{len(pairs)}', pairs=pairs,
                     epi_frac={k: round(float(v), 3) for k, v in epi.items()}))
    print(json.dumps(rows[-1], ensure_ascii=False, indent=2), flush=True)

pd.DataFrame(rows).to_csv(ROOT / 'results/metrics/gse222315_annotation_diagnostic.csv', index=False,
                          encoding='utf-8-sig')
