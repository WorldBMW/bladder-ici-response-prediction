# -*- coding: utf-8 -*-
"""S7b：用 GEO 官方标准化矩阵复核 BACI 结论，并核对本地版本的一致性。

同时确认队列规模（GEO 上 GSE176307 的 RNA-seq 实际为 88 例）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT / 'scripts'))
from run_s7_external_bulk import analyse, load  # noqa: E402

OUT_M = ROOT / 'results/metrics'
OFF = ROOT / 'data/raw/GSE176307_full/GSE176307_BACI_log_trans_normalized_RNAseq.csv.gz'
LOC = ROOT / 'data/raw/GSE176307/expression.csv'

local = pd.read_csv(LOC, index_col=0)
local.index = local.index.astype(str).str.upper()
local = local.groupby(level=0).max()

off = pd.read_csv(OFF, index_col=0)
off.index = off.index.astype(str).str.strip()
off.columns = [c.upper() for c in off.columns]
off = off.groupby(level=0).max()

common_s = [s for s in local.columns if s in off.index]
common_g = [g for g in off.columns if g in local.index]
print(f'local {local.shape}, official {off.shape}, common samples {len(common_s)}, genes {len(common_g)}')

A = local.loc[common_g, common_s].values
B = off.loc[common_s, common_g].values.T
rho_flat = spearmanr(A.ravel(), B.ravel()).statistic
rho_per_gene = np.array([spearmanr(a, b).statistic for a, b in zip(A, B)])
print(f'spearman(local, official) flattened {rho_flat:.3f}; '
      f'per-gene median {np.nanmedian(rho_per_gene):.3f} (min {np.nanmin(rho_per_gene):.3f})')

# 用官方矩阵重跑（列=样本，值已是 log 归一化，直接 z 分即可）
lc = off[common_g].T  # 样本 x 基因
lc.index = lc.index.astype(str)
lab = pd.read_csv(ROOT / 'data/raw/GSE176307/labels.csv').set_index('patient_id')
bio = pd.read_csv(ROOT / 'data/raw/GSE176307/biomarkers.csv').set_index('patient_id')
extra = lab.join(bio, how='left')
extra['resp_bin'] = pd.to_numeric(extra['response'], errors='coerce')
keep = [s for s in lc.columns if s in extra.index]
lc = lc[keep]
o, d = analyse('GSE176307 official matrix', lc, extra)
print(json.dumps(o, ensure_ascii=False, indent=2))

prev = json.loads((OUT_M / 's7_external_validation.json').read_text(encoding='utf-8'))['GSE176307']
cmp = pd.DataFrame([
    dict(version='local expression.csv', n=prev['n'], rho=prev['rho_stromal'],
         rho_masked=prev['rho_stromal_masked'], comp_share=prev['decomposition']['shapley']['composition'],
         resp_comp=prev.get('response_decomposition', {}).get('shapley', {}).get('composition'),
         strat_p=prev.get('strat_chi2', {}).get('p')),
    dict(version='GEO normalized', n=o['n'], rho=o['rho_stromal'],
         rho_masked=o['rho_stromal_masked'], comp_share=o['decomposition']['shapley']['composition'],
         resp_comp=o.get('response_decomposition', {}).get('shapley', {}).get('composition'),
         strat_p=o.get('strat_chi2', {}).get('p')),
])
print(cmp.to_string(index=False))
cmp.to_csv(OUT_M / 's7b_baci_version_comparison.csv', index=False, encoding='utf-8-sig')
(OUT_M / 's7b_official_rerun.json').write_text(
    json.dumps(dict(cohort_size=dict(local=int(local.shape[1]), official=int(off.shape[0]),
                                     geo_reported='88 RNA-seq samples (GSE176307)'),
                    concordance=dict(flattened=round(float(rho_flat), 3),
                                     per_gene_median=round(float(np.nanmedian(rho_per_gene)), 3)),
                    official=o), ensure_ascii=False, indent=2), encoding='utf-8')
