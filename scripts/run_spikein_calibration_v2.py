# -*- coding: utf-8 -*-
"""S1 v2：区室特异基因筛选后的 spike-in 校准。

v1 失败原因（已诊断）：签名矩阵用“高表达 + marker”基因拼成时，五个区室的两两相关 0.93–0.99，
条件数 19.2，NNLS 无解唯一性，会把上皮份额系统性让给间质。

v2 改动：
  1) 按区室特异度选基因（max/次大 平均 CPM 比值），只保留 s ≥ 2 且表达量足够的基因
  2) 三种还原方法：区间特异基因线性分解（NNLS）、区室特异基因 CPM 占比（proxy2）、marker 面板均值（proxy1，v1 原法）
  3) 报告条件数与区室相关矩阵，作为“可分解性”的诊断
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from scipy.optimize import nnls
from scipy.stats import f_oneway

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))

from run_factorial_composition import read_index, read_selected_counts, cat_codes  # noqa: E402
from bladder_ici.features.gene_sets import CELL_MARKERS, GENE_SETS  # noqa: E402

OUT_M = ROOT / 'results/metrics'
H5 = ROOT / 'data/raw/GSE169379/GSE169379_MIBC_snSeq.h5ad'
N_PSEUDO = 300
N_CELLS = 5000
TOPN = 1500
MIN_SPEC = 2.0
SEED = 20261222

COMPARTMENTS = ['Epithelial', 'Fibroblast', 'Endothelial', 'Myeloid', 'Lymphocyte']
THREE = {'epithelial': ['Epithelial'], 'stromal': ['Fibroblast', 'Endothelial'],
         'immune': ['Myeloid', 'Lymphocyte']}
PROXY1 = {'Epithelial': CELL_MARKERS['Epithelial_tumor'], 'Fibroblast': CELL_MARKERS['CAF'],
          'Endothelial': CELL_MARKERS['Endothelial'], 'Myeloid': CELL_MARKERS['Macrophage'],
          'Lymphocyte': CELL_MARKERS['T_cell']}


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
    panel = sorted(set([genes_all[i] for i in order[:TOPN]]) | {g for g in marker_genes if g in set(genes_all)})

    M, lib, sel = read_selected_counts(H5, panel)
    cpm = (M / np.maximum(lib, 1)[:, None]) * 1e6
    del M
    print('matrix', cpm.shape, flush=True)

    uniq = np.array(sorted(set(pat.tolist())))
    sig_pat = set(uniq[::2].tolist())
    sig_mask = np.isin(pat, list(sig_pat))
    sim_mask = ~sig_mask

    idx_sig, idx_sim = {}, {}
    for c in COMPARTMENTS:
        i = ct_names.index(c)
        idx_sig[c] = np.where(sig_mask & (ct == i))[0]
        idx_sim[c] = np.where(sim_mask & (ct == i))[0]

    means = np.vstack([cpm[idx_sig[c]].mean(axis=0) for c in COMPARTMENTS])  # 5 x G
    # 变异系数（区室间离散度）
    mu = means.mean(axis=0) + 1e-9
    sd = means.std(axis=0)
    cv = sd / mu
    srt = np.sort(means, axis=0)
    spec = (srt[-1] + 1.0) / (srt[-2] + 1.0)
    keep = np.where((spec >= MIN_SPEC) & (mu >= 5))[0]
    keep = keep[np.argsort(cv[keep])[::-1]][:250]
    keep = np.sort(keep)
    print(f'discriminative genes kept = {len(keep)}', flush=True)

    S = means[:, keep]
    Sn = S / S.sum(axis=1, keepdims=True)
    corr = np.corrcoef(Sn)
    sv = np.linalg.svd(Sn, compute_uv=False)
    cond = float(sv[0] / sv[-1])

    # 区室特异基因列表（供 proxy2 用）
    member = {c: [] for c in COMPARTMENTS}
    for j in keep:
        who = COMPARTMENTS[int(np.argmax(means[:, j]))]
        member[who].append(j)

    rng = np.random.default_rng(SEED)
    pool = {c: idx_sim[c] for c in COMPARTMENTS}
    print('pools', {c: len(v) for c, v in pool.items()}, flush=True)

    recs = []
    for k in range(N_PSEUDO):
        frac = rng.dirichlet(np.ones(len(COMPARTMENTS)) * 1.2)
        frac = np.clip(frac, 0.01, None)
        frac /= frac.sum()
        idx = []
        for j, c in enumerate(COMPARTMENTS):
            n = int(round(N_CELLS * frac[j]))
            if n > 0:
                idx.append(rng.choice(pool[c], size=n, replace=(n > len(pool[c]))))
        idx = np.concatenate(idx)
        y = cpm[idx].sum(axis=0)
        y = y / y.sum() * 1e6

        w, _ = nnls(S[:, :].T, y[keep])
        e1 = w / w.sum() if w.sum() > 0 else np.full(5, np.nan)

        e2 = np.array([y[member[c]].sum() for c in COMPARTMENTS])
        e2 = e2 / max(e2.sum(), 1e-9)

        lc = np.log2(y + 1.0)
        g = np.array([np.nanmean([lc[sel.index(x)] for x in PROXY1[c] if x in sel]) for c in COMPARTMENTS])
        e3 = np.clip(g, 0, None)
        e3 = e3 / e3.sum()

        row = {'sim': k}
        for j, c in enumerate(COMPARTMENTS):
            row[f'true_{c}'] = frac[j]
            row[f'nnls_{c}'] = e1[j]
            row[f'proxy2_{c}'] = e2[j]
            row[f'proxy1_{c}'] = e3[j]
        recs.append(row)
    df = pd.DataFrame(recs)

    for name, members in THREE.items():
        df[f'true_{name}'] = df[[f'true_{m}' for m in members]].sum(axis=1)
        for meth in ('nnls', 'proxy2', 'proxy1'):
            df[f'{meth}_{name}'] = df[[f'{meth}_{m}' for m in members]].sum(axis=1)
    df['true_stromal_share'] = df['true_stromal'] / np.clip(df['true_stromal'] + df['true_immune'], 1e-9, None)
    for meth in ('nnls', 'proxy2', 'proxy1'):
        df[f'{meth}_stromal_share'] = df[f'{meth}_stromal'] / np.clip(
            df[f'{meth}_stromal'] + df[f'{meth}_immune'], 1e-9, None)
    df.to_csv(OUT_M / 'spikein_v2_recovery.csv', index=False, encoding='utf-8-sig')

    rows = []
    for meth in ('nnls', 'proxy2', 'proxy1'):
        for name in ('epithelial', 'stromal', 'immune', 'stromal_share'):
            t, e = df[f'true_{name}'].values, df[f'{meth}_{name}'].values
            rows.append(dict(method=meth, target=name,
                             r=round(float(np.corrcoef(t, e)[0, 1]), 4),
                             rho=round(float(pd.Series(t).corr(pd.Series(e), method='spearman')), 4),
                             rmse=round(float(np.sqrt(np.mean((t - e) ** 2))), 4),
                             bias=round(float(np.mean(e - t)), 4),
                             p95_abs_err=round(float(np.percentile(np.abs(e - t), 95)), 4)))
    summ = pd.DataFrame(rows)
    summ.to_csv(OUT_M / 'spikein_v2_summary.csv', index=False, encoding='utf-8-sig')
    print(summ.to_string(index=False))

    def passed(meth):
        sub = summ[(summ.method == meth) & (summ.target != 'stromal_share')]
        return bool((sub.r >= 0.85).all() and (sub.rmse <= 0.08).all())

    diag = dict(panel_genes=len(panel), discriminative_genes=int(len(keep)),
                min_specificity=MIN_SPEC, n_pseudo=N_PSEUDO, n_cells_per_pseudo=N_CELLS,
                signature_patients=len(sig_pat), condition_number=round(cond, 3),
                compartment_corr={COMPARTMENTS[i]: {COMPARTMENTS[j]: round(float(corr[i, j]), 3)
                                                    for j in range(5)} for i in range(5)},
                criteria='三区室回收 r>=0.85 且 RMSE<=0.08',
                pass_nnls=passed('nnls'), pass_proxy2=passed('proxy2'), pass_proxy1=passed('proxy1'))
    (OUT_M / 'spikein_v2_diagnostics.json').write_text(
        json.dumps(diag, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(diag, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
