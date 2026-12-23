# -*- coding: utf-8 -*-
"""S3：把组成估计器搬到 IMvigor210 bulk 上（跨平台）。

跨平台的做法（CIBERSORT 式）：
  1) 统一到同一分位参考：以 bulk 样本的 log2CPM 基因分布均值为参考 R
  2) 签名矩阵、训练伪 bulk、目标 bulk 三者都做同一个 rank → R 的单调映射
  3) 在映射后的空间里跑 NNLS，再用保序回归校准
  4) 全部精度都在未参与拟合的留出伪 bulk 上评估

另外用不依赖签名矩阵的 marker 面板代理做正交核对。

产物：bulk_composition_imvigor210.csv / bulk_composition_meta.json / 图
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from scipy.optimize import nnls
from sklearn.isotonic import IsotonicRegression

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))

from run_factorial_composition import read_index, read_selected_counts, cat_codes  # noqa: E402
from bladder_ici.features.gene_sets import CELL_MARKERS, GENE_SETS  # noqa: E402

OUT_M = ROOT / 'results/metrics'
H5 = ROOT / 'data/raw/GSE169379/GSE169379_MIBC_snSeq.h5ad'
BULK = ROOT / 'data/raw/IMvigor210/expression.csv'
K_GENES = 400
N_TUNE, N_TEST = 100, 200
N_CELLS = 5000
SEED = 20261222
COMPARTMENTS = ['Epithelial', 'Fibroblast', 'Endothelial', 'Myeloid', 'Lymphocyte']
THREE = {'epithelial': [0], 'stromal': [1, 2], 'immune': [3, 4]}
PROXY1 = {'Epithelial': CELL_MARKERS['Epithelial_tumor'], 'Fibroblast': CELL_MARKERS['CAF'],
          'Endothelial': CELL_MARKERS['Endothelial'], 'Myeloid': CELL_MARKERS['Macrophage'],
          'Lymphocyte': CELL_MARKERS['T_cell']}


def gene_totals(path):
    f = h5py.File(path, 'r')
    grp = f['raw'] if 'raw' in f and 'X' in f['raw'] else f
    X = grp['X']
    n = X['indices'].shape[0]
    tot = np.zeros(len(read_index(grp['var']['_index'])), dtype=np.float64)
    data, ind = X['data'], X['indices']
    for s in range(0, n, 200_000):
        e = min(n, s + 200_000)
        tot += np.bincount(ind[s:e], weights=data[s:e].astype(np.float64), minlength=len(tot))
    f.close()
    return tot


def qmap(vec, ref):
    """把 vec 的每个值替换为 ref 中同一分位的值（长度相同的 rank 映射）。"""
    order = np.argsort(vec, kind='stable')
    out = np.empty_like(vec, dtype=np.float64)
    qs = ref[np.linspace(0, len(ref) - 1, len(vec)).astype(int)]
    out[order] = qs
    return out


def main():
    # ---------- 单细胞侧：签名矩阵与训练伪 bulk
    with h5py.File(H5, 'r') as f:
        ct, ct_names = cat_codes(f, 'celltype')
        pat, _ = cat_codes(f, 'Patient')
        genes_all = read_index(f['var']['_index'])
    marker_genes = {g for gs in GENE_SETS.values() for g in gs}
    for v in CELL_MARKERS.values():
        marker_genes |= set(v)
    tot = gene_totals(H5)
    order = np.argsort(tot)[::-1]
    panel = sorted(set([genes_all[i] for i in order[:1500]]) |
                   {g for g in marker_genes if g in set(genes_all)})
    M, lib, sel = read_selected_counts(H5, panel)
    cpm = ((M / np.maximum(lib, 1)[:, None]) * 1e6).astype(np.float32)
    del M

    uniq = np.array(sorted(set(pat.tolist())))
    sig_pat = set(uniq[::2].tolist())
    sig_mask = np.isin(pat, list(sig_pat))
    sim_mask = ~sig_mask
    idx_sig, pool = {}, {}
    for c in COMPARTMENTS:
        i = ct_names.index(c)
        idx_sig[c] = np.where(sig_mask & (ct == i))[0]
        pool[c] = np.where(sim_mask & (ct == i))[0]
    means = np.vstack([cpm[idx_sig[c]].mean(axis=0) for c in COMPARTMENTS]).astype(np.float64)
    mu = means.mean(axis=0) + 1e-9
    cv = means.std(axis=0) / mu
    srt = np.sort(means, axis=0)
    spec = (srt[-1] + 1.0) / (srt[-2] + 1.0)
    elig = np.where((spec >= 1.5) & (mu >= 5))[0]
    elig = elig[np.argsort(cv[elig])[::-1]][:K_GENES]
    sig_genes = [sel[i] for i in np.sort(elig)]

    # ---------- bulk 侧
    bulk = pd.read_csv(BULK, index_col=0)
    bulk.index = bulk.index.astype(str).str.upper()
    bulk = bulk.groupby(level=0).max()
    shared = [g for g in sig_genes if g in bulk.index]
    print(f'signature genes={len(sig_genes)}, shared with bulk={len(shared)}', flush=True)
    B = bulk.loc[shared]
    bcpm = B.div(B.sum(axis=0), axis=1) * 1e6
    blog = np.log2(bcpm + 1.0)
    ref = np.sort(blog.mean(axis=1).values)
    Bm = np.vstack([qmap(blog.iloc[:, i].values, ref)
                    for i in range(blog.shape[1])])  # samples x genes

    # ---------- 训练伪 bulk（同样只保留共享基因）
    pos = [sel.index(g) for g in shared]
    cells_cpm = cpm[:, pos].astype(np.float64)
    cells_cpm = cells_cpm / np.maximum(cells_cpm.sum(axis=1, keepdims=True), 1e-9) * 1e6
    rng = np.random.default_rng(SEED)
    truths, plog = [], []
    n_sim = N_TUNE + N_TEST
    for _ in range(n_sim):
        frac = rng.dirichlet(np.ones(5) * 1.2)
        frac = np.clip(frac, 0.01, None)
        frac /= frac.sum()
        idx = []
        for j in range(5):
            n = int(round(N_CELLS * frac[j]))
            if n:
                idx.append(rng.choice(pool[COMPARTMENTS[j]], size=n,
                                      replace=(n > len(pool[COMPARTMENTS[j]]))))
        idx = np.concatenate(idx)
        y = cells_cpm[idx].sum(axis=0)
        y = y / y.sum() * 1e6
        truths.append(frac)
        plog.append(np.log2(y + 1.0))
    P = np.vstack(plog)  # sims x genes
    Pm = np.vstack([qmap(p, ref) for p in P])

    # 签名矩阵：同理映射到同一分位空间
    means_shared = np.vstack([cpm[idx_sig[c]][:, pos].mean(axis=0) for c in COMPARTMENTS]).astype(np.float64)
    means_shared = means_shared / means_shared.sum(axis=1, keepdims=True) * 1e6
    Sm = np.vstack([qmap(np.log2(m + 1.0), ref) for m in means_shared])

    def est_frac(x):
        w, _ = nnls(Sm.T, x)
        return w / w.sum() if w.sum() > 0 else np.full(5, np.nan)

    T = np.vstack([np.array([t[0], t[1] + t[2], t[3] + t[4]]) for t in truths])
    E = np.vstack([np.array([e[0], e[1] + e[2], e[3] + e[4]]) for e in (est_frac(x) for x in Pm)])
    E = E / E.sum(axis=1, keepdims=True)

    cal = {}
    for j, name in enumerate(['epithelial', 'stromal', 'immune']):
        iso = IsotonicRegression(y_min=0, y_max=1, increasing=True, out_of_bounds='clip')
        iso.fit(E[:N_TUNE, j], T[:N_TUNE, j])
        cal[name] = iso
        E[:, j] = iso.predict(E[:, j])
    E = E / E.sum(axis=1, keepdims=True)

    met = {}
    for j, name in enumerate(['epithelial', 'stromal', 'immune']):
        t, e = T[N_TUNE:, j], E[N_TUNE:, j]
        met[name] = dict(r=round(float(np.corrcoef(t, e)[0, 1]), 4),
                         rmse=round(float(np.sqrt(np.mean((t - e) ** 2))), 4),
                         bias=round(float(np.mean(e - t)), 4))
    ts = T[N_TUNE:, 1] / (T[N_TUNE:, 1] + T[N_TUNE:, 2])
    es = E[N_TUNE:, 1] / (E[N_TUNE:, 1] + E[N_TUNE:, 2])
    met['stromal_share'] = dict(r=round(float(np.corrcoef(ts, es)[0, 1]), 4),
                                rmse=round(float(np.sqrt(np.mean((ts - es) ** 2))), 4),
                                bias=round(float(np.mean(es - ts)), 4))
    print(json.dumps(met, ensure_ascii=False, indent=2), flush=True)

    # ---------- 应用到 IMvigor210
    rows = []
    for i, pid in enumerate(bulk.columns):
        x = Bm[i]
        e = est_frac(x)[:]
        e = np.array([cal[k].predict([v])[0] for k, v in
                      zip(['epithelial', 'stromal', 'immune'],
                          [e[0], e[1] + e[2], e[3] + e[4]])])
        e = e / max(e.sum(), 1e-9)
        lc = x
        proxy = np.array([np.mean([lc[shared.index(g)] for g in PROXY1[c] if g in shared])
                          for c in COMPARTMENTS])
        proxy = np.clip(proxy, 0, None)
        proxy = proxy / proxy.sum()
        rows.append(dict(patient_id=pid, p=e[0], stromal=e[1], immune=e[2],
                         stromal_share=e[1] / max(e[1] + e[2], 1e-9),
                         proxy_p=proxy[0],
                         proxy_stromal_share=proxy[1] / max(proxy[1] + proxy[3] + proxy[4], 1e-9)))
    bdf = pd.DataFrame(rows)
    bdf.to_csv(OUT_M / 'bulk_composition_imvigor210.csv', index=False, encoding='utf-8-sig')

    q = {c: {k: round(float(v), 4) for k, v in
             bdf[c].quantile([.1, .25, .35, .5, .6, .75, .85, .9]).items()}
         for c in ('p', 'stromal_share')}
    r_p = float(np.corrcoef(bdf.p, bdf.proxy_p)[0, 1])
    r_s = float(np.corrcoef(bdf.stromal_share, bdf.proxy_stromal_share)[0, 1])
    meta = dict(n_bulk=int(len(bdf)), shared_genes=len(shared), K=K_GENES,
                holdout_metrics=met, bulk_quantiles=q,
                agreement_with_marker_proxy=dict(p=round(r_p, 4), stromal_share=round(r_s, 4)),
                pass_overall=bool(all(met[k]['rmse'] <= 0.08 and met[k]['r'] >= 0.85
                                      for k in ('epithelial', 'stromal', 'immune'))))
    (OUT_M / 'bulk_composition_meta.json').write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
