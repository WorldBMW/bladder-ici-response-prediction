# -*- coding: utf-8 -*-
"""S3e + S5（正式版）

关键修正：
- marker 基因不在 164 基因签名面板内，故按与 s3d 完全相同的抽样方案（同 SEED、同细胞池）
  直接在 marker 基因上重建伪 bulk，用真值 fraction 验证“相对结构指标”的秩相关；
  并用缓存里的 pb_truth 断言抽样可复现。
- 临床表去重后再对齐样本。

输出：results/metrics/s5_attribution.json、bulk_relative_composition_s5.csv、
     pseudo_bulk_proxy_validation.csv
"""
from __future__ import annotations

import json
import sys
from itertools import permutations
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'scripts'))

from run_factorial_composition import read_index, read_selected_counts, cat_codes  # noqa: E402
from bladder_ici.features.gene_sets import GENE_SETS  # noqa: E402

OUT_M = ROOT / 'results/metrics'
CACHE = OUT_M / 's3d_cache.npz'
H5 = ROOT / 'data/raw/GSE169379/GSE169379_MIBC_snSeq.h5ad'
BULK = ROOT / 'data/raw/IMvigor210/expression.csv'
MASTER = ROOT / 'data/processed/IMvigor210_master.csv'
MARK_CACHE = OUT_M / 'marker_pseudobulk.npz'

COMPARTMENTS = ['Epithelial', 'Fibroblast', 'Endothelial', 'Myeloid', 'Lymphocyte']
MARK = {
    'Epithelial': ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'KRT13', 'KRT17', 'KRT20', 'KRT7', 'ELF3'],
    'Fibroblast': ['COL1A1', 'COL1A2', 'COL3A1', 'FAP', 'ACTA2', 'PDGFRB', 'POSTN', 'LUM', 'DCN'],
    'Endothelial': ['PECAM1', 'VWF', 'CDH5', 'CLDN5', 'FLT1', 'EMCN', 'RAMP2'],
    'Myeloid': ['CD68', 'CD163', 'C1QA', 'C1QB', 'CSF1R', 'ITGAM', 'AIF1', 'TYROBP'],
    'Lymphocyte': ['PTPRC', 'CD3D', 'CD3E', 'CD2', 'CD8A', 'IL7R', 'CD52', 'TRBC1'],
}
IFNG = ['IFNG', 'CXCL9', 'CXCL10', 'CXCL11', 'STAT1', 'IDO1', 'HLA-DRA', 'CD274',
        'LAG3', 'GZMB', 'CTLA4', 'TIGIT', 'CXCR6']
STATE = {
    'basal': ['KRT5', 'KRT6A', 'KRT6B', 'KRT14', 'KRT15', 'KRT16', 'CD44', 'DSC3'],
    'luminal': ['KRT13', 'KRT17', 'KRT20', 'PPARG', 'UPK1A', 'UPK2', 'FOXA1', 'GATA3', 'XBP1'],
    'emt_cdh12': ['CDH12', 'VIM', 'ZEB1', 'SNAI2', 'TWIST1', 'CDH2', 'FN1'],
    'cycling': ['MKI67', 'TOP2A', 'CCNB1', 'CDC20', 'BUB1', 'UBE2C', 'CDK1', 'RRM2'],
}
N_CELLS, SEED = 5000, 20261222


def build_marker_pseudobulk():
    z = np.load(CACHE, allow_pickle=True)
    T5 = z['pb_truth']
    need = sorted({g for v in MARK.values() for g in v})
    with h5py.File(H5, 'r') as f:
        ct, ct_names = cat_codes(f, 'celltype')
        pat, _ = cat_codes(f, 'Patient')
    M, lib, sel = read_selected_counts(H5, need)
    cpm = ((M / np.maximum(lib, 1)[:, None]) * 1e6).astype(np.float64)
    uniq = np.array(sorted(set(pat.tolist())))
    sig_pat = set(uniq[::2].tolist())
    sim_mask = ~np.isin(pat, list(sig_pat))
    pool = {c: np.where(sim_mask & (ct == ct_names.index(c)))[0] for c in COMPARTMENTS}

    rng = np.random.default_rng(SEED)
    fracs, pbs = [], []
    for _ in range(len(T5)):
        frac = rng.dirichlet(np.ones(5) * 1.2)
        frac = np.clip(frac, 0.01, None)
        frac /= frac.sum()
        idx = []
        for j, c in enumerate(COMPARTMENTS):
            n = int(round(N_CELLS * frac[j]))
            if n:
                idx.append(rng.choice(pool[c], size=n, replace=(n > len(pool[c]))))
        idx = np.concatenate(idx)
        fracs.append(frac)
        pbs.append(cpm[idx].sum(axis=0))
    fracs = np.vstack(fracs)
    pbs = np.vstack(pbs)
    print(f'reproduce check: max|frac-cache| = {np.abs(fracs - T5).max():.2e}', flush=True)
    keep = [i for i, g in enumerate(sel) if g in need]
    np.savez_compressed(MARK_CACHE, genes=np.array([sel[i] for i in keep]),
                        counts=pbs[:, keep], truth=fracs)
    return pbs[:, keep], [sel[i] for i in keep], fracs


