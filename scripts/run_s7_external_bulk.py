# -*- coding: utf-8 -*-
"""S7：外部 bulk 队列验证。

队列：
  GSE176307（BACI，膀胱癌 ICI 治疗，n=88，TPM）——独立 ICI 队列，检验观测层归因是否复现；
  TCGA-BLCA（n=408，无 ICI 信息）——独立平台，检验“组成→耐药分”的结构关系是否复现。
分析：
  1) 相对组成指标（与 IMvigor210 完全同一套 marker 与 softmax 口径）；
  2) 耐药分（九程序 z 分）；
  3) ρ(间质份额, 耐药分) 与遮蔽分数后的 ρ（排定义性循环）；
  4) 四块 Shapley 归因（组成/肿瘤状态/IFN-γ/临床）；
  5) 应答与生存（仅 GSE176307，探索性，事件数少）。
"""
from __future__ import annotations

import json
import sys
from itertools import permutations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, spearmanr

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))
from bladder_ici.features.gene_sets import GENE_SETS  # noqa: E402

OUT_M = ROOT / 'results/metrics'
MARK = {'Epithelial': ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'KRT13', 'KRT17', 'KRT20', 'KRT7', 'ELF3'],
        'Fibroblast': ['COL1A1', 'COL1A2', 'COL3A1', 'FAP', 'ACTA2', 'PDGFRB', 'POSTN', 'LUM', 'DCN'],
        'Endothelial': ['PECAM1', 'VWF', 'CDH5', 'CLDN5', 'FLT1', 'EMCN', 'RAMP2'],
        'Myeloid': ['CD68', 'CD163', 'C1QA', 'C1QB', 'CSF1R', 'ITGAM', 'AIF1', 'TYROBP'],
        'Lymphocyte': ['PTPRC', 'CD3D', 'CD3E', 'CD2', 'CD8A', 'IL7R', 'CD52', 'TRBC1']}
STATE = {'basal': ['KRT5', 'KRT6A', 'KRT6B', 'KRT14', 'KRT15', 'KRT16', 'CD44', 'DSC3'],
         'luminal': ['KRT13', 'KRT17', 'KRT20', 'PPARG', 'UPK1A', 'UPK2', 'FOXA1', 'GATA3', 'XBP1'],
         'emt_cdh12': ['CDH12', 'VIM', 'ZEB1', 'SNAI2', 'TWIST1', 'CDH2', 'FN1'],
         'cycling': ['MKI67', 'TOP2A', 'CCNB1', 'CDC20', 'BUB1', 'UBE2C', 'CDK1', 'RRM2']}
IFNG = ['IFNG', 'CXCL9', 'CXCL10', 'CXCL11', 'STAT1', 'IDO1', 'HLA-DRA', 'CD274',
        'LAG3', 'GZMB', 'CTLA4', 'TIGIT', 'CXCR6']
ALL_MARK = {g for v in MARK.values() for g in v}


def load(path, log_base='log2'):
    df = pd.read_csv(path, index_col=0)
    df.index = df.index.astype(str).str.upper()
    df = df.groupby(level=0).max()
    df = df[~df.index.duplicated()]
    return np.log2(df + 1.0) if log_base == 'log2' else np.log1p(df)


def score(lc, genes):
    g = [x for x in genes if x in lc.index]
    if not g:
        return pd.Series(np.nan, index=lc.columns)
    s = lc.loc[g].mean(axis=0)
    sd = s.std(ddof=0)
    return (s - s.mean()) / (sd if sd and sd > 0 else 1.0)


def comp_index(lc):
    comp = pd.DataFrame({c: score(lc, MARK[c]) for c in MARK})
    v = comp.values
    e = np.exp(v - v.max(axis=1, keepdims=True))
    share = pd.DataFrame(e / e.sum(axis=1, keepdims=True), index=lc.columns, columns=list(MARK))
    return comp, share


def vdec(D, y, blocks):
    def r2(cols):
        X = np.column_stack([np.ones(len(D))] + ([D[:, cols]] if len(cols) else []))
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ beta
        return 1 - res @ res / ((y - y.mean()) @ (y - y.mean()))
    allc = [c for v in blocks.values() for c in v]
    full = r2(allc)
    partial = {k: round(float(full - r2([c for kk, v in blocks.items() if kk != k for c in v])), 4)
               for k in blocks}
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


