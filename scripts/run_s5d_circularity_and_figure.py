# -*- coding: utf-8 -*-
"""S5d：循环性终检（masked-score）+ 总图。

做法：把组成 marker 基因从九个程序基因集中剔除，用剩下的基因重算耐药分（masked score），
再算它与组成指标的相关与分解。若相关依旧，说明“组成主导”不是定义性循环。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))
from bladder_ici.features.gene_sets import GENE_SETS  # noqa: E402

OUT_M = ROOT / 'results/metrics'
OUT_F = ROOT / 'outputs/figures'
BULK = ROOT / 'data/raw/IMvigor210/expression.csv'

MARK = {'Epithelial': ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'KRT13', 'KRT17', 'KRT20', 'KRT7', 'ELF3'],
        'Fibroblast': ['COL1A1', 'COL1A2', 'COL3A1', 'FAP', 'ACTA2', 'PDGFRB', 'POSTN', 'LUM', 'DCN'],
        'Endothelial': ['PECAM1', 'VWF', 'CDH5', 'CLDN5', 'FLT1', 'EMCN', 'RAMP2'],
        'Myeloid': ['CD68', 'CD163', 'C1QA', 'C1QB', 'CSF1R', 'ITGAM', 'AIF1', 'TYROBP'],
        'Lymphocyte': ['PTPRC', 'CD3D', 'CD3E', 'CD2', 'CD8A', 'IL7R', 'CD52', 'TRBC1']}


def logcpm(df):
    return np.log2(df.div(np.maximum(df.sum(axis=0), 1), axis=1) * 1e6 + 1.0)


def score(lc, genes):
    g = [x for x in genes if x in lc.index]
    s = lc.loc[g].mean(axis=0) if g else pd.Series(np.nan, index=lc.columns)
    sd = s.std(ddof=0)
    return (s - s.mean()) / (sd if sd and sd > 0 else 1.0)


def main():
    b = pd.read_csv(BULK, index_col=0)
    b.index = b.index.astype(str).str.upper()
    lc = logcpm(b.groupby(level=0).max())
    coord = pd.read_csv(OUT_M / 'bulk_relative_composition_s5.csv', dtype={'patient_id': str})
    coord = coord.set_index('patient_id').reindex([str(c) for c in lc.columns])
    coord.index = lc.columns
    for c in ['epi_prom', 'stromal_share', 'immune_share', 'resistance', 'resp_bin']:
        if c in coord.columns:
            coord[c] = pd.to_numeric(coord[c], errors='coerce')
    print('reindex missing:', int(coord['resistance'].isna().sum()), flush=True)

    markers = {g for v in MARK.values() for g in v}
    masked = {k: [g for g in v if g not in markers] for k, v in GENE_SETS.items()}
    dropped = {k: sorted(set(v) & markers) for k, v in GENE_SETS.items()}
    prog_m = pd.DataFrame({k: score(lc, v) for k, v in masked.items()})
    res_masked = (prog_m[['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion']].mean(axis=1)
                  - prog_m[['immune_effector', 'apm']].mean(axis=1))
    prog_o = pd.DataFrame({k: score(lc, v) for k, v in GENE_SETS.items()})
    res_orig = (prog_o[['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion']].mean(axis=1)
                - prog_o[['immune_effector', 'apm']].mean(axis=1))

    rho = dict(
        masked_vs_original=round(float(spearmanr(res_masked, res_orig).statistic), 4),
        stromal_masked=round(float(spearmanr(coord['stromal_share'], res_masked).statistic), 3),
        epiprom_masked=round(float(spearmanr(coord['epi_prom'], res_masked).statistic), 3),
        stromal_original=round(float(spearmanr(coord['stromal_share'], res_orig).statistic), 3),
        epiprom_original=round(float(spearmanr(coord['epi_prom'], res_orig).statistic), 3),
        dropped_genes=dropped,
    )
    print(json.dumps(rho, ensure_ascii=False, indent=2), flush=True)

    # 分位分层：耐药分在组成三分位内的离散度（看是否主要由组成决定）
    q = coord['epi_prom'].quantile([1 / 3, 2 / 3]).values
    lab3 = pd.cut(coord['epi_prom'], [-np.inf, q[0], q[1], np.inf], labels=['low', 'mid', 'high'])
    strat = {k: dict(n=int((lab3 == k).sum()),
                     resp=round(float(coord.loc[lab3 == k, 'resp_bin'].mean()), 3),
                     res_med=round(float(coord.loc[lab3 == k, 'resistance'].median()), 3),
                     res_sd=round(float(coord.loc[lab3 == k, 'resistance'].std()), 3))
             for k in ['low', 'mid', 'high']}
    print('stratified:', json.dumps(strat, ensure_ascii=False), flush=True)

    (OUT_M / 's5d_circularity.json').write_text(json.dumps(dict(rho=rho, strat=strat), ensure_ascii=False, indent=2),
                                               encoding='utf-8')

    # ---- 总图 ----
    s5 = json.loads((OUT_M / 's5_attribution.json').read_text(encoding='utf-8'))
    sh_r = s5['resistance_decomposition']['shapley']
    sh_p = s5['response_decomposition']['shapley']
    pv = s5['proxy_validation']

    fig, ax = plt.subplots(2, 2, figsize=(12.5, 9.2))
    a = ax[0, 0]
    keys = ['epi_share', 'stromal_share', 'immune_share']
    names = ['epithelial', 'stromal', 'immune']
    vals = [pv['epi_share_vs_truth'], pv['stromal_share_vs_truth'], pv['immune_share_vs_truth']]
    a.bar(names, vals, color=['#4C72B0', '#DD8452', '#55A868'])
    for i, v in enumerate(vals):
        a.text(i, v + 0.02, f'{v:.3f}', ha='center', fontsize=10)
    a.axhline(0.85, ls='--', c='r', lw=1)
    a.set_ylim(0, 1.08)
    a.set_ylabel('Spearman vs true fraction')
    a.set_title('A  relative composition index validated on pseudo-bulk (n=300)', fontsize=11)

    a = ax[0, 1]
    a.scatter(coord['stromal_share'], coord['resistance'], s=16, alpha=0.55, c='#4C72B0')
    z = np.polyfit(coord['stromal_share'], coord['resistance'], 1)
    xs = np.linspace(coord['stromal_share'].min(), coord['stromal_share'].max(), 50)
    a.plot(xs, np.polyval(z, xs), 'r-', lw=1.5)
    a.set_xlabel('stromal share (relative index)')
    a.set_ylabel('resistance score')
    a.set_title(f"B  IMvigor210 (n={len(coord)}): $\\rho$={rho['stromal_original']:.3f} "
                f"(masked score $\\rho$={rho['stromal_masked']:.3f})", fontsize=11)

    a = ax[1, 0]
    order = ['composition', 'ifng', 'tumour_state', 'clinical']
    lab = ['composition', 'IFN-$\\gamma$', 'tumour state', 'clinical']
    x = np.arange(len(order))
    a.bar(x - 0.2, [sh_r[k] for k in order], 0.4, label='resistance score ($R^2$=%.2f)' % s5['resistance_decomposition']['r2_full'])
    a.bar(x + 0.2, [sh_p[k] for k in order], 0.4, label='response ($R^2$=%.2f)' % s5['response_decomposition']['r2_full'])
    a.set_xticks(x)
    a.set_xticklabels(lab, fontsize=9)
    a.set_ylabel('Shapley $R^2$ share')
    a.legend(fontsize=8)
    a.set_title('C  observed-layer attribution', fontsize=11)

    a = ax[1, 1]
    ks = ['low', 'mid', 'high']
    a.bar(ks, [strat[k]['resp'] for k in ks], color='#55A868', alpha=0.8, label='response rate')
    a.set_ylabel('response rate')
    a.set_ylim(0, 0.45)
    for i, k in enumerate(ks):
        a.text(i, strat[k]['resp'] + 0.01, f"{strat[k]['resp']:.2f}\nn={strat[k]['n']}", ha='center', fontsize=9)
    a.set_title('D  response by epithelial-prominence tercile', fontsize=11)
    a.set_xlabel('epithelial prominence (low -> high)')
    plt.tight_layout()
    p = OUT_F / 'fig_s5_observed_attribution.png'
    plt.savefig(p, dpi=200)
    print('figure saved', p, flush=True)


if __name__ == '__main__':
    main()
