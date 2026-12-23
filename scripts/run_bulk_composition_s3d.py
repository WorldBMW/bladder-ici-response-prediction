# -*- coding: utf-8 -*-
"""S3d：修正基因选择（按特异度排序 + 中等表达量门槛），重建签名后重估 bulk 组成。

上一版用 CV 降序挑基因，等于挑噪声；改成：
  spec = max/次大 平均 CPM，要求 spec ≥ 2.0 且 平均 CPM ≥ 20（bulk 可定量区间），
  按 spec 降序取前 300 个。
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
CACHE = OUT_M / 's3d_cache.npz'
H5 = ROOT / 'data/raw/GSE169379/GSE169379_MIBC_snSeq.h5ad'
BULK = ROOT / 'data/raw/IMvigor210/expression.csv'
K = 300
N_TUNE, N_TEST = 100, 200
N_CELLS = 5000
SEED = 20261222
COMPARTMENTS = ['Epithelial', 'Fibroblast', 'Endothelial', 'Myeloid', 'Lymphocyte']
PROXY1 = {'Epithelial': ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'KRT13', 'KRT17', 'KRT20'],
          'Fibroblast': ['COL1A1', 'COL1A2', 'COL3A1', 'FAP', 'ACTA2', 'PDGFRB', 'POSTN'],
          'Endothelial': ['PECAM1', 'VWF', 'CDH5', 'CLDN5', 'FLT1'],
          'Myeloid': ['CD68', 'CD163', 'C1QA', 'CSF1R', 'ITGAM'],
          'Lymphocyte': ['PTPRC', 'CD3D', 'CD3E', 'CD8A', 'CD2', 'IL7R']}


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


def build():
    with h5py.File(H5, 'r') as f:
        ct, ct_names = cat_codes(f, 'celltype')
        pat, _ = cat_codes(f, 'Patient')
        genes_all = read_index(f['var']['_index'])
    mg = {g for gs in GENE_SETS.values() for g in gs}
    for v in CELL_MARKERS.values():
        mg |= set(v)
    tot = gene_totals(H5)
    order = np.argsort(tot)[::-1]
    panel = sorted(set([genes_all[i] for i in order[:2500]]) |
                   {g for g in mg if g in set(genes_all)})
    M, lib, sel = read_selected_counts(H5, panel)
    cpm = ((M / np.maximum(lib, 1)[:, None]) * 1e6).astype(np.float64)
    del M

    uniq = np.array(sorted(set(pat.tolist())))
    sig_pat = set(uniq[::2].tolist())
    sig_mask = np.isin(pat, list(sig_pat))
    sim_mask = ~sig_mask
    idx_sig, pool = {}, {}
    for c in COMPARTMENTS:
        i = ct_names.index(c)
        idx_sig[c] = sig_mask & (ct == i)
        pool[c] = np.where(sim_mask & (ct == i))[0]
    means = np.vstack([cpm[idx_sig[c]].mean(axis=0) for c in COMPARTMENTS])
    mu = means.mean(axis=0) + 1e-9
    srt = np.sort(means, axis=0)
    spec = (srt[-1] + 1.0) / (srt[-2] + 1.0)
    elig = np.where((spec >= 2.0) & (mu >= 20))[0]
    elig = elig[np.argsort(spec[elig])[::-1]][:K]
    print(f'eligible={len(elig)} (spec>=2, mean>=20)', flush=True)

    rng = np.random.default_rng(SEED)
    sims = []
    for _ in range(N_TUNE + N_TEST):
        frac = rng.dirichlet(np.ones(5) * 1.2)
        frac = np.clip(frac, 0.01, None)
        frac /= frac.sum()
        idx = []
        for j, c in enumerate(COMPARTMENTS):
            n = int(round(N_CELLS * frac[j]))
            if n:
                idx.append(rng.choice(pool[c], size=n, replace=(n > len(pool[c]))))
        idx = np.concatenate(idx)
        y = cpm[idx].sum(axis=0)
        y = y / y.sum() * 1e6
        sims.append(np.hstack([frac, y]))
    sims = np.vstack(sims)
    np.savez_compressed(CACHE, genes=np.array([sel[i] for i in elig]),
                        sig=means[:, elig], pb_truth=sims[:, :5], pb_cpm=sims[:, 5:][:, elig])


def main():
    if not CACHE.exists():
        build()
    z = np.load(CACHE, allow_pickle=True)
    genes = [str(g) for g in z['genes']]
    S = z['sig'].astype(np.float64)
    P = z['pb_cpm'].astype(np.float64)
    T5 = z['pb_truth']
    T3 = np.column_stack([T5[:, 0], T5[:, 1] + T5[:, 2], T5[:, 3] + T5[:, 4]])

    bulk = pd.read_csv(BULK, index_col=0)
    bulk.index = bulk.index.astype(str).str.upper()
    bulk = bulk.groupby(level=0).max()
    shared = [g for g in genes if g in bulk.index]
    keep = [genes.index(g) for g in shared]
    S, P = S[:, keep], P[:, keep]
    B = bulk.loc[shared]
    Bcpm = (B.div(B.sum(axis=0), axis=1) * 1e6).T.values
    print(f'signature genes {len(genes)}, shared {len(shared)}, '
          f'panel share of bulk counts {bulk.loc[shared].sum().sum() / bulk.sum().sum():.3f}', flush=True)

    variants = {
        'raw_cpm': (S, P, Bcpm),
        'panel_norm': (S / S.sum(1, keepdims=True) * 1e6,
                       P / P.sum(1, keepdims=True) * 1e6,
                       Bcpm / Bcpm.sum(1, keepdims=True) * 1e6),
    }
    idx = {c: [shared.index(g) for g in PROXY1[c] if g in shared] for c in COMPARTMENTS}

    rows, keeps = [], {}
    for name, (Sv, Pv, Bv) in variants.items():
        def est(x):
            w, _ = nnls(np.clip(Sv, 0, None).T, np.clip(x, 0, None))
            return w / w.sum() if w.sum() > 0 else np.full(5, np.nan)

        E5 = np.vstack([est(x) for x in Pv])
        E = np.column_stack([E5[:, 0], E5[:, 1] + E5[:, 2], E5[:, 3] + E5[:, 4]])
        E = E / E.sum(1, keepdims=True)
        cal = {}
        for j, k in enumerate(['epithelial', 'stromal', 'immune']):
            iso = IsotonicRegression(y_min=0, y_max=1, increasing=True, out_of_bounds='clip')
            iso.fit(E[:N_TUNE, j], T3[:N_TUNE, j])
            cal[k] = iso
            E[:, j] = iso.predict(E[:, j])
        E = E / E.sum(1, keepdims=True)
        met = {}
        for j, k in enumerate(['epithelial', 'stromal', 'immune']):
            t, e = T3[N_TUNE:, j], E[N_TUNE:, j]
            met[k] = dict(r=round(float(np.corrcoef(t, e)[0, 1]), 4),
                          rmse=round(float(np.sqrt(np.mean((t - e) ** 2))), 4))

        E5b = np.vstack([est(x) for x in Bv])
        Eb = np.column_stack([E5b[:, 0], E5b[:, 1] + E5b[:, 2], E5b[:, 3] + E5b[:, 4]])
        Eb = Eb / Eb.sum(1, keepdims=True)
        for j, k in enumerate(['epithelial', 'stromal', 'immune']):
            Eb[:, j] = cal[k].predict(Eb[:, j])
        Eb = Eb / Eb.sum(1, keepdims=True)
        p, ss = Eb[:, 0], Eb[:, 1] / np.clip(Eb[:, 1] + Eb[:, 2], 1e-9, None)

        lc = np.log2(np.clip(Bv, 0, None) + 1.0)
        prox = np.vstack([[lc[i, idx[c]].mean() for c in COMPARTMENTS] for i in range(lc.shape[0])])
        prox = np.clip(prox, 0, None)
        prox = prox / prox.sum(1, keepdims=True)
        r_p = float(np.corrcoef(p, prox[:, 0])[0, 1])
        r_ss = float(np.corrcoef(ss, prox[:, 1] / np.clip(prox[:, 1] + prox[:, 3] + prox[:, 4], 1e-9, None))[0, 1])

        rows.append(dict(variant=name, epi_r=met['epithelial']['r'], epi_rmse=met['epithelial']['rmse'],
                         str_r=met['stromal']['r'], str_rmse=met['stromal']['rmse'],
                         imm_r=met['immune']['r'], imm_rmse=met['immune']['rmse'],
                         p_p1=round(float(np.percentile(p, 1)), 3), p_med=round(float(np.median(p)), 3),
                         p_p99=round(float(np.percentile(p, 99)), 3),
                         p_iqr=round(float(np.percentile(p, 75) - np.percentile(p, 25)), 3),
                         proxy_r_p=round(r_p, 3), proxy_r_share=round(r_ss, 3)))
        keeps[name] = dict(p=p, ss=ss, E=Eb)
        print(f'[{name}] {json.dumps(met, ensure_ascii=False)}', flush=True)
        print(f'[{name}] bulk p median={np.median(p):.3f} IQR={np.percentile(p, 75) - np.percentile(p, 25):.3f} '
              f'proxy r(p)={r_p:.3f} r(share)={r_ss:.3f}', flush=True)

    tab = pd.DataFrame(rows)
    tab.to_csv(OUT_M / 's3d_variant_comparison.csv', index=False, encoding='utf-8-sig')
    print(tab.to_string(index=False))

    best = max(keeps, key=lambda k: min(rows[[r['variant'] for r in rows].index(k)]['epi_r'],
                                        rows[[r['variant'] for r in rows].index(k)]['proxy_r_p']))
    print(f'\nbest = {best}')
    d = keeps[best]
    out = pd.DataFrame({'patient_id': bulk.columns, 'p': d['p'], 'stromal': d['E'][:, 1],
                        'immune': d['E'][:, 2], 'stromal_share': d['ss']})
    out['variant'] = best
    out.to_csv(OUT_M / 'bulk_composition_imvigor210_final.csv', index=False, encoding='utf-8-sig')
    meta = dict(variant=best, genes_used=len(shared), n_bulk=int(len(out)),
                p_quantiles={str(k): round(float(v), 4) for k, v in
                             out.p.quantile([.1, .25, .35, .5, .6, .75, .85, .9]).items()},
                share_quantiles={str(k): round(float(v), 4) for k, v in
                                 out.stromal_share.quantile([.1, .25, .35, .5, .6, .75, .85, .9]).items()})
    (OUT_M / 'bulk_composition_final_meta.json').write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
