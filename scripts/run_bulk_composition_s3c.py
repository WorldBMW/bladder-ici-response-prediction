# -*- coding: utf-8 -*-
"""S3c：用“面板内归一”（除以共享基因面板的总量）消除平台间的基因丰度差异。

思路：bulk RNA-seq 与 10x UMI 在基因层面的相对丰度不同（3' 偏倚、长度、捕获），
直接 CPM 会让上皮签名整体缩水。把签名、伪 bulk、bulk 三者都换算成
“该样本在面板基因上的份额”，线性混合关系仍然成立，平台的整体倍数被消掉。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import nnls
from sklearn.isotonic import IsotonicRegression

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))
from bladder_ici.features.gene_sets import CELL_MARKERS  # noqa: E402

OUT_M = ROOT / 'results/metrics'
CACHE = OUT_M / 's3_cache.npz'
BULK = ROOT / 'data/raw/IMvigor210/expression.csv'
N_TUNE = 100
COMPARTMENTS = ['Epithelial', 'Fibroblast', 'Endothelial', 'Myeloid', 'Lymphocyte']
PROXY1 = {'Epithelial': CELL_MARKERS['Epithelial_tumor'], 'Fibroblast': CELL_MARKERS['CAF'],
          'Endothelial': CELL_MARKERS['Endothelial'], 'Myeloid': CELL_MARKERS['Macrophage'],
          'Lymphocyte': CELL_MARKERS['T_cell']}

z = np.load(CACHE, allow_pickle=True)
sig_genes = [str(g) for g in z['genes']]
S = z['sig'].astype(np.float64)
P = z['pb_cpm'].astype(np.float64)
T5 = z['pb_truth']
T3 = np.column_stack([T5[:, 0], T5[:, 1] + T5[:, 2], T5[:, 3] + T5[:, 4]])

bulk = pd.read_csv(BULK, index_col=0)
bulk.index = bulk.index.astype(str).str.upper()
bulk = bulk.groupby(level=0).max()
shared = [g for g in sig_genes if g in bulk.index]
keep = [sig_genes.index(g) for g in shared]
B = bulk.loc[shared]
Bcpm = (B.div(B.sum(axis=0), axis=1) * 1e6).T.values
S, P = S[:, keep], P[:, keep]

print('panel share of bulk counts:', round(float(bulk.loc[shared].sum().sum() / bulk.sum().sum()), 4))
print('panel share of pseudo-bulk counts:', round(float(P.sum(axis=1).mean() / 1e6), 4))
print('panel share of signature rows:',
      [round(float(x), 3) for x in (S / S.sum() * 1e6).sum(axis=1) / 1e6])


def panel_norm(M):
    M = np.clip(M, 0, None)
    return M / np.maximum(M.sum(axis=1, keepdims=True), 1e-9) * 1e6


Sn, Pn, Bn = panel_norm(S), panel_norm(P), panel_norm(Bcpm)


def est(Sm, x):
    w, _ = nnls(Sm.T, x)
    return w / w.sum() if w.sum() > 0 else np.full(5, np.nan)


def pipeline(Sm, train_X, bulk_X, label):
    E5 = np.vstack([est(Sm, x) for x in train_X])
    E = np.column_stack([E5[:, 0], E5[:, 1] + E5[:, 2], E5[:, 3] + E5[:, 4]])
    E = E / E.sum(axis=1, keepdims=True)
    cal = {}
    for j, k in enumerate(['epithelial', 'stromal', 'immune']):
        iso = IsotonicRegression(y_min=0, y_max=1, increasing=True, out_of_bounds='clip')
        iso.fit(E[:N_TUNE, j], T3[:N_TUNE, j])
        cal[k] = iso
        E[:, j] = iso.predict(E[:, j])
    E = E / E.sum(axis=1, keepdims=True)
    met = {}
    for j, k in enumerate(['epithelial', 'stromal', 'immune']):
        t, e = T3[N_TUNE:, j], E[N_TUNE:, j]
        met[k] = dict(r=round(float(np.corrcoef(t, e)[0, 1]), 4),
                      rmse=round(float(np.sqrt(np.mean((t - e) ** 2))), 4))
    ts = T3[N_TUNE:, 1] / (T3[N_TUNE:, 1] + T3[N_TUNE:, 2])
    es = E[N_TUNE:, 1] / (E[N_TUNE:, 1] + E[N_TUNE:, 2])
    met['stromal_share'] = dict(r=round(float(np.corrcoef(ts, es)[0, 1]), 4),
                                rmse=round(float(np.sqrt(np.mean((ts - es) ** 2))), 4))

    E5b = np.vstack([est(Sm, x) for x in bulk_X])
    Eb = np.column_stack([E5b[:, 0], E5b[:, 1] + E5b[:, 2], E5b[:, 3] + E5b[:, 4]])
    Eb = Eb / Eb.sum(axis=1, keepdims=True)
    for j, k in enumerate(['epithelial', 'stromal', 'immune']):
        Eb[:, j] = cal[k].predict(Eb[:, j])
    Eb = Eb / Eb.sum(axis=1, keepdims=True)
    p = Eb[:, 0]
    ss = Eb[:, 1] / np.clip(Eb[:, 1] + Eb[:, 2], 1e-9, None)
    print(f'\n[{label}] holdout:', json.dumps(met, ensure_ascii=False))
    print(f'[{label}] bulk p: P1={np.percentile(p, 1):.3f} P25={np.percentile(p, 25):.3f} '
          f'median={np.median(p):.3f} P75={np.percentile(p, 75):.3f} P99={np.percentile(p, 99):.3f}')
    # 正交核对：面板内归一的 marker 代理
    lc = np.log2(Bn + 1.0)
    idx = {c: [shared.index(g) for g in PROXY1[c] if g in shared] for c in COMPARTMENTS}
    prox = np.vstack([[lc[i, idx[c]].mean() for c in COMPARTMENTS] for i in range(lc.shape[0])])
    prox = np.clip(prox, 0, None)
    prox = prox / prox.sum(axis=1, keepdims=True)
    r_p = float(np.corrcoef(p, prox[:, 0])[0, 1])
    r_ss = float(np.corrcoef(ss, prox[:, 1] / np.clip(prox[:, 1] + prox[:, 3] + prox[:, 4], 1e-9, None))[0, 1])
    print(f'[{label}] 与 marker 代理相关: p r={r_p:.3f}, 间质占比 r={r_ss:.3f}')
    return dict(met=met, p=p, ss=ss, E=Eb, proxy_r=dict(p=round(r_p, 3), share=round(r_ss, 3)))


out = {}
out['D_panel_norm'] = pipeline(Sn, Pn, Bn, 'D 面板内归一')

# E：面板内归一 + 上皮签名的额外校正（按签名/伪 bulk 的面板份额比缩放）
ratio = float((S.sum(axis=1) / S.sum(axis=1)).mean())
out['E_panel_norm_log'] = pipeline(np.log2(Sn + 1.0), np.log2(Pn + 1.0), np.log2(Bn + 1.0),
                                   'E 面板内归一+log')

best = 'D_panel_norm'
res = out[best]
df = pd.DataFrame({'patient_id': bulk.columns, 'p': res['p'], 'stromal': res['E'][:, 1],
                   'immune': res['E'][:, 2], 'stromal_share': res['ss']})
df.to_csv(OUT_M / 'bulk_composition_imvigor210_v2.csv', index=False, encoding='utf-8-sig')
meta = dict(panel='D_panel_norm', shared_genes=len(shared), n_bulk=int(len(df)),
            holdout=res['met'], proxy_r=res['proxy_r'],
            p_quantiles={str(k): round(float(v), 4) for k, v in
                         df.p.quantile([.1, .35, .5, .6, .85, .9]).items()},
            share_quantiles={str(k): round(float(v), 4) for k, v in
                             df.stromal_share.quantile([.1, .35, .5, .6, .85, .9]).items()})
(OUT_M / 'bulk_composition_v2_meta.json').write_text(
    json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(meta, ensure_ascii=False, indent=2))
