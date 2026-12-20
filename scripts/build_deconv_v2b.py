# -*- coding: utf-8 -*-
"""去卷积 v2b：MuSiC 式「基因层面缩放」后再 NNLS。

问题定位：v2a 直接用绝对 CPM 做 NNLS，CAF 占 91%。原因是 snRNA 参考谱与 bulk
在基因层面的绝对幅度不可比（bulk COL1A1 中位 5300 CPM），NNLS 退化为挑幅度最大的谱。
修正：把参考谱与 bulk 都除以「该基因在参考谱间的均值」，只保留相对富集模式。
"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from scipy.optimize import nnls
from scipy.stats import spearmanr

OUT_M = ROOT / "results" / "metrics"
REF_CSV = OUT_M / "deconv_v2_ref_cpm.csv"
BULK = ROOT / "data" / "raw" / "IMvigor210" / "expression.csv"

if not REF_CSV.exists():
    raise SystemExit('缺少参考谱缓存，请先运行 build_deconv_v2.py 并保存 ref_cpm')

ref = pd.read_csv(REF_CSV, index_col=0)
print('ref_cpm', ref.shape, list(ref.columns))
probe = ['EPCAM', 'KRT8', 'KRT19', 'UPK2', 'COL1A1', 'COL1A2', 'DCN', 'FAP',
         'PECAM1', 'VWF', 'CD68', 'CSF1R', 'CD3D', 'MS4A1', 'PTPRC']
probe = [g for g in probe if g in ref.index]
print('\n=== 参考谱 marker 均值 CPM ===')
print(ref.loc[probe].round(1).to_string())

bulk = pd.read_csv(BULK, index_col=0)
bulk.index = bulk.index.astype(str)
bulk.columns = [str(int(float(c))) for c in bulk.columns]
bulk = bulk.loc[:, ~bulk.columns.duplicated()].groupby(level=0).first()
bulk_cpm = bulk * (1e6 / bulk.sum(axis=0))
print('\nbulk', bulk_cpm.shape)

common = ref.index.intersection(bulk_cpm.index)
ref = ref.loc[common]
bulk_cpm = bulk_cpm.loc[common]
print('common genes', len(common))

# 基因层面几何均值（缩放因子）
gene_mean = ref.mean(axis=1).values.copy()
gene_mean[gene_mean <= 0] = 1e-6

ok = (ref.max(axis=1) > 1.0) & (~ref.index.str.upper().str.startswith(('MT-', 'RPS', 'RPL', 'MALAT1', 'HB')))
cand = ref.index[ok]
cv = (ref.loc[cand].std(axis=1) / (ref.loc[cand].mean(axis=1) + 1e-6))
info = list(cv.sort_values(ascending=False).head(2000).index)
gpos = {g: i for i, g in enumerate(ref.index)}
ipos = np.array([gpos[g] for g in info], dtype=np.int64)

R = ref.loc[info].values / gene_mean[ipos][:, None]
B = bulk_cpm.loc[info].values / gene_mean[ipos][:, None]
print('scaled ref range [%.3f, %.3f], bulk range [%.3f, %.3f]'
      % (R.min(), R.max(), B.min(), B.max()))

LINEAGES = list(ref.columns)


def run_nnls(A, Bm, lineages, tag):
    rows = []
    for si, s in enumerate(bulk_cpm.columns):
        b = Bm[:, si]
        coef, rn = nnls(A, b)
        ssum = coef.sum()
        frac = coef / ssum if ssum > 0 else coef
        row = {'patient_id': s, 'coef_sum': float(ssum),
               'rel_residual': float(rn / (np.linalg.norm(b) + 1e-9))}
        for k, l in enumerate(lineages):
            row[l + '_frac'] = float(frac[k])
        rows.append(row)
    fr = pd.DataFrame(rows)
    print('\n=== %s ===' % tag)
    cols = [l + '_frac' for l in lineages]
    print(fr[cols].describe().round(4).to_string())
    print('零值样本:', {l: int((fr[l + '_frac'] < 1e-6).sum()) for l in lineages})
    print('coef_sum 中位 %.3f  rel_residual 中位 %.3f'
          % (fr.coef_sum.median(), fr.rel_residual.median()))
    return fr


fr = run_nnls(R, B, LINEAGES, 'v2b 基因缩放 7 类')

# marker 阳性对照
logcpm = np.log2(bulk_cpm + 1)
MK = {'Epithelial_tumor': ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'CDH1'],
      'Urothelium_normal': ['UPK1A', 'UPK2', 'UPK3A', 'KRT20'],
      'Fibroblast_CAF': ['COL1A1', 'COL1A2', 'DCN', 'LUM', 'FAP', 'PDGFRB'],
      'Endothelial': ['PECAM1', 'VWF', 'CDH5', 'ENG'],
      'Myeloid': ['CD68', 'CSF1R', 'AIF1', 'LYZ', 'ITGAM'],
      'T_cell': ['CD3D', 'CD3E', 'CD2', 'CD8A'],
      'B_plasma': ['MS4A1', 'CD79A', 'MZB1']}
rows = []
for lin, gl in MK.items():
    if lin not in LINEAGES:
        continue
    gl2 = [g for g in gl if g in logcpm.index]
    sc = logcpm.loc[gl2].mean().values
    rho, p = spearmanr(fr[lin + '_frac'].values, sc)
    rows.append({'lineage': lin, 'markers': ','.join(gl2), 'spearman_rho': float(rho),
                 'p_value': float(p), 'frac_mean': float(fr[lin + '_frac'].mean())})
imm = fr[[l + '_frac' for l in ['Myeloid', 'T_cell', 'B_plasma']]].sum(axis=1).values
if 'PTPRC' in logcpm.index:
    rho, p = spearmanr(imm, logcpm.loc['PTPRC'].values)
    rows.append({'lineage': 'immune_all', 'markers': 'PTPRC', 'spearman_rho': float(rho),
                 'p_value': float(p), 'frac_mean': float(np.mean(imm))})
mk = pd.DataFrame(rows)
print('\n=== marker 阳性对照（v2b） ===')
print(mk.round(4).to_string(index=False))
mk.to_csv(OUT_M / 'deconv_v2b_marker_correlation.csv', index=False)
fr.to_csv(OUT_M / 'deconv_v2b_fractions.csv', index=False)

print('\n=== 比例间 Spearman（v2b） ===')
print(fr[[l + '_frac' for l in LINEAGES]].corr(method='spearman').round(3).to_string())