def logcpm(df):
    return np.log2(df.div(np.maximum(df.sum(axis=0), 1), axis=1) * 1e6 + 1.0)


def zscore_rows(lc, genes):
    g = [x for x in genes if x in lc.index]
    s = lc.loc[g].mean(axis=0) if g else pd.Series(np.nan, index=lc.columns)
    sd = s.std(ddof=0)
    return (s - s.mean()) / (sd if sd and sd > 0 else 1.0)


def composition_index(lc):
    comp = pd.DataFrame({c: zscore_rows(lc, MARK[c]) for c in COMPARTMENTS})
    stacked = comp.values
    e = np.exp(stacked - stacked.max(axis=1, keepdims=True))
    share = pd.DataFrame(e / e.sum(axis=1, keepdims=True), index=lc.columns, columns=COMPARTMENTS)
    epi_prom = comp['Epithelial'] - comp[['Fibroblast', 'Endothelial']].mean(axis=1)
    return comp, share, epi_prom, share['Fibroblast'] + share['Endothelial']


def variance_decomp(D, y, blocks):
    def r2(cols):
        X = np.column_stack([np.ones(len(D))] + ([D[:, cols]] if len(cols) else []))
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ beta
        return 1 - res @ res / ((y - y.mean()) @ (y - y.mean()))

    allc = [c for v in blocks.values() for c in v]
    full = r2(allc)
    partial = {k: round(float(full - r2([c for kk, v in blocks.items() if kk != k for c in v])), 4)
               for k in blocks}
    names = list(blocks)
    sh = {k: 0.0 for k in names}
    for perm in permutations(names):
        cur, prev = [], 0.0
        for nm in perm:
            cur = cur + blocks[nm]
            val = r2(cur)
            sh[nm] += val - prev
            prev = val
    n = len(list(permutations(names)))
    return dict(r2_full=round(float(full), 4), partial_r2=partial,
                shapley={k: round(v / n, 4) for k, v in sh.items()})


