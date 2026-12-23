# -*- coding: utf-8 -*-
"""S5b：循环性检查与去重叠敏感性。

耐药分由 CAF/内皮/髓系/免疫排斥等程序构成，若组成 marker 与这些程序基因重叠，
则 0.718 的强相关可能是定义性循环。这里：
1) 列出重叠基因；
2) 用“不与任何程序基因集重叠”的 marker 重算相对组成，重跑分解；
3) 报告两版结果，供稿件写成敏感性分析。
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
MARK = pd.read_csv(OUT_M / 'bulk_relative_composition_s5.csv')  # 只为确认样本对齐
BULK = ROOT / 'data/raw/IMvigor210/expression.csv'
MASTER = ROOT / 'data/processed/IMvigor210_master.csv'

COMPARTMENTS = ['Epithelial', 'Fibroblast', 'Endothelial', 'Myeloid', 'Lymphocyte']
MARK_ALL = {
    'Epithelial': ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'KRT13', 'KRT17', 'KRT20', 'KRT7', 'ELF3'],
    'Fibroblast': ['COL1A1', 'COL1A2', 'COL3A1', 'FAP', 'ACTA2', 'PDGFRB', 'POSTN', 'LUM', 'DCN'],
    'Endothelial': ['PECAM1', 'VWF', 'CDH5', 'CLDN5', 'FLT1', 'EMCN', 'RAMP2'],
    'Myeloid': ['CD68', 'CD163', 'C1QA', 'C1QB', 'CSF1R', 'ITGAM', 'AIF1', 'TYROBP'],
    'Lymphocyte': ['PTPRC', 'CD3D', 'CD3E', 'CD2', 'CD8A', 'IL7R', 'CD52', 'TRBC1'],
}
MARK_CLEAN = {  # 预先剔除落在任一程序基因集内的条目
    'Epithelial': ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'KRT13', 'KRT17', 'KRT20', 'KRT7', 'ELF3'],
    'Fibroblast': ['LUM', 'DCN', 'COL3A1'],
    'Endothelial': ['EMCN', 'RAMP2', 'CDH5'],
    'Myeloid': ['CD68', 'C1QA', 'C1QB', 'AIF1', 'ITGAM'],
    'Lymphocyte': ['PTPRC', 'CD3D', 'CD2', 'CD52', 'TRBC1'],
}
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


def zs(lc, genes):
    g = [x for x in genes if x in lc.index]
    s = lc.loc[g].mean(axis=0) if g else pd.Series(np.nan, index=lc.columns)
    sd = s.std(ddof=0)
    return (s - s.mean()) / (sd if sd and sd > 0 else 1.0)


def comp_index(lc, mark):
    comp = pd.DataFrame({c: zs(lc, mark[c]) for c in COMPARTMENTS})
    v = comp.values
    e = np.exp(v - v.max(axis=1, keepdims=True))
    share = pd.DataFrame(e / e.sum(axis=1, keepdims=True), index=lc.columns, columns=COMPARTMENTS)
    return comp, share, share['Fibroblast'] + share['Endothelial'], share['Myeloid'] + share['Lymphocyte']


def vdec(D, y, blocks):
    def r2(cols):
        X = np.column_stack([np.ones(len(D))] + ([D[:, cols]] if len(cols) else []))
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ beta
        return 1 - res @ res / ((y - y.mean()) @ (y - y.mean()))
    allc = [c for v in blocks.values() for c in v]
    full = r2(allc)
    partial = {k: round(float(full - r2([c for kk, v in blocks.items() if kk != k for c in v])), 4) for k in blocks}
    sh = {k: 0.0 for k in blocks}
    for perm in permutations(list(blocks)):
        cur, prev = [], 0.0
        for nm in perm:
            cur = cur + blocks[nm]
            val = r2(cur)
            sh[nm] += val - prev
            prev = val
    n = len(list(permutations(list(blocks))))
    return dict(r2_full=round(float(full), 4), partial_r2=partial,
                shapley={k: round(v / n, 4) for k, v in sh.items()})


def main():
    ov = {g: [k for k, v in GENE_SETS.items() if g in v]
          for g in {x for v in MARK_ALL.values() for x in v}}
    ov = {g: v for g, v in ov.items() if v}
    print('marker 与程序基因集重叠:', json.dumps(ov, ensure_ascii=False, indent=2), flush=True)

    b = pd.read_csv(BULK, index_col=0)
    b.index = b.index.astype(str).str.upper()
    b = b.groupby(level=0).max()
    lc = logcpm(b)
    prog = pd.DataFrame({k: zs(lc, v) for k, v in GENE_SETS.items()})
    st = pd.DataFrame({k: zs(lc, v) for k, v in STATE.items()})
    ifng = zs(lc, IFNG)
    resistance = (prog[['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion']].mean(axis=1)
                  - prog[['immune_effector', 'apm']].mean(axis=1))

    master = pd.read_csv(MASTER)
    idc = 'patient_id' if 'patient_id' in master.columns else master.columns[0]
    master[idc] = master[idc].astype(str)
    master = master.drop_duplicates(subset=[idc]).set_index(idc).reindex(lc.columns)
    resp = pd.to_numeric(master['response'].map({'CR': 1, 'PR': 1, 'SD': 0, 'PD': 0}), errors='coerce') \
        if 'response' in master.columns else pd.Series(np.nan, index=lc.columns)

    out = {}
    for tag, mark in [('all_markers', MARK_ALL), ('non_overlapping', MARK_CLEAN)]:
        comp, share, ss, ish = comp_index(lc, mark)
        epi = comp['Epithelial'] - comp[['Fibroblast', 'Endothelial']].mean(axis=1)
        feat = pd.DataFrame({'epi_prom': epi, 'stromal_share': ss, 'immune_share': ish}, index=lc.columns)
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
        D, y = feat.loc[ok].values, resistance.loc[ok].values
        dec = vdec(D, y, blocks)
        okr = ok & resp.notna()
        decr = vdec(feat.loc[okr].values, resp[okr].values, blocks) if okr.sum() > 60 else None
        out[tag] = dict(
            rho_stromal_resistance=round(float(spearmanr(ss, resistance).statistic), 3),
            rho_epiprom_resistance=round(float(spearmanr(epi, resistance).statistic), 3),
            resistance=dec, response=decr,
            markers={k: [g for g in v if g in lc.index] for k, v in mark.items()},
        )
        print(f'\n[{tag}] rho(stromal,resistance)={out[tag]["rho_stromal_resistance"]:.3f} '
              f'rho(epi_prom,resistance)={out[tag]["rho_epiprom_resistance"]:.3f}', flush=True)
        print(f'[{tag}] resistance: {json.dumps(dec, ensure_ascii=False)}', flush=True)
        if decr:
            print(f'[{tag}] response: {json.dumps(decr, ensure_ascii=False)}', flush=True)

    (OUT_M / 's5b_overlap_sensitivity.json').write_text(
        json.dumps(dict(overlap=ov, results=out), ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
