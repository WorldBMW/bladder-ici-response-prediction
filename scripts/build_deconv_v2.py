# -*- coding: utf-8 -*-
"""去卷积 v2：用 GSE169379（含 CAF / 内皮 / 免疫细分，12+ 亚型）作参考谱，
在线性 CPM 空间做 NNLS，6 类谱系，并做 marker 阳性对照。

相对 v1 的三处修正：
  1. 参考谱从 3 类扩到 6 类（补上 CAF、Endothelial，并拆分免疫）
  2. 在线性 CPM 空间拟合（v1 对 log2(CPM+1) 做 NNLS，破坏可加性）
  3. 输出 marker 阳性对照（EPCAM/KRT8、PECAM1/VWF、COL1A1/DCN、PTPRC、CD3D、CD68）
"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))

import h5py
import numpy as np
import pandas as pd
from scipy.optimize import nnls
from scipy.stats import spearmanr

OUT_M = ROOT / "results" / "metrics"
OUT_M.mkdir(parents=True, exist_ok=True)

SC = ROOT / "data" / "raw" / "GSE169379" / "GSE169379_MIBC_snSeq.h5ad"
BULK = ROOT / "data" / "raw" / "IMvigor210" / "expression.csv"

# ---- 亚型 → 6 类谱系 ----
LINEAGE_OF_SUBTYPE = {
    'CDH12_Epithelial': 'Epithelial_tumor',
    'KRT13_Epithelial': 'Epithelial_tumor',
    'KRT6A_Epithelial': 'Epithelial_tumor',
    'Cycling_Epithelial': 'Epithelial_tumor',
    'UPK_Epithelial': 'Urothelium_normal',
    'ACTA2_Fibroblast': 'Fibroblast_CAF',
    'FAP_Fibroblast': 'Fibroblast_CAF',
    'PDGFRB_Fibroblast': 'Fibroblast_CAF',
    'PDPN_Fibroblast': 'Fibroblast_CAF',
    'Endothelial': 'Endothelial',
    'Inflam_Macrophage': 'Myeloid',
    'MHCII_Macrophage': 'Myeloid',
    'Dendritic_cell': 'Myeloid',
    'CD8T': 'T_cell',
    'Naive_Tcell': 'T_cell',
    'Treg': 'T_cell',
    'CD20_Bcell': 'B_plasma',
    'Plasma_Bcell': 'B_plasma',
}
LINEAGES = ['Epithelial_tumor', 'Urothelium_normal', 'Fibroblast_CAF',
            'Endothelial', 'Myeloid', 'T_cell', 'B_plasma']
MIN_CELLS = 100
EXCLUDE_PREFIX = ('MT-', 'RPS', 'RPL', 'MALAT1', 'HB')

# ================= 参考谱 =================
f = h5py.File(SC, 'r')
indptr = f['X/indptr'][:].astype(np.int64)
n_obs = len(indptr) - 1
genes = np.array([g.decode() if isinstance(g, bytes) else str(g) for g in f['var/_index'][:]])
G = len(genes)

sub_cats = [c.decode() if isinstance(c, bytes) else str(c) for c in f['obs/__categories/subtype'][:]]
sub_codes = f['obs/subtype'][:].astype(np.int32)
sub_names = np.array(sub_cats)[sub_codes]
print('cells=%d genes=%d' % (n_obs, G))
print('subtype counts:', pd.Series(sub_names).value_counts().to_dict())

lin_names = np.array([LINEAGE_OF_SUBTYPE.get(s, 'DROP') for s in sub_names])
keep_mask = lin_names != 'DROP'
lin_names = lin_names[keep_mask]
print('kept cells=%d  dropped=%d' % (keep_mask.sum(), (~keep_mask).sum()))
lin_index = {l: i for i, l in enumerate(LINEAGES)}
row_cls_all = np.full(n_obs, -1, dtype=np.int8)
row_cls_all[keep_mask] = np.array([lin_index[l] for l in lin_names], dtype=np.int8)

# 每细胞 libsize（全部基因 counts 求和）
totals = np.zeros(n_obs, dtype=np.float64)
CH = 3000
for i in range(0, n_obs, CH):
    j = min(n_obs, i + CH)
    d = f['X/data'][indptr[i]:indptr[j]].astype(np.float64)
    offs = indptr[i:j + 1] - indptr[i]
    totals[i:j] = np.add.reduceat(d, offs[:-1]) if len(d) else 0.0
print('libsize median=%.1f' % np.median(totals))

K = len(LINEAGES)
acc = np.zeros((G, K), dtype=np.float64)
ncell = np.zeros(K, dtype=np.int64)
for i in range(0, n_obs, CH):
    j = min(n_obs, i + CH)
    s, e = indptr[i], indptr[j]
    d = f['X/data'][s:e].astype(np.float64)
    idx = f['X/indices'][s:e].astype(np.int64)
    offs = indptr[i:j + 1] - s
    nnz_row = np.diff(offs)
    inv = 1e6 / np.maximum(totals[i:j], 1.0)
    w = d * np.repeat(inv, nnz_row)
    rc = row_cls_all[i:j]
    w_cls = np.repeat(rc, nnz_row)
    for k in range(K):
        m = w_cls == k
        if not m.any():
            continue
        acc[:, k] += np.bincount(idx[m], weights=w[m], minlength=G)
        ncell[k] += int((rc == k).sum())
    del d, idx, w, w_cls, m
f.close()

print('cells per lineage:', dict(zip(LINEAGES, ncell.tolist())))
valid = [l for k, l in enumerate(LINEAGES) if ncell[k] >= MIN_CELLS]
keep_k = [k for k, l in enumerate(LINEAGES) if ncell[k] >= MIN_CELLS]
LINEAGES = [LINEAGES[k] for k in keep_k]
ref_cpm = pd.DataFrame(acc[:, keep_k] / ncell[keep_k][None, :], index=genes, columns=LINEAGES)
ref_cpm.to_csv(OUT_M / 'deconv_v2_ref_cpm.csv')
print('ref_cpm shape', ref_cpm.shape)

# ================= bulk =================
bulk = pd.read_csv(BULK, index_col=0)
bulk.index = bulk.index.astype(str)
bulk.columns = [str(int(float(c))) for c in bulk.columns]
dup = bulk.columns.duplicated()
if dup.any():
    print('dup cols removed:', bulk.columns[dup].tolist())
    bulk = bulk.loc[:, ~dup]
bulk = bulk.groupby(level=0).first()
print('bulk shape', bulk.shape)
bulk_tot = bulk.sum(axis=0).values.astype(np.float64)
bulk_cpm = pd.DataFrame(bulk.values * (1e6 / np.maximum(bulk_tot, 1.0)[None, :]),
                        index=bulk.index, columns=bulk.columns)

# ================= 基因筛选 =================
common = ref_cpm.index.intersection(bulk_cpm.index)
ref_cpm = ref_cpm.loc[common]
bulk_cpm = bulk_cpm.loc[common]
print('common genes', len(common))

ok = (ref_cpm.max(axis=1) > 1.0) & (~ref_cpm.index.str.upper().str.startswith(EXCLUDE_PREFIX))
cand = ref_cpm.index[ok]
cv = (ref_cpm.loc[cand].std(axis=1) / (ref_cpm.loc[cand].mean(axis=1) + 1e-6))
info = list(cv.sort_values(ascending=False).head(2000).index)
print('informative genes', len(info))

A = ref_cpm.loc[info].values          # G x K
B = bulk_cpm.loc[info].values          # G x n_samples

# ================= NNLS =================
rows = []
resid = []
for si, s in enumerate(bulk_cpm.columns):
    b = B[:, si]
    coef, rnorm = nnls(A, b)
    ssum = coef.sum()
    frac = coef / ssum if ssum > 0 else coef
    rel_resid = rnorm / (np.linalg.norm(b) + 1e-9)
    row = {'patient_id': s, 'coef_sum': float(ssum), 'rel_residual': float(rel_resid)}
    for k, l in enumerate(LINEAGES):
        row[l + '_frac'] = float(frac[k])
    rows.append(row)
    resid.append(rel_resid)
fr = pd.DataFrame(rows)
fr.to_csv(OUT_M / 'deconv_v2_fractions.csv', index=False)
print('\n=== fractions ===')
print(fr[[l + '_frac' for l in LINEAGES]].describe().round(4).to_string())
print('zero-frac samples per lineage:', {l: int((fr[l + '_frac'] < 1e-6).sum()) for l in LINEAGES})
print('coef_sum median %.3f  rel_residual median %.3f'
      % (fr.coef_sum.median(), fr.rel_residual.median()))

# ================= marker 阳性对照 =================
MARKERS = {
    'Epithelial_tumor': ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'CDH1'],
    'Urothelium_normal': ['UPK1A', 'UPK2', 'UPK3A', 'KRT13', 'KRT20'],
    'Fibroblast_CAF': ['COL1A1', 'COL1A2', 'DCN', 'LUM', 'FAP', 'PDGFRB'],
    'Endothelial': ['PECAM1', 'VWF', 'CDH5', 'ENG'],
    'Myeloid': ['CD68', 'CSF1R', 'AIF1', 'LYZ', 'ITGAM'],
    'T_cell': ['CD3D', 'CD3E', 'CD2', 'CD8A'],
    'B_plasma': ['MS4A1', 'CD79A', 'MZB1', 'IGHG1'],
    'immune_all': ['PTPRC'],
}
# marker 分：bulk log2(CPM+1) 的基因均值
logcpm = np.log2(bulk_cpm + 1.0)
mrows = []
for lin, gl in MARKERS.items():
    gl2 = [g for g in gl if g in logcpm.index]
    if not gl2:
        continue
    score = logcpm.loc[gl2].mean(axis=0)
    if lin == 'immune_all':
        fracvec = fr[[l + '_frac' for l in ['Myeloid', 'T_cell', 'B_plasma']]].sum(axis=1).values
        target = 'Myeloid+T_cell+B_plasma'
    elif lin in LINEAGES:
        fracvec = fr[lin + '_frac'].values
        target = lin + '_frac'
    else:
        continue
    rho, p = spearmanr(fracvec, score.values)
    mrows.append({'lineage': lin, 'target': target, 'markers': ','.join(gl2),
                  'spearman_rho': float(rho), 'p_value': float(p), 'n': len(fracvec)})
mk = pd.DataFrame(mrows)
mk.to_csv(OUT_M / 'deconv_v2_marker_correlation.csv', index=False)
print('\n=== marker 阳性对照 ===')
print(mk[['lineage', 'markers', 'spearman_rho', 'p_value']].round(4).to_string(index=False))

# 参考谱准确性：参考谱自身 marker 是否在该类最高
print('\n=== 参考谱 marker CPM（验证参考谱本身合理） ===')
for lin, gl in MARKERS.items():
    gl2 = [g for g in gl if g in ref_cpm.index]
    if not gl2:
        continue
    sub = ref_cpm.loc[gl2]
    top = sub.idxmax(axis=0)
    print('  %-18s markers=%s -> 各 marker 最高类: %s' %
          (lin, gl2, sorted(set(top.tolist()))))

# marker 与上皮的混杂检查（v1 的问题：fibroblast 与上皮 rho=0.705）
print('\n=== 比例间相关（成分数据，看是否仍有反常） ===')
cc = fr[[l + '_frac' for l in LINEAGES]].corr(method='spearman').round(3)
print(cc.to_string())
print('\nDONE')
