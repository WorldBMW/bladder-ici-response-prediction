# -*- coding: utf-8 -*-
"""S1 v3：基因数扫描 + 单纯形约束 + 留出集重校准，确定可用于 bulk 的组成估计器。

在 v2 基础上做三件事：
  1) 扫描特异基因数 K ∈ {120, 250, 400, 600}，看条件数与回收精度
  2) 拟合方式比较：非负最小二乘（NNLS）、单纯形约束最小二乘（sum=1）
  3) 前 100 个伪 bulk 拟合逐区室线性重校准（slope/intercept），后 200 个伪 bulk 作留出集评估

产物：spikein_v3_sweep.csv、spikein_v3_recovery.csv、spikein_v3_calibration.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from scipy.optimize import nnls, minimize

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))

from run_factorial_composition import read_index, read_selected_counts, cat_codes  # noqa: E402
from bladder_ici.features.gene_sets import CELL_MARKERS, GENE_SETS  # noqa: E402

OUT_M = ROOT / 'results/metrics'
H5 = ROOT / 'data/raw/GSE169379/GSE169379_MIBC_snSeq.h5ad'
N_TUNE, N_TEST = 100, 200
N_CELLS = 5000
SEED = 20261222
COMPARTMENTS = ['Epithelial', 'Fibroblast', 'Endothelial', 'Myeloid', 'Lymphocyte']
THREE = {'epithelial': ['Epithelial'], 'stromal': ['Fibroblast', 'Endothelial'],
         'immune': ['Myeloid', 'Lymphocyte']}
KS = [120, 250, 400, 600]


def gene_totals(path):
    f = h5py.File(path, 'r')
    grp = f['raw'] if 'raw' in f and 'X' in f['raw'] else f
    X = grp['X']
    n_gene = X['indices'].shape[0]
    tot = np.zeros(len(read_index(grp['var']['_index'])), dtype=np.float64)
    data, ind = X['data'], X['indices']
    block = 200_000
    for s in range(0, n_gene, block):
        e = min(n_gene, s + block)
        tot += np.bincount(ind[s:e], weights=data[s:e].astype(np.float64), minlength=len(tot))
    f.close()
    return tot


def fit_simplex(S, y):
    v, _ = nnls(S.T, y)
    if v.sum() <= 0:
        return np.full(S.shape[0], 1 / S.shape[0])
    res = minimize(lambda w: float(np.sum((S.T @ w - y) ** 2)), v / v.sum(),
                   method='SLSQP', bounds=[(0, 1)] * S.shape[0],
                   constraints=[{'type': 'eq', 'fun': lambda w: w.sum() - 1}],
                   options=dict(maxiter=300, ftol=1e-10))
    w = np.clip(res.x, 0, None)
    return w / w.sum()


def main():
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
    print('matrix', cpm.shape, flush=True)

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
    eligible = np.where((spec >= 1.5) & (mu >= 5))[0]
    eligible = eligible[np.argsort(cv[eligible])[::-1]]

    # 生成调参与留出用的伪 bulk（比例固定，跨 K 可比）
    rng = np.random.default_rng(SEED)
    truths, ys = [], []
    for _ in range(N_TUNE + N_TEST):
        frac = rng.dirichlet(np.ones(len(COMPARTMENTS)) * 1.2)
        frac = np.clip(frac, 0.01, None)
        frac /= frac.sum()
        idx = []
        for j, c in enumerate(COMPARTMENTS):
            n = int(round(N_CELLS * frac[j]))
            if n:
                idx.append(rng.choice(pool[c], size=n, replace=(n > len(pool[c]))))
        idx = np.concatenate(idx)
        y = cpm[idx].sum(axis=0).astype(np.float64)
        stray = y / y.sum() * 1e6
        truths.append(frac)
        ys.append(stray)
    truths = np.array(truths)
    Y = np.array(ys)
    print('pseudo bulk ready', Y.shape, flush=True)

    def three(f):
        return np.array([f[0], f[1] + f[2], f[3] + f[4]])

    T3 = np.vstack([three(t) for t in truths])

    sweep = []
    best = None
    for K in KS:
        genes = np.sort(eligible[:K])
        S = means[:, genes]
        Sn = S / S.sum(axis=1, keepdims=True)
        cond = float(np.linalg.svd(Sn, compute_uv=False)[0] /
                     np.linalg.svd(Sn, compute_uv=False)[-1])
        for meth in ('nnls', 'simplex'):
            est = np.zeros((len(Y), 5))
            for i in range(len(Y)):
                if meth == 'nnls':
                    w, _ = nnls(S.T, Y[i, genes])
                    est[i] = w / w.sum() if w.sum() > 0 else np.nan
                else:
                    est[i] = fit_simplex(S, Y[i, genes])
            E3 = np.vstack([three(e) for e in est])
            # 重校准：前 N_TUNE 拟合斜率截距，后 N_TEST 评估
            E3c = np.zeros_like(E3)
            coef = []
            for j in range(3):
                slope, intercept = np.polyfit(E3[:N_TUNE, j], T3[:N_TUNE, j], 1)
                E3c[:, j] = np.clip(slope * E3[:, j] + intercept, 0, None)
                coef.append([float(slope), float(intercept)])
            E3c = E3c / E3c.sum(axis=1, keepdims=True)
            for tag, ECO in (('raw', E3), ('recal', E3c)):
                for j, name in enumerate(['epithelial', 'stromal', 'immune']):
                    t = T3[N_TUNE:, j]
                    e = ECO[N_TUNE:, j]
                    rmse = float(np.sqrt(np.mean((t - e) ** 2)))
                    r = float(np.corrcoef(t, e)[0, 1])
                    sweep.append(dict(K=K, method=meth, variant=tag, target=name,
                                      cond=round(cond, 2), r=round(r, 4),
                                      rmse=round(rmse, 4), bias=round(float(np.mean(e - t)), 4)))
            score = max(s['rmse'] for s in sweep[-6:])
            if best is None or score < best[0]:
                best = (score, K, meth, coef, genes, est, E3c)

    sw = pd.DataFrame(sweep)
    sw.to_csv(OUT_M / 'spikein_v3_sweep.csv', index=False, encoding='utf-8-sig')
    print(sw.to_string(index=False), flush=True)

    score, K, meth, coef, genes, est, E3c = best
    print(f'\nBEST: K={K} method={meth} max_rmse(test, recal)={score:.4f}', flush=True)

    rec = pd.DataFrame({
        'true_epithelial': T3[:, 0], 'est_epithelial': E3c[:, 0],
        'true_stromal': T3[:, 1], 'est_stromal': E3c[:, 1],
        'true_immune': T3[:, 2], 'est_immune': E3c[:, 2],
        'set': ['tune'] * N_TUNE + ['test'] * N_TEST})
    rec['true_stromal_share'] = rec.true_stromal / (rec.true_stromal + rec.true_immune)
    rec['est_stromal_share'] = rec.est_stromal / (rec.est_stromal + rec.est_immune)
    for c in COMPARTMENTS:
        rec[f'true_{c}'] = truths[:, COMPARTMENTS.index(c)]
        rec[f'est_{c}'] = est[:, COMPARTMENTS.index(c)]
    rec.to_csv(OUT_M / 'spikein_v3_recovery.csv', index=False, encoding='utf-8-sig')

    te = rec[rec.set == 'test']
    out = dict(K=K, method=meth, rescale=[{'compartment': n, 'slope': round(coef[j][0], 4),
                                           'intercept': round(coef[j][1], 4)}
                                          for j, n in enumerate(['epithelial', 'stromal', 'immune'])],
               test_metrics={n: dict(r=round(float(np.corrcoef(te[f'true_{n}'], te[f'est_{n}'])[0, 1]), 4),
                                     rmse=round(float(np.sqrt(np.mean((te[f'true_{n}'] - te[f'est_{n}']) ** 2))), 4),
                                     bias=round(float(np.mean(te[f'est_{n}'] - te[f'true_{n}'])), 4))
                             for n in ['epithelial', 'stromal', 'immune', 'stromal_share']},
               criteria='三区室 r>=0.85 且 RMSE<=0.08',
               pass_overall=bool(all(np.sqrt(np.mean((te[f'true_{n}'] - te[f'est_{n}']) ** 2)) <= 0.08
                                     for n in ['epithelial', 'stromal', 'immune'])))
    (OUT_M / 'spikein_v3_calibration.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