def analyse(name, lc, extra: pd.DataFrame | None, with_clinical=True):
    comp, share = comp_index(lc)
    epi_prom = comp['Epithelial'] - comp[['Fibroblast', 'Endothelial']].mean(axis=1)
    ss = share['Fibroblast'] + share['Endothelial']
    ish = share['Myeloid'] + share['Lymphocyte']
    prog = pd.DataFrame({k: score(lc, v) for k, v in GENE_SETS.items()})
    st = pd.DataFrame({k: score(lc, v) for k, v in STATE.items()})
    ifng = score(lc, IFNG)
    resistance = (prog[['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion']].mean(axis=1)
                  - prog[['immune_effector', 'apm']].mean(axis=1))

    masked = {k: [g for g in v if g not in ALL_MARK] for k, v in GENE_SETS.items()}
    prog_m = pd.DataFrame({k: score(lc, v) for k, v in masked.items()})
    res_m = (prog_m[['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion']].mean(axis=1)
             - prog_m[['immune_effector', 'apm']].mean(axis=1))

    feat = pd.DataFrame({'epi_prom': epi_prom, 'stromal_share': ss, 'immune_share': ish}, index=lc.columns)
    for c in st.columns:
        feat[f'tumour_{c}'] = st[c]
    feat['ifng_program'] = ifng
    clin_cols = []
    if extra is not None:
        ex = extra.reindex(lc.columns)
        for c in ['tmb', 'pdl1_ic']:
            if c in ex.columns:
                feat[c] = pd.to_numeric(ex[c], errors='coerce')
                clin_cols.append(c)
    lab = list(feat.columns)
    blocks = {'composition': [lab.index('epi_prom'), lab.index('stromal_share'), lab.index('immune_share')],
              'tumour_state': [lab.index(f'tumour_{c}') for c in st.columns],
              'ifng': [lab.index('ifng_program')]}
    if with_clinical and clin_cols:
        blocks['clinical'] = [lab.index(c) for c in clin_cols]
    ok = feat.notna().all(axis=1)
    dec = vdec(feat.loc[ok].values, resistance.loc[ok].values, blocks)

    out = dict(cohort=name, n=int(lc.shape[1]),
               rho_stromal=round(float(spearmanr(ss, resistance).statistic), 3),
               rho_stromal_masked=round(float(spearmanr(ss, res_m).statistic), 3),
               rho_epiprom=round(float(spearmanr(epi_prom, resistance).statistic), 3),
               masked_vs_original=round(float(spearmanr(res_m, resistance).statistic), 4),
               decomposition=dec,
               comp_quantiles={f'p{q}': round(float(v), 4) for q, v in
                               zip([5, 25, 50, 75, 95], np.percentile(ss, [5, 25, 50, 75, 95]))})
    if extra is not None and 'resp_bin' in extra.columns:
        resp = pd.to_numeric(extra.reindex(lc.columns)['resp_bin'], errors='coerce')
        okr = ok & resp.notna()
        if okr.sum() > 50 and resp[okr].nunique() > 1:
            out['response_decomposition'] = vdec(feat.loc[okr].values, resp[okr].values, blocks)
            q = epi_prom.quantile([1 / 3, 2 / 3]).values
            lab3 = pd.cut(epi_prom, [-np.inf, q[0], q[1], np.inf], labels=['low', 'mid', 'high'])
            tab = pd.crosstab(lab3, resp)
            strat = {}
            for k in tab.index:
                n = int(tab.loc[k].sum())
                r = int(tab.loc[k].get(1, 0)) if 1 in tab.columns else 0
                strat[str(k)] = dict(n=n, resp=round(r / n, 3))
            out['stratification'] = strat
            if tab.shape[1] == 2 and tab.shape[0] == 3:
                t = chi2_contingency(tab.values)
                out['strat_chi2'] = dict(chi2=round(float(t[0]), 3), p=round(float(t[1]), 4))
            out['n_response'] = int(okr.sum())
            out['resp_rate'] = round(float(resp[okr].mean()), 3)
    return out, dict(resistance=resistance, epi_prom=epi_prom, stromal_share=ss, share=share)


