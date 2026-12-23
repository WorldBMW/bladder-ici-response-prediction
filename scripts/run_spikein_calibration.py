# -*- coding: utf-8 -*-
"""S1 spike-in 校准：把单细胞数据按已知比例混合成伪 bulk，检验组成能否被还原。

两套还原方法：
  M1 参考矩阵 NNLS（scRNA 派生的 5 区室签名矩阵，线性 CPM 尺度，非负最小二乘）
  M2 marker 代理（各区室 marker 面板的平均 log2CPM，归一化为份额，不依赖参考矩阵）

防泄漏：按患者奇偶切分，签名矩阵只用一半患者，伪 bulk 只用另一半患者。

预注册判据：三区室（上皮 / 间质 / 免疫）回收 r ≥ 0.85 且 RMSE ≤ 0.08。

产物：
  results/metrics/spikein_recovery.csv
  results/metrics/spikein_summary.csv
  results/metrics/spikein_diagnostics.json
  outputs/figures/fig_spikein_recovery.png
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from scipy.optimize import nnls

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))

from run_factorial_composition import read_index, read_selected_counts, cat_codes  # noqa: E402
from bladder_ici.features.gene_sets import CELL_MARKERS, GENE_SETS  # noqa: E402

OUT_M = ROOT / 'results/metrics'
ROOT_FLAG = OUT_M

H5 = ROOT / 'data/raw/GSE169379/GSE169379_MIBC_snSeq.h5ad'
N_PSEUDO = 300
N_CELLS = 5000
TOPN = 700
SEED = 20261222

COMPARTMENTS = ['Epithelial', 'Fibroblast', 'Endothelial', 'Myeloid', 'Lymphocyte']
THREE = {'epithelial': ['Epithelial'], 'stromal': ['Fibroblast', 'Endothelial'],
         'immune': ['Myeloid', 'Lymphocyte']}


def gene_totals(path):
    f = h5py.File(path, 'r')
    grp = f['raw'] if 'raw' in f and 'X' in f['raw'] else f
    X = grp['X']
    n_gene = X['indices'].shape[0]
    tot = np.zeros(len(read_index(grp['var']['_index'])), dtype=np.float64)
    block = 200_000
    data, ind = X['data'], X['indices']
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

    # 基因面板：全部 marker / 通路基因 + 表达量最高的 TOPN 基因
    marker_genes = {g for gs in GENE_SETS.values() for g in gs}
    for v in CELL_MARKERS.values():
        marker_genes |= set(v)
    tot = gene_totals(H5)
    order = np.argsort(tot)[::-1]
    panel = [genes_all[i] for i in order[:TOPN]]
    panel = sorted(set(panel) | {g for g in marker_genes if g in set(genes_all)})
    print(f'panel genes = {len(panel)}', flush=True)

    M, lib, sel = read_selected_counts(H5, panel)
    print('matrix', M.shape, flush=True)

    cpm = (M / np.maximum(lib, 1)[:, None]) * 1e6

    # 患者奇偶切分
    uniq = np.array(sorted(set(pat.tolist())))
    sig_pat = set(uniq[::2].tolist())
    sim_mask = ~np.isin(pat, list(sig_pat))
    sig_mask = ~sim_mask
    print(f'signature cells={sig_mask.sum()} simulation cells={sim_mask.sum()}', flush=True)

    # 区室索引
    comp_idx = {}
    for c in COMPARTMENTS:
        i = ct_names.index(c)
        comp_idx[c] = np.where(sig_mask & (ct == i))[0]
        comp_idx[c + '_sim'] = np.where(sim_mask & (ct == i))[0]

    # 参考矩阵（区室 × 基因）：签名患者该区室细胞的平均 CPM
    S = np.vstack([cpm[comp_idx[c]].mean(axis=0) for c in COMPARTMENTS])  # 5 × G
    Sn = S / S.sum(axis=1, keepdims=True)

    # 共线性诊断：列（区室）归一化后的相关矩阵与条件数
    corr = np.corrcoef(Sn)
    sv = np.linalg.svd(Sn, compute_uv=False)
    cond = float(sv[0] / sv[-1])

    # marker 代理面板（只用 CELL_MARKERS 里对应的区室 marker）
    proxy_panel = {
        'Epithelial': CELL_MARKERS['Epithelial_tumor'],
        'Fibroblast': CELL_MARKERS['CAF'],
        'Endothelial': CELL_MARKERS['Endothelial'],
        'Myeloid': CELL_MARKERS['Macrophage'],
        'Lymphocyte': CELL_MARKERS['T_cell'],
    }

    rng = np.random.default_rng(SEED)
    pool_map = {c: comp_idx[c + '_sim'] for c in COMPARTMENTS}
    avail = {c: len(v) for c, v in pool_map.items() if len(v) > 0}
    print('simulation pools', avail, flush=True)

    recs = []
    for k in range(N_PSEUDO):
        frac = rng.dirichlet(np.ones(len(COMPARTMENTS)) * 1.2)
        frac = np.clip(frac, 0.01, None)
        frac = frac / frac.sum()
        idx = []
        for j, c in enumerate(COMPARTMENTS):
            n = int(round(N_CELLS * frac[j]))
            if n > 0:
                idx.append(rng.choice(pool_map[c], size=n, replace=(n > len(pool_map[c]))))
        idx = np.concatenate(idx)
        cnt = M[idx].sum(axis=0).astype(np.float64)
        depth = float(lib[idx].sum())
        y = cnt / depth * 1e6

        w, _ = nnls(S.T, y)
        est_nnls = w / w.sum() if w.sum() > 0 else np.full(len(COMPARTMENTS), np.nan)

        lc = np.log2(y + 1.0)
        goods = np.array([np.nanmean([lc[sel.index(g)] for g in proxy_panel[c] if g in sel])
                          for c in COMPARTMENTS])
        est_proxy = np.clip(goods, 0, None)
        est_proxy = est_proxy / est_proxy.sum()

        row = {'sim': k}
        for j, c in enumerate(COMPARTMENTS):
            row[f'true_{c}'] = frac[j]
            row[f'nnls_{c}'] = est_nnls[j]
            row[f'proxy_{c}'] = est_proxy[j]
        recs.append(row)

    df = pd.DataFrame(recs)

    # 三区室合并
    for name, members in THREE.items():
        df[f'true_{name}'] = df[[f'true_{m}' for m in members]].sum(axis=1)
        for meth in ('nnls', 'proxy'):
            df[f'{meth}_{name}'] = df[[f'{meth}_{m}' for m in members]].sum(axis=1)
    df['true_stromal_share'] = df['true_stromal'] / np.clip(df['true_stromal'] + df['true_immune'], 1e-9, None)
    for meth in ('nnls', 'proxy'):
        df[f'{meth}_stromal_share'] = df[f'{meth}_stromal'] / np.clip(
            df[f'{meth}_stromal'] + df[f'{meth}_immune'], 1e-9, None)
    df.to_csv(OUT_M / 'spikein_recovery.csv', index=False, encoding='utf-8-sig')

    rows = []
    for meth in ('nnls', 'proxy'):
        for name in ('epithelial', 'stromal', 'immune', 'stromal_share'):
            t = df[f'true_{name}'].values
            e = df[f'{meth}_{name}'].values
            rows.append(dict(method=meth, target=name,
                             r=round(float(np.corrcoef(t, e)[0, 1]), 4),
                             rho=round(float(pd.Series(t).corr(pd.Series(e), method='spearman')), 4),
                             rmse=round(float(np.sqrt(np.mean((t - e) ** 2))), 4),
                             bias=round(float(np.mean(e - t)), 4),
                             max_abs_err=round(float(np.max(np.abs(e - t))), 4)))
    summ = pd.DataFrame(rows)
    summ.to_csv(OUT_M / 'spikein_summary.csv', index=False, encoding='utf-8-sig')
    print(summ.to_string(index=False))

    diag = dict(panel_genes=len(panel), n_pseudo=N_PSEUDO, n_cells_per_pseudo=N_CELLS,
                signature_patients=len(sig_pat), simulation_pool_sizes=avail,
                condition_number=round(cond, 2),
                compartment_corr={COMPARTMENTS[i]: {COMPARTMENTS[j]: round(float(corr[i, j]), 3)
                                                    for j in range(len(COMPARTMENTS))}
                                  for i in range(len(COMPARTMENTS))},
                criteria='三区室回收 r>=0.85 且 RMSE<=0.08',
                pass_nnls=bool((summ[(summ.method == 'nnls') & (summ.target != 'stromal_share')].r >= 0.85).all()
                               and (summ[(summ.method == 'nnls') & (summ.target != 'stromal_share')].rmse <= 0.08).all()),
                pass_proxy=bool((summ[(summ.method == 'proxy') & (summ.target != 'stromal_share')].r >= 0.85).all()
                                and (summ[(summ.method == 'proxy') & (summ.target != 'stromal_share')].rmse <= 0.08).all()))
    (OUT_M / 'spikein_diagnostics.json').write_text(
        json.dumps(diag, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(diag, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
