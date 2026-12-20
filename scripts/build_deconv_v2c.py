# -*- coding: utf-8 -*-
"""去卷积 v2c：simplex 约束 + 全局尺度参数。

诊断出的根因：v2a/v2b 的 NNLS 只有非负约束，没有任何「比例和为 1」约束，
于是单一谱（CAF，COL1A1 高）可以靠放大系数同时解释上皮基因，解退化。
v2c 改成：b ≈ s · A·w，其中 w 在 simplex 上（w≥0, Σw=1），s>0 吸收平台整体尺度差异。
"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from scipy.stats import spearmanr

OUT_M = ROOT / "results" / "metrics"
ref = pd.read_csv(OUT_M / 'deconv_v2_ref_cpm.csv', index_col=0)
bulk = pd.read_csv(ROOT / "data" / "raw" / "IMvigor210" / "expression.csv", index_col=0)
bulk.index = bulk.index.astype(str)
bulk.columns = [str(int(float(c))) for c in bulk.columns]
bulk = bulk.loc[:, ~bulk.columns.duplicated()].groupby(level=0).first()
bulk_cpm = bulk * (1e6 / bulk.sum(axis=0))

common = ref.index.intersection(bulk_cpm.index)
ref = ref.loc[common]
bulk_cpm = bulk_cpm.loc[common]
LINEAGES = list(ref.columns)
K = len(LINEAGES)

ok = (ref.max(axis=1) > 1.0) & (~ref.index.str.upper().str.startswith(('MT-', 'RPS', 'RPL', 'MALAT1', 'HB')))
cand = ref.index[ok]
cv = (ref.loc[cand].std(axis=1) / (ref.loc[cand].mean(axis=1) + 1e-6))
info = list(cv.sort_values(ascending=False).head(2000).index)
A = ref.loc[info].values
B = bulk_cpm.loc[info].values
An = np.linalg.norm(A, axis=0, keepdims=True) + 1e-12
print('ref', A.shape, 'bulk', B.shape)


def fit_simplex(A, b):
    K = A.shape[1]

    def unpack(p):
        z = p[:K]
        w = np.exp(z - z.max())
        w = w / w.sum()
        s = np.exp(p[K])
        return w, s

    def resid(p):
        w, s = unpack(p)
        return A @ w * s - b

    best = None
    for init in (np.zeros(K + 1),):
        res = least_squares(resid, init, method='trf', max_nfev=200,
                            bounds=(-8, np.log(1e4)))
        if best is None or res.cost < best.cost:
            best = res
    w, s = unpack(best.x)
    rn = np.linalg.norm(resid(best.x))
    return w, s, rn / (np.linalg.norm(b) + 1e-9)


rows = []
for si, s in enumerate(bulk_cpm.columns):
    w, sc, rel = fit_simplex(A, B[:, si])
    row = {'patient_id': s, 'scale': float(sc), 'rel_residual': float(rel)}
    for k, l in enumerate(LINEAGES):
        row[l + '_frac'] = float(w[k])
    rows.append(row)
fr = pd.DataFrame(rows)
fr.to_csv(OUT_M / 'deconv_v2c_fractions.csv', index=False)
cols = [l + '_frac' for l in LINEAGES]
print('\n=== v2c fractions ===')
print(fr[cols].describe().round(4).to_string())
print('零值样本:', {l: int((fr[l + '_frac'] < 1e-3).sum()) for l in LINEAGES})
print('rel_residual 中位 %.3f  scale 中位 %.2f' % (fr.rel_residual.median(), fr.scale.median()))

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
    gl2 = [g for g in gl if g in logcpm.index]
    sc = logcpm.loc[gl2].mean().values
    rho, p = spearmanr(fr[lin + '_frac'].values, sc)
    rows.append({'lineage': lin, 'markers': ','.join(gl2), 'spearman_rho': float(rho),
                 'p_value': float(p), 'frac_mean': float(fr[lin + '_frac'].mean())})
imm = fr[['Myeloid_frac', 'T_cell_frac', 'B_plasma_frac']].sum(axis=1).values
rho, p = spearmanr(imm, logcpm.loc['PTPRC'].values)
rows.append({'lineage': 'immune_all', 'markers': 'PTPRC', 'spearman_rho': float(rho),
             'p_value': float(p), 'frac_mean': float(imm.mean())})
mk = pd.DataFrame(rows)
print('\n=== marker 阳性对照（v2c） ===')
print(mk.round(4).to_string(index=False))
mk.to_csv(OUT_M / 'deconv_v2c_marker_correlation.csv', index=False)

print('\n=== 比例间 Spearman（v2c） ===')
print(fr[cols].corr(method='spearman').round(3).to_string())
print('\n上皮 vs CAF: rho=%.3f' % spearmanr(fr.Epithelial_tumor_frac, fr.Fibroblast_CAF_frac)[0])