def logrank(t, e, g):
    """两组 log-rank，返回 chi2 与 p。"""
    t = np.asarray(t, float)
    e = np.asarray(e, float)
    g = np.asarray(g, bool)
    order = np.argsort(t)
    t, e, g = t[order], e[order], g[order]
    times = np.unique(t[e == 1])
    O1 = E1 = V = 0.0
    for tt in times:
        at = t >= tt
        n = at.sum()
        n1 = (at & g).sum()
        d = ((t == tt) & (e == 1)).sum()
        d1 = ((t == tt) & (e == 1) & g).sum()
        if n <= 1:
            continue
        O1 += d1
        E1 += d * n1 / n
        V += d * (n1 / n) * (1 - n1 / n) * (n - d) / (n - 1)
    if V <= 0:
        return None
    chi = (O1 - E1) ** 2 / V
    from scipy.stats import chi2 as chi2dist
    return dict(chi2=round(float(chi), 3), p=round(float(chi2dist.sf(chi, 1)), 4))


def main():
    res = {}

    # ---------------- GSE176307（ICI） ----------------
    lc = load(ROOT / 'data/raw/GSE176307/expression.csv')
    lab = pd.read_csv(ROOT / 'data/raw/GSE176307/labels.csv').set_index('patient_id')
    bio = pd.read_csv(ROOT / 'data/raw/GSE176307/biomarkers.csv').set_index('patient_id')
    extra = lab.join(bio, how='left')
    extra['resp_bin'] = pd.to_numeric(extra['response'], errors='coerce')
    common = [c for c in lc.columns if c in extra.index]
    lc = lc[common]
    o, d = analyse('GSE176307 (BACI, ICI)', lc, extra)
    os_t = pd.to_numeric(extra.reindex(lc.columns)['os_months'], errors='coerce')
    os_e = pd.to_numeric(extra.reindex(lc.columns)['os_event'], errors='coerce')
    if os_t.notna().sum() > 50:
        lr = logrank(os_t.values, os_e.values, (d['resistance'] > d['resistance'].median()).values)
        o['logrank_resistance_high_vs_low'] = lr
        lr2 = logrank(os_t.values, os_e.values, (d['epi_prom'] < d['epi_prom'].median()).values)
        o['logrank_epiprom_low_vs_high'] = lr2
    res['GSE176307'] = o
    print(json.dumps(o, ensure_ascii=False, indent=2), flush=True)

    # ---------------- TCGA-BLCA（非 ICI） ----------------
    lc2 = load(ROOT / 'data/raw/TCGA_BLCA/expression.csv')
    o2, d2 = analyse('TCGA-BLCA', lc2, None, with_clinical=False)
    res['TCGA_BLCA'] = o2
    print(json.dumps(o2, ensure_ascii=False, indent=2), flush=True)

    # ---------------- IMvigor210（对照，从已算结果读） ----------------
    s5 = json.loads((OUT_M / 's5_attribution.json').read_text(encoding='utf-8'))
    s5d = json.loads((OUT_M / 's5d_circularity.json').read_text(encoding='utf-8'))
    res['IMvigor210'] = dict(cohort='IMvigor210 (reference)', n=348,
                             rho_stromal=s5d['rho']['stromal_original'],
                             rho_stromal_masked=s5d['rho']['stromal_masked'],
                             rho_epiprom=s5d['rho']['epiprom_original'],
                             masked_vs_original=s5d['rho']['masked_vs_original'],
                             decomposition=s5['resistance_decomposition'],
                             response_decomposition=s5['response_decomposition'])

    (OUT_M / 's7_external_validation.json').write_text(json.dumps(res, ensure_ascii=False, indent=2),
                                                       encoding='utf-8')
    rows = []
    for k, v in res.items():
        dec = v.get('decomposition', {})
        rows.append(dict(cohort=v['cohort'], n=v['n'], rho_stromal=v.get('rho_stromal'),
                         rho_stromal_masked=v.get('rho_stromal_masked'),
                         rho_epiprom=v.get('rho_epiprom'),
                         R2=dec.get('r2_full'),
                         shapley=json.dumps(dec.get('shapley', {}), ensure_ascii=False)))
    tab = pd.DataFrame(rows)
    tab.to_csv(OUT_M / 's7_external_validation.csv', index=False, encoding='utf-8-sig')
    print(tab.to_string(index=False))


if __name__ == '__main__':
    main()
