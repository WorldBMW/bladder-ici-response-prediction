# -*- coding: utf-8 -*-
"""S3b：跨平台组成估计的三种协调方案对比（不再做逐样本分位拉平）。

方案 A：直接 CPM（不经协调）
方案 B：基因级平台系数（bulk 各基因几何均值做分母，同一系数同时作用于签名矩阵与伪 bulk）
方案 C：B + 基因级 z（用 bulk 的均值方差标准化两边）

评估：留出伪 bulk 的 r/RMSE；bulk 上的 p 分布是否有合理离散；与 marker 代理的独立一致性。
中间矩阵缓存到 results/metrics/s3_cache.npz，后续不必再读 h5ad。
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
CACHE = OUT_M / 's3_cache.npz'
H5 = ROOT / 'data/raw/GSE169379/GSE169379_MIBC_snSeq.h5ad'
BULK = ROOT / 'data/raw/IMvigor210/expression.csv'
N_TUNE, N_TEST = 100, 200
N_CELLS = 5000
SEED = 20261222
COMPARTMENTS = ['Epithelial', 'Fibroblast', 'Endothelial', 'Myeloid', 'Lymphocyte']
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


def build_cache():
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
    cpm = ((M / np.maximum(lib, 1)[:, None]) * 1e6).astype(np.float64)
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

    # 它与 bulk 的交集在调用点确定，这里先保留全部候选基因
    means = np.vstack([cpm[idx_sig[c]].mean(axis=0) for c in COMPARTMENTS])
    mu = means.mean(axis=0) + 1e-9
    cv = means.std(axis=0) / mu
    srt = np.sort(means, axis=0)
    spec = (srt[-1] + 1.0) / (srt[-2] + 1.0)
    elig = np.where((spec >= 1.5) & (mu >= 5))[0]
    elig = elig[np.argsort(cv[elig])[::-1]][:420]

    rng = np.random.default_rng(SEED)
    sims = []
    for _ in range(N_TUNE + N_TEST):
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
        y = cpm[idx].sum(axis=0)
        y = y / y.sum() * 1e6
        sims.append(np.hstack([frac, y]))
    sims = np.vstack(sims)
    np.savez_compressed(CACHE,
                        genes=np.array([sel[i] for i in elig]),
                        sig=means[:, elig],
                        pb_truth=sims[:, :5],
                        pb_cpm=sims[:, 5:][:, elig])
    return


def main():
    if not CACHE.exists():
        build_cache()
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
    Bcpm = (B.div(B.sum(axis=0), axis=1) * 1e6).T.values  # samples x genes
    S = S[:, keep]
    P = P[:, keep]
    print(f'genes: signature {S.shape[1]}, bulk samples {Bcpm.shape[0]}', flush=True)
    print(f'bulk gene fraction of total counts covered: '
          f'{bulk.loc[shared].sum().sum() / bulk.sum().sum():.3f}', flush=True)

    variants = {}
    # A 直接 CPM
    variants['A_raw_cpm'] = dict(S=S, P=P, B=Bcpm)
    # B 基因级平台系数
    gm = np.exp(np.log(Bcpm + 1.0).mean(axis=0))
    variants['B_gene_scale'] = dict(S=S / gm, P=P / gm, B=Bcpm / gm)
    # C B + 基因级 z（bulk 统计量）
    mu_b = Bcpm.mean(axis=0)
    sd_b = Bcpm.std(axis=0) + 1e-6
    variants['C_gene_scale_z'] = dict(S=(S / gm - mu_b) / sd_b,
                                      P=(P / gm - mu_b) / sd_b,
                                      B=(Bcpm / gm - mu_b) / sd_b)

    proxy_idx = {c: [shared.index(g) for g in PROXY1[c] if g in shared] for c in COMPARTMENTS}
    rows, results = [], {}
    for name, v in variants.items():
        Sv, Pv, Bv = v['S'], v['P'], v['B']
        if name.startswith('C'):  # z 空间可能含负值，平移保证非负
            off = min(Sv.min(), Pv.min(), Bv.min()) - 1e-6
            Sv, Pv, Bv = Sv - off, Pv - off, Bv - off

        def est(x):
            w, _ = nnls(Sv.T, np.clip(x, 0, None))
            return w / w.sum() if w.sum() > 0 else np.full(5, np.nan)

        E5 = np.vstack([est(x) for x in Pv])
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
        Es = E[N_TUNE:, 1] / (E[N_TUNE:, 1] + E[N_TUNE:, 2])
        met['stromal_share'] = dict(r=round(float(np.corrcoef(ts, Es)[0, 1]), 4),
                                    rmse=round(float(np.sqrt(np.mean((ts - Es) ** 2))), 4))

        # bulk
        E5b = np.vstack([est(x) for x in Bv])
        Eb = np.column_stack([E5b[:, 0], E5b[:, 1] + E5b[:, 2], E5b[:, 3] + E5b[:, 4]])
        Eb = Eb / Eb.sum(axis=1, keepdims=True)
        for j, k in enumerate(['epithelial', 'stromal', 'immune']):
            Eb[:, j] = cal[k].predict(Eb[:, j])
        Eb = Eb / Eb.sum(axis=1, keepdims=True)
        p = Eb[:, 0]
        ss = Eb[:, 1] / np.clip(Eb[:, 1] + Eb[:, 2], 1e-9, None)

        lc = np.log2(np.clip(Bv, 0, None) + 1.0)
        proxy = np.vstack([[lc[i, proxy_idx[c]].mean() for c in COMPARTMENTS]
                           for i in range(lc.shape[0])])
        proxy = np.clip(proxy, 0, None)
        proxy = proxy / proxy.sum(axis=1, keepdims=True)
        r_p = float(np.corrcoef(p, proxy[:, 0])[0, 1])
        r_ss = float(np.corrcoef(ss, proxy[:, 1] / np.clip(proxy[:, 1] + proxy[:, 3] + proxy[:, 4],
                                                          1e-9, None))[0, 1])

        rows.append(dict(variant=name,
                         epi_r=met['epithelial']['r'], epi_rmse=met['epithelial']['rmse'],
                         str_r=met['stromal']['r'], str_rmse=met['stromal']['rmse'],
                         imm_r=met['immune']['r'], imm_rmse=met['immune']['rmse'],
                         share_r=met['stromal_share']['r'], share_rmse=met['stromal_share']['rmse'],
                         bulk_p_min=round(float(np.percentile(p, 1)), 3),
                         bulk_p_med=round(float(np.median(p)), 3),
                         bulk_p_max=round(float(np.percentile(p, 99)), 3),
                         bulk_p_iqr=round(float(np.percentile(p, 75) - np.percentile(p, 25)), 3),
                         proxy_r_p=round(r_p, 3), proxy_r_share=round(r_ss, 3)))
        results[name] = dict(p=p, ss=ss, e=Eb, met=met)

    tab = pd.DataFrame(rows)
    tab.to_csv(OUT_M / 's3_variant_comparison.csv', index=False, encoding='utf-8-sig')
    print(tab.to_string(index=False))
    (OUT_M / 's3_variants.json').write_text(
        json.dumps({k: v['met'] for k, v in results.items()}, ensure_ascii=False, indent=2),
        encoding='utf-8')


if __name__ == '__main__':
    main()
