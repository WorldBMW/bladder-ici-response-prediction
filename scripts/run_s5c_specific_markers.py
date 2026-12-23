# -*- coding: utf-8 -*-
"""S5c：用“区室特异基因”构造与打分基因集完全不相交的组成指标，重做观测层归因。

构造原则（可写进 Methods）：
1) 组成 marker 不引用任何打分用的基因集，而来自单细胞里按特异度选出的基因；
2) 每个基因按 5 个区室平均 CPM 的最大值归属区室，并要求该区室均值 ≥ 其它区室中位数的 2 倍；
3) 剔除全部落在 GENE_SETS 九个程序内的基因（保证与耐药分定义不相交）；
4) 相对组成 = 各区室基因 z 分均值的 softmax；先在伪 bulk 上验证能否还原真实比例。
"""
from __future__ import annotations

import json
import sys
from itertools import permutations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))
from bladder_ici.features.gene_sets import GENE_SETS  # noqa: E402

OUT_M = ROOT / 'results/metrics'
CACHE = OUT_M / 's3d_cache.npz'
MARK_PB = OUT_M / 'marker_pseudobulk.npz'
BULK = ROOT / 'data/raw/IMvigor210/expression.csv'
MASTER = ROOT / 'data/processed/IMvigor210_master.csv'
COMPARTMENTS = ['Epithelial', 'Fibroblast', 'Endothelial', 'Myeloid', 'Lymphocyte']
STATE = {
    'basal': ['KRT5', 'KRT6A', 'KRT6B', 'KRT14', 'KRT15', 'KRT16', 'CD44', 'DSC3'],
    'luminal': ['KRT13', 'KRT17', 'KRT20', 'PPARG', 'UPK1A', 'UPK2', 'FOXA1', 'GATA3', 'XBP1'],
    'emt_cdh12': ['CDH12', 'VIM', 'ZEB1', 'SNAI2', 'TWIST1', 'CDH2', 'FN1'],
    'cycling': ['MKI67', 'TOP2A', 'CCNB1', 'CDC20', 'BUB1', 'UBE2C', 'CDK1', 'RRM2'],
}
IFNG = ['IFNG', 'CXCL9', 'CXCL10', 'CXCL11', 'STAT1', 'IDO1', 'HLA-DRA', 'CD274',
        'LAG3', 'GZMB', 'CTLA4', 'TIGIT', 'CXCR6']


def logcpm(df):
    return np.log2(df.div(np.maximum(df.sum(axis=0), 1), axis=1) * 1e6 + 1.0)


def score(lc, genes):
    g = [x for x in genes if x in lc.index]
    s = lc.loc[g].mean(axis=0) if g else pd.Series(np.nan, index=lc.columns)
    sd = s.std(ddof=0)
    return (s - s.mean()) / (sd if sd and sd > 0 else 1.0)


def marker_panel():
    z = np.load(CACHE, allow_pickle=True)
    genes = [str(g) for g in z['genes']]
    sig = z['sig'].astype(float)  # 5 x G
    prog = {g for v in GENE_SETS.values() for g in v}
    panel = {c: [] for c in COMPARTMENTS}
    for j, g in enumerate(genes):
        if g in prog:
            continue
        v = sig[:, j]
        k = int(np.argmax(v))
        others = np.median(np.delete(v, k))
        if v[k] >= 2 * max(others, 1e-6) and v[k] >= 5:
            panel[COMPARTMENTS[k]].append(g)
    return panel


def comp_index(lc, panel):
    comp = pd.DataFrame({c: score(lc, panel[c]) for c in COMPARTMENTS})
    if comp.isna().any().any():
        comp = comp.fillna(0.0)
    v = comp.values
    e = np.exp(v - v.max(axis=1, keepdims=True))
    share = pd.DataFrame(e / e.sum(axis=1, keepdims=True), index=lc.columns, columns=COMPARTMENTS)
    return comp, share, share['Fibroblast'] + share['Endothelial'], share['Myeloid'] + share['Lymphocyte']


def vdec(D, y, blocks, n_perm_cap=24):
    def r2(cols):
        X = np.column_stack([np.ones(len(D))] + ([D[:, cols]] if len(cols) else []))
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ beta
        return 1 - res @ res / ((y - y.mean()) @ (y - y.mean()))
    allc = [c for v in blocks.values() for c in v]
    full = r2(allc)
    partial = {k: round(float(full - r2([c for kk, v in blocks.items() if kk != k for c in v])), 4) for k in blocks}
    sh = {k: 0.0 for k in blocks}
    perms = list(permutations(list(blocks)))
    for perm in perms:
        cur, prev = [], 0.0
        for nm in perm:
            cur = cur + blocks[nm]
            val = r2(cur)
            sh[nm] += val - prev
            prev = val
    return dict(r2_full=round(float(full), 4), partial_r2=partial,
                shapley={k: round(v / len(perms), 4) for k, v in sh.items()})


