# -*- coding: utf-8 -*-
"""在 GSE222315 上复跑 v2 四因素全因子设计（第三个队列）。

与 run_cohort_v2 完全同一套设计、同一套打分与归因代码，唯一差别是输入来自
build_gse222315_object.py 产出的 npz（无 h5ad、注释为 marker 打分法）。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))

from run_factorial_composition import (  # noqa: E402
    GENE_SETS, STATE_MARKERS, RES_PROGRAMS, RESP_PROGRAMS,
    build_pools, epithelial_state, score_row, resistance, logcpm_rows, ssgsea_block,
    SEED, N_CELLS,
)
from run_factorial_composition_v2 import (  # noqa: E402
    P_LEVELS as P_DEFAULT, N_REP, ARCH, build_design, r2_of, r2_subset, shapley_k, group_split, effect_sizes,
)

# 允许通过环境变量改写上皮占比网格（覆盖实测分布下界），并给输出加后缀
P_GRID = [float(x) for x in os.environ.get('P_GRID', '').split(',') if x.strip()] or P_DEFAULT
SUFFIX = os.environ.get('RUN_SUFFIX', '')
P_LEVELS = P_GRID

OUT_M = ROOT / 'results/metrics'
NPZ = ROOT / 'data/processed/gse222315_counts.npz'
NAME = 'GSE222315'


def run():
    z = np.load(NPZ, allow_pickle=True)
    M = csr_matrix((z['data'], z['indices'], z['indptr']),
                   shape=(len(z['indptr']) - 1, len(z['genes'])))
    genes = [str(g) for g in z['genes']]
    lib = z['lib'].astype(np.float64)
    ct = z['celltype'].astype(int)
    ct_names = [str(x) for x in z['celltype_names']]
    smp = z['sample'].astype(int)
    smp_names = [str(x) for x in z['sample_names']]

    epi, pools = build_pools(ct, ct_names)
    # 仅保留设计中用到的四类非上皮池
    pools = {k: v for k, v in pools.items() if k in ('fibroblast', 'endothelial', 'myeloid', 'lymphoid')}
    n_by = {k: int(len(v)) for k, v in pools.items()}
    tot = sum(n_by.values())
    obs_w = {k: n_by[k] / tot for k in n_by}
    print(f'epithelial {len(epi)}, pools {n_by}', flush=True)

    # 真实样本组成（校正“真实组织区间”的说法）
    rows = []
    for si, s in enumerate(smp_names):
        m = smp == si
        if m.sum() < 100:
            continue
        vc = pd.Series([ct_names[i] for i in ct[m]]).value_counts()
        n_epi = int(vc.get('Epithelial', 0))
        rows.append(dict(sample=s, n_cells=int(m.sum()), epi_frac=round(n_epi / m.sum(), 4)))
    comp = pd.DataFrame(rows)
    comp.to_csv(OUT_M / 'gse222315_sample_composition.csv', index=False, encoding='utf-8-sig')
    print(f'observed epithelial fraction: min {comp.epi_frac.min():.3f} '
          f'median {comp.epi_frac.median():.3f} max {comp.epi_frac.max():.3f}', flush=True)

    state_idx, _ = epithelial_state(M, lib, genes, epi)
    eff_cols = [genes.index(g) for g in GENE_SETS['immune_effector'] if g in genes]
    eff = np.asarray(M[np.ix_(epi, eff_cols)].sum(axis=1)).ravel() / len(eff_cols)
    eff = np.log2(eff / np.maximum(lib[epi], 1) * 1e6 + 1.0)
    # 秩分位分档（该队列稀疏，存在大量并列零值，quantile 边界会把 0 全归入 T2）
    rank = np.empty(len(eff), dtype=np.int64)
    rank[np.argsort(eff, kind='stable')] = np.arange(len(eff))
    tert = np.minimum((rank * 3) // len(eff), 2)
    print(f'tertile sizes {np.bincount(tert)}', flush=True)

    arch_w = {}
    for a, w in ARCH.items():
        base = obs_w if w is None else {k: v for k, v in w.items() if k in n_by}
        miss = sum(v for k, v in base.items() if k not in n_by)
        if miss > 0 and w is not None:
            for k in obs_w:
                if k not in base:
                    base[k] = obs_w[k] * miss
        s = sum(base.values())
        arch_w[a] = {k: v / s for k, v in base.items() if v > 0}

    rng = np.random.default_rng(SEED)
    states = list(STATE_MARKERS.keys())
    recs, pbs, missing = [], [], []

    def draw(pool, k):
        return rng.choice(pool, size=k, replace=(k > len(pool)))

    for p in P_LEVELS:
        for a, w in arch_w.items():
            for si, sname in enumerate(states):
                for t in range(3):
                    cell = epi[(state_idx == si) & (tert == t)]
                    if len(cell) < 100:
                        missing.append(dict(p=p, arch=a, state=sname, ifng=f'T{t + 1}', pool_n=int(len(cell))))
                        continue
                    for rep in range(N_REP):
                        k_epi = int(round(N_CELLS * p))
                        idxs = [draw(cell, k_epi)]
                        k_non = N_CELLS - k_epi
                        for pool, ww in w.items():
                            k = int(round(k_non * ww))
                            if k > 0:
                                idxs.append(draw(pools[pool], k))
                        idx = np.concatenate(idxs)
                        cnt = np.asarray(M[idx].sum(axis=0)).ravel().astype(np.float64)
                        lg = logcpm_rows(cnt, float(lib[idx].sum()))
                        sc = score_row(lg, genes, GENE_SETS)
                        row = dict(cohort=NAME, p=p, arch=a, state=sname, ifng=f'T{t + 1}', rep=rep,
                                   n_cells=len(idx), **{k: round(v, 6) for k, v in sc.items()})
                        row['resistance'] = round(resistance(sc), 6)
                        recs.append(row)
                        pbs.append(lg)
    df = pd.DataFrame(recs)
    print(f'sims {len(df)}, conditions {df.groupby(["p","arch","state","ifng"]).ngroups}, '
          f'missing {len(missing)}', flush=True)

    pb = np.vstack(pbs).T
    es = ssgsea_block(pb, genes)
    if len(es):
        aa = [c for c in RES_PROGRAMS if c in es.columns]
        bb = [c for c in RESP_PROGRAMS if c in es.columns]
        df['resistance_ssgsea'] = (es[aa].mean(axis=1) - es[bb].mean(axis=1)).values
    df.to_csv(OUT_M / 'factorial_v3_gse222315_sims.csv', index=False, encoding='utf-8-sig')

    res = {}
    for col in ['resistance', 'resistance_ssgsea']:
        if col not in df.columns:
            continue
        g = df.dropna(subset=[col])
        X, blocks = build_design(g, ['p', 'arch', 'state', 'ifng'])
        y = g[col].values
        groups = g.groupby(['p', 'arch', 'state', 'ifng']).indices
        phi, cache, boot = shapley_k(X, blocks, y, ['p', 'arch', 'state', 'ifng'], B=500, rows_groups=groups)
        total = sum(phi.values())
        gs = group_split(X, blocks, y)
        summ = dict(cohort=NAME, scoring=col, n_sims=int(len(g)),
                    R2_full=round(r2_of(X, y), 4),
                    groupR2_comp=round(gs['r_comp_only'], 4), groupR2_tumor=round(gs['r_tumor_only'], 4),
                    group_shapley_comp=round(gs['shapley_comp'], 4),
                    group_shapley_tumor=round(gs['shapley_tumor'], 4),
                    group_share_comp=round(gs['shapley_comp'] / (gs['shapley_comp'] + gs['shapley_tumor']), 4),
                    ratio_comp_over_tumor=round(gs['shapley_comp'] / gs['shapley_tumor'], 3),
                    four_factor={k: round(v / total, 4) for k, v in phi.items()},
                    four_factor_ci={k: [round(float(np.nanpercentile(boot[k], 2.5)), 4),
                                        round(float(np.nanpercentile(boot[k], 97.5)), 4)]
                                    for k in phi})
        summ['pass_threshold'] = bool(summ['group_share_comp'] >= 0.50 and
                                     summ['ratio_comp_over_tumor'] >= 1.5)
        res[col] = summ
        print(json.dumps(summ, ensure_ascii=False), flush=True)

    eff = effect_sizes(df)
    pd.DataFrame(eff).to_csv(OUT_M / 'factorial_v3_gse222315_effect_sizes.csv', index=False,
                             encoding='utf-8-sig')
    meta = dict(cohort=NAME, n_epithelial=int(len(epi)), non_epi_pools=n_by,
                observed_nonepi_weights={k: round(v, 4) for k, v in obs_w.items()},
                arch_weights_used={k: {kk: round(vv, 3) for kk, vv in v.items()} for k, v in arch_w.items()},
                grid_missing=missing, n_sims=int(len(df)),
                annotation='marker-score argmax (5 compartments), margin>=0.15',
                note='对 GSE135337 缺失的 CAF/内皮在本队列可通过 fibroblast/endothelial 池直接体现')
    (OUT_M / 'factorial_v3_gse222315_verdict.json').write_text(
        json.dumps(dict(results=res, meta=meta), ensure_ascii=False, indent=2), encoding='utf-8')
    print(pd.DataFrame(eff).to_string(index=False), flush=True)
    print(json.dumps(meta, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    run()