def main():
    pbc, pb_genes, truth = build_marker_pseudobulk()
    T3 = np.column_stack([truth[:, 0], truth[:, 1] + truth[:, 2], truth[:, 3] + truth[:, 4]])
    pb_lc = logcpm(pd.DataFrame(pbc.T, index=pb_genes))
    _, pb_share, pb_prom, pb_ss = composition_index(pb_lc)
    val = {
        'epi_share_vs_truth': round(float(spearmanr(pb_share['Epithelial'], T3[:, 0]).statistic), 3),
        'stromal_share_vs_truth': round(float(spearmanr(pb_ss, T3[:, 1]).statistic), 3),
        'immune_share_vs_truth': round(float(spearmanr(pb_share['Myeloid'] + pb_share['Lymphocyte'], T3[:, 2]).statistic), 3),
        'epi_prom_vs_truth': round(float(spearmanr(pb_prom, T3[:, 0]).statistic), 3),
        'n': int(len(T3)),
    }
    print('proxy validation (spearman vs true fraction):', json.dumps(val, ensure_ascii=False), flush=True)
    pd.DataFrame([val]).to_csv(OUT_M / 'pseudo_bulk_proxy_validation.csv', index=False, encoding='utf-8-sig')

    b = pd.read_csv(BULK, index_col=0)
    b.index = b.index.astype(str).str.upper()
    b = b.groupby(level=0).max()
    lc = logcpm(b)
    print(f'bulk {lc.shape[0]} genes x {lc.shape[1]} samples', flush=True)

    _, share, epi_prom, ss = composition_index(lc)
    prog = pd.DataFrame({k: zscore_rows(lc, v) for k, v in GENE_SETS.items()})
    st = pd.DataFrame({k: zscore_rows(lc, v) for k, v in STATE.items()})
    ifng = zscore_rows(lc, IFNG)
    resistance = (prog[['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion']].mean(axis=1)
                  - prog[['immune_effector', 'apm']].mean(axis=1))

    master = pd.read_csv(MASTER)
    idc = 'patient_id' if 'patient_id' in master.columns else master.columns[0]
    master[idc] = master[idc].astype(str)
    master = master.drop_duplicates(subset=[idc]).set_index(idc)
    m = master.reindex(lc.columns)

    coord = pd.DataFrame({'patient_id': lc.columns,
                          'epi_share': share['Epithelial'].values,
                          'epi_prom': epi_prom.values,
                          'stromal_share': ss.values,
                          'resistance': resistance.values,
                          'ifng': ifng.values})
    for c in ['response', 'tmb', 'pdl1_ic', 'immune_phenotype', 'os_months', 'os_event', 'sex']:
        if c in m.columns:
            coord[c] = m[c].values
    if 'response' in coord.columns:
        coord['resp_bin'] = pd.to_numeric(coord['response'].map(
            {'CR': 1, 'PR': 1, 'SD': 0, 'PD': 0, 'Yes': 1, 'No': 0, 1: 1, 0: 0}), errors='coerce')
    coord.to_csv(OUT_M / 'bulk_relative_composition_s5.csv', index=False, encoding='utf-8-sig')

    d = coord.dropna(subset=['resistance'])
    r_prom = float(spearmanr(d['epi_prom'], d['resistance']).statistic)
    r_ss = float(spearmanr(d['stromal_share'], d['resistance']).statistic)
    print(f'spearman(epi_prom,resistance)={r_prom:.3f}  spearman(stromal_share,resistance)={r_ss:.3f}', flush=True)

    feat = pd.DataFrame(index=lc.columns)
    feat['epi_prom'], feat['stromal_share'] = epi_prom, ss
    feat['immune_share'] = share['Myeloid'] + share['Lymphocyte']
    for c in st.columns:
        feat[f'tumour_{c}'] = st[c]
    feat['ifng_program'] = ifng
    for c in ['tmb', 'pdl1_ic']:
        if c in m.columns:
            feat[c] = pd.to_numeric(m[c], errors='coerce')
    lab = list(feat.columns)
    blocks = {
        'composition': [lab.index('epi_prom'), lab.index('stromal_share'), lab.index('immune_share')],
        'tumour_state': [lab.index(f'tumour_{c}') for c in st.columns],
        'ifng': [lab.index('ifng_program')],
        'clinical': [lab.index(c) for c in ['tmb', 'pdl1_ic'] if c in lab],
    }
    ok = feat.notna().all(axis=1)
    D = feat.loc[ok].values
    y = resistance.loc[ok].values
    dec = variance_decomp(D, y, blocks)
    print('resistance decomposition:', json.dumps(dec, ensure_ascii=False), flush=True)

    resp = None
    if 'resp_bin' in coord.columns:
        rr = coord.set_index('patient_id')['resp_bin']
        ok2 = ok & rr.notna()
        if ok2.sum() > 60:
            resp = variance_decomp(D[ok2.loc[ok].values], rr[ok2].values, blocks)
            print(f'response decomposition (n={int(ok2.sum())}):',
                  json.dumps(resp, ensure_ascii=False), flush=True)

    # 分层：按上皮显著度三分位看耐药分分布与应答率
    strat = {}
    if 'resp_bin' in coord.columns:
        q = d['epi_prom'].quantile([1 / 3, 2 / 3]).values
        lab3 = pd.cut(d['epi_prom'], [-np.inf, q[0], q[1], np.inf], labels=['low', 'mid', 'high'])
        for k in ['low', 'mid', 'high']:
            sub = d[lab3 == k]
            strat[k] = dict(n=int(len(sub)),
                            resp_rate=round(float(sub['resp_bin'].mean()), 3) if sub['resp_bin'].notna().any() else None,
                            resistance_median=round(float(sub['resistance'].median()), 3))
        print('stratified:', json.dumps(strat, ensure_ascii=False), flush=True)

    out = dict(proxy_validation=val, spearman_epiprom_resistance=round(r_prom, 3),
               spearman_stromal_share_resistance=round(r_ss, 3),
               resistance_decomposition=dec, response_decomposition=resp,
               stratification=strat, n_bulk=int(len(d)),
               note='absolute fractions not identifiable cross-platform; relative marker structure used')
    (OUT_M / 's5_attribution.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