def main():
    panel = marker_panel()
    print('panel sizes:', {k: len(v) for k, v in panel.items()}, flush=True)
    print(json.dumps(panel, ensure_ascii=False), flush=True)

    # 伪 bulk 验证（用 marker_pseudobulk 的 marker 基因与真值）
    mp = np.load(MARK_PB, allow_pickle=True)
    pb_lc = logcpm(pd.DataFrame(mp['counts'].T, index=[str(g) for g in mp['genes']]))
    truth = mp['truth']
    T3 = np.column_stack([truth[:, 0], truth[:, 1] + truth[:, 2], truth[:, 3] + truth[:, 4]])
    _, ps, pss, pish = comp_index(pb_lc, panel)
    val = dict(
        epi_share=round(float(spearmanr(ps['Epithelial'], T3[:, 0]).statistic), 3),
        stromal_share=round(float(spearmanr(pss, T3[:, 1]).statistic), 3),
        immune_share=round(float(spearmanr(pish, T3[:, 2]).statistic), 3),
        n=int(len(T3)),
        genes_available={k: [g for g in v if g in pb_lc.index] for k, v in panel.items()},
    )
    print('pseudo-bulk validation:', json.dumps({k: val[k] for k in ['epi_share', 'stromal_share', 'immune_share']},
                                                ensure_ascii=False), flush=True)

    b = pd.read_csv(BULK, index_col=0)
    b.index = b.index.astype(str).str.upper()
    b = b.groupby(level=0).max()
    lc = logcpm(b)
    comp, share, ss, ish = comp_index(lc, panel)
    epi_prom = comp['Epithelial'] - comp[['Fibroblast', 'Endothelial']].mean(axis=1)
    prog = pd.DataFrame({k: score(lc, v) for k, v in GENE_SETS.items()})
    st = pd.DataFrame({k: score(lc, v) for k, v in STATE.items()})
    ifng = score(lc, IFNG)
    resistance = (prog[['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion']].mean(axis=1)
                  - prog[['immune_effector', 'apm']].mean(axis=1))

    master = pd.read_csv(MASTER)
    idc = 'patient_id' if 'patient_id' in master.columns else master.columns[0]
    master[idc] = master[idc].astype(str)
    master = master.drop_duplicates(subset=[idc]).set_index(idc).reindex(lc.columns)
    resp = pd.to_numeric(master.get('response', pd.Series(index=lc.columns, dtype=object))
                         .map({'CR': 1, 'PR': 1, 'SD': 0, 'PD': 0}), errors='coerce')

    coord = pd.DataFrame({'patient_id': lc.columns, 'epi_share': share['Epithelial'].values,
                          'epi_prom': epi_prom.values, 'stromal_share': ss.values,
                          'immune_share': ish.values, 'resistance': resistance.values,
                          'ifng': ifng.values})
    for c in ['response', 'tmb', 'pdl1_ic', 'immune_phenotype', 'os_months', 'os_event']:
        if c in master.columns:
            coord[c] = master[c].values
    coord['resp_bin'] = resp.values
    coord.to_csv(OUT_M / 'bulk_relative_composition_s5c.csv', index=False, encoding='utf-8-sig')

    rho_ss = round(float(spearmanr(ss, resistance).statistic), 3)
    rho_ep = round(float(spearmanr(epi_prom, resistance).statistic), 3)
    print(f'bulk rho(stromal_share,resistance)={rho_ss}  rho(epi_prom,resistance)={rho_ep}', flush=True)

    feat = pd.DataFrame({'epi_prom': epi_prom, 'stromal_share': ss, 'immune_share': ish}, index=lc.columns)
    for c in st.columns:
        feat[f'tumour_{c}'] = st[c]
    feat['ifng_program'] = ifng
    for c in ['tmb', 'pdl1_ic']:
        if c in master.columns:
            feat[c] = pd.to_numeric(master[c], errors='coerce')
    lab = list(feat.columns)
    blocks = {'composition': [lab.index('epi_prom'), lab.index('stromal_share'), lab.index('immune_share')],
              'tumour_state': [lab.index(f'tumour_{c}') for c in st.columns],
              'ifng': [lab.index('ifng_program')],
              'clinical': [lab.index(c) for c in ['tmb', 'pdl1_ic'] if c in lab]}
    ok = feat.notna().all(axis=1)
    dec = vdec(feat.loc[ok].values, resistance.loc[ok].values, blocks)
    print('resistance:', json.dumps(dec, ensure_ascii=False), flush=True)
    okr = ok & resp.notna()
    decr = vdec(feat.loc[okr].values, resp[okr].values, blocks) if okr.sum() > 60 else None
    if decr:
        print(f'response (n={int(okr.sum())}):', json.dumps(decr, ensure_ascii=False), flush=True)

    q = coord['epi_prom'].quantile([1 / 3, 2 / 3]).values
    lab3 = pd.cut(coord['epi_prom'], [-np.inf, q[0], q[1], np.inf], labels=['low', 'mid', 'high'])
    strat = {k: dict(n=int((lab3 == k).sum()),
                     resp_rate=round(float(coord.loc[lab3 == k, 'resp_bin'].mean()), 3),
                     resistance_med=round(float(coord.loc[lab3 == k, 'resistance'].median()), 3))
             for k in ['low', 'mid', 'high']}
    print('stratified:', json.dumps(strat, ensure_ascii=False), flush=True)

    out = dict(panel=panel, proxy_validation=val, rho_stromal_resistance=rho_ss,
               rho_epiprom_resistance=rho_ep, resistance_decomposition=dec,
               response_decomposition=decr, stratification=strat, n_bulk=int(len(coord)))
    (OUT_M / 's5c_attribution.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: out[k] for k in ['rho_stromal_resistance', 'rho_epiprom_resistance']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
