# -*- coding: utf-8 -*-
"""组成扰动 v2：把“组织构成”从一个标量（上皮占比 p）扩展为两维组成坐标。

v1 的问题：只调上皮总量，间质:免疫配比固定为观测值。真实 bulk 的组成变异
主要来自同一上皮占比下间质型与免疫型肿瘤的差别，v1 系统性低估了组成轴。

v2 设计（全因子，4 因素）：
  A 上皮占比 p     ∈ {0.15, 0.30, 0.50, 0.70}（限定实测组织区间）
  B 组成原型 arch  ∈ {immune_hot, balanced, stroma_rich}（非上皮部分的间质:免疫配比）
  C 肿瘤细胞身份   ∈ {basal, luminal, emt_cdh12, cycling}
  D 肿瘤 IFN-γ     ∈ {T1, T2, T3}（上皮内 immune_effector 三分位）
  4 × 3 × 4 × 3 = 144 条件 × 10 次重复 = 1,440 伪 bulk／队列

统计：
  1) 两轴分组 Shapley：组成轴 = {A, B}，肿瘤轴 = {C, D}（2 组精确 Shapley）
  2) 四因素精确 Shapley R²（16 个子模型）
  3) 条件内 cluster bootstrap（500 次）
  4) 效应量表：各因素逐级跨度对应的分数变化（原始单位与队列内 SD）
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))

from run_factorial_composition import (  # noqa: E402
    GENE_SETS, STATE_MARKERS, RES_PROGRAMS, RESP_PROGRAMS, COHORTS,
    read_selected_counts, cat_codes, build_pools, epithelial_state,
    score_row, resistance, logcpm_rows, ssgsea_block, SEED, N_CELLS,
)

OUT_M = ROOT / 'results' / 'metrics'
OUT_M.mkdir(parents=True, exist_ok=True)

P_LEVELS = [0.15, 0.30, 0.50, 0.70]
N_REP = 10
ARCH = {
    'immune_hot': dict(myeloid=0.35, lymphoid=0.60, fibroblast=0.03, endothelial=0.02, stromal_other=0.0),
    'balanced': None,  # 用该队列观测权重
    'stroma_rich': dict(myeloid=0.22, lymphoid=0.10, fibroblast=0.54, endothelial=0.14, stromal_other=0.0),
}


def run_cohort_v2(name, cfg):
    path = cfg['path']
    with h5py.File(path, 'r') as f:
        codes, ct_names = cat_codes(f, cfg['ct_key'])
    genes = sorted({g for gs in GENE_SETS.values() for g in gs}
                   | {g for gs in STATE_MARKERS.values() for g in gs}
                   | {'EPCAM', 'KRT8', 'KRT18', 'KRT19'})
    M, lib, sel = read_selected_counts(path, genes)

    epi, pools = build_pools(codes, ct_names)
    n_by = {k: int(len(v)) for k, v in pools.items() if len(v) > 0}
    tot = sum(n_by.values())
    obs_w = {k: n_by[k] / tot for k in n_by}

    state_idx, _ = epithelial_state(M, lib, sel, epi)
    eff_cols = [sel.index(g) for g in GENE_SETS['immune_effector'] if g in sel]
    eff = M[np.ix_(epi, eff_cols)].dot(np.ones(len(eff_cols))) / len(eff_cols)
    eff = np.log2(eff / np.maximum(lib[epi], 1) * 1e6 + 1.0)
    # 秩分位分档：稀疏数据里存在大量并列零值，quantile 边界会把 0 全归入 T2，导致 T1 池为空
    rk = np.empty(len(eff), dtype=np.int64)
    rk[np.argsort(eff, kind='stable')] = np.arange(len(eff))
    tert = np.minimum((rk * 3) // len(eff), 2)
    print(f'[{name}] tertile sizes {np.bincount(tert)}', flush=True)

    # 组成原型映射到当期队列实际存在的池，并归一化
    arch_w = {}
    for a, w in ARCH.items():
        base = obs_w if w is None else {k: v for k, v in w.items() if k in n_by}
        miss = sum(v for k, v in base.items() if k not in n_by)
        if miss > 0 and w is not None:  # 缺失池按观测比例补回
            for k in obs_w:
                if k not in base:
                    base[k] = obs_w[k] * miss
        s = sum(base.values())
        arch_w[a] = {k: v / s for k, v in base.items() if v > 0}

    rng = np.random.default_rng(SEED)
    states = list(STATE_MARKERS.keys())
    recs, pbs = [], []
    missing = []

    def draw(pool, k):
        return rng.choice(pool, size=k, replace=(k > len(pool)))

    for p in P_LEVELS:
        for a, w in arch_w.items():
            for si, sname in enumerate(states):
                for t in range(3):
                    cell = epi[(state_idx == si) & (tert == t)]
                    if len(cell) < 100:
                        missing.append(dict(p=p, arch=a, state=sname, ifng=f'T{t + 1}',
                                            pool_n=int(len(cell))))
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
                        cnt = M[idx].sum(axis=0).astype(np.float64)
                        lg = logcpm_rows(cnt, float(lib[idx].sum()))
                        sc = score_row(lg, sel, GENE_SETS)
                        row = dict(cohort=name, p=p, arch=a, state=sname, ifng=f'T{t + 1}',
                                   rep=rep, n_cells=len(idx),
                                   **{k: round(v, 6) for k, v in sc.items()})
                        row['resistance'] = round(resistance(sc), 6)
                        recs.append(row)
                        pbs.append(lg)
    df = pd.DataFrame(recs)
    pb = np.vstack(pbs).T
    es = ssgsea_block(pb, sel)
    if len(es):
        a = [c for c in RES_PROGRAMS if c in es.columns]
        b = [c for c in RESP_PROGRAMS if c in es.columns]
        df['resistance_ssgsea'] = (es[a].mean(axis=1) - es[b].mean(axis=1)).values

    meta = dict(cohort=name, role=cfg['role'], n_epithelial=int(len(epi)),
                non_epi_pools=n_by,
                observed_nonepi_weights={k: round(v, 4) for k, v in obs_w.items()},
                arch_weights_used={k: {kk: round(vv, 3) for kk, vv in v.items()}
                                   for k, v in arch_w.items()},
                grid_missing=missing, n_sims=int(len(df)))
    del M, lib
    return df, meta


# ------------------------------------------------------------ 通用设计矩阵
def build_design(df, factors):
    n = len(df)
    cols, blocks = [np.ones(n)], {}
    dummies = {}
    for f in factors:
        lv = sorted(df[f].unique())
        dummies[f] = [(l, (df[f].values == l).astype(float)) for l in lv[1:]]
    for r in range(1, len(factors) + 1):
        for sub in itertools.combinations(factors, r):
            term = ':'.join(sorted(sub))
            blocks[term] = []
            for combo in itertools.product(*[dummies[f] for f in sub]):
                v = np.ones(n)
                for _, dv in combo:
                    v = v * dv
                cols.append(v)
                blocks[term].append(len(cols) - 1)
    return np.column_stack(cols), blocks


def r2_of(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    tss = float(((y - y.mean()) ** 2).sum())
    return 1.0 - float(resid @ resid) / tss


def r2_subset(X, blocks, y, factor_set):
    keep = [0]
    for term, cols in blocks.items():
        if all(p in factor_set for p in term.split(':')):
            keep.extend(cols)
    return r2_of(X[:, sorted(set(keep))], y)


def shapley_k(X, blocks, y, factors, B=500, rows_groups=None, seed=SEED):
    factors = list(factors)
    cache = {}
    for r in range(len(factors) + 1):
        for sub in itertools.combinations(factors, r):
            cache[tuple(sorted(sub))] = r2_subset(X, blocks, y, set(sub))

    def phi_for(fs):
        n = len(fs)
        out = {}
        for f in fs:
            tot = 0.0
            others = [x for x in fs if x != f]
            for r in range(n):
                for sub in itertools.combinations(others, r):
                    w = math.factorial(len(sub)) * math.factorial(n - len(sub) - 1) / math.factorial(n)
                    tot += w * (cache[tuple(sorted(sub + (f,)))] - cache[tuple(sorted(sub))])
            out[f] = tot
        return out

    phi = phi_for(factors)
    boot = []
    if rows_groups is not None:
        rng = np.random.default_rng(seed)
        for _ in range(B):
            idx = []
            for _, rows in rows_groups.items():
                idx.extend(rng.choice(rows, size=len(rows), replace=True))
            idx = np.array(idx)
            pb = phi_for(factors)
            tot = sum(pb.values())
            boot.append({k: (v / tot if tot > 0 else np.nan) for k, v in pb.items()})
    return phi, cache, pd.DataFrame(boot)


def group_split(X, blocks, y):
    """两轴分组：组成轴 {p, arch}，肿瘤轴 {state, ifng}。二组 Shapley 精确。"""
    comp = {'p', 'arch'}
    tumor = {'state', 'ifng'}
    r_c = r2_subset(X, blocks, y, comp)
    r_t = r2_subset(X, blocks, y, tumor)
    r_f = r2_subset(X, blocks, y, comp | tumor)
    phi_c = 0.5 * r_c + 0.5 * (r_f - r_t)
    phi_t = 0.5 * r_t + 0.5 * (r_f - r_c)
    return dict(r_comp_only=r_c, r_tumor_only=r_t, r_full=r_f,
                shapley_comp=phi_c, shapley_tumor=phi_t)


def effect_sizes(df):
    """各因素逐级跨度对应的分数变化（固定其他因素取均值）。"""
    out = []
    base = df.resistance.std()
    for f in ('p', 'arch', 'state', 'ifng'):
        g = df.groupby(f)['resistance'].mean()
        span = float(g.max() - g.min())
        out.append(dict(factor=f, span=round(span, 4), in_sd=round(span / base, 3),
                        levels=' < '.join(f'{k}:{v:.3f}' for k, v in g.items())))
    return out


def main():
    frames, metas = [], {}
    for name, cfg in COHORTS.items():
        df, meta = run_cohort_v2(name, cfg)
        frames.append(df)
        metas[name] = meta
        print(f'[{name}] sims={len(df)} conditions={df.groupby(["p","arch","state","ifng"]).ngroups}',
              flush=True)
    sims = pd.concat(frames, ignore_index=True)
    sims.to_csv(OUT_M / 'factorial_v2b_sims.csv', index=False, encoding='utf-8-sig')

    summaries, eff = [], []
    for coh, g in sims.groupby('cohort'):
        X, blocks = build_design(g, ['p', 'arch', 'state', 'ifng'])
        y = g.resistance.values
        groups = g.groupby(['p', 'arch', 'state', 'ifng']).indices
        phi, cache, boot = shapley_k(X, blocks, y, ['p', 'arch', 'state', 'ifng'],
                                     B=500, rows_groups=groups)
        total = sum(phi.values())
        gs = group_split(X, blocks, y)
        summ = dict(cohort=coh, n_sims=int(len(g)),
                    R2_full=round(r2_of(X, y), 4),
                    groupR2_comp=round(gs['r_comp_only'], 4),
                    groupR2_tumor=round(gs['r_tumor_only'], 4),
                    group_shapley_comp=round(gs['shapley_comp'], 4),
                    group_shapley_tumor=round(gs['shapley_tumor'], 4),
                    group_share_comp=round(gs['shapley_comp'] /
                                           (gs['shapley_comp'] + gs['shapley_tumor']), 4),
                    ratio_comp_over_tumor=round(gs['shapley_comp'] / gs['shapley_tumor'], 3),
                    four_factor={k: round(v / total, 4) for k, v in phi.items()},
                    four_factor_ci={k: [round(float(np.nanpercentile(boot[k], 2.5)), 4),
                                        round(float(np.nanpercentile(boot[k], 97.5)), 4)]
                                    for k in phi} if len(boot) else {})
        comp_share_ci = None
        if len(boot):
            comp_boot = boot['p'] + boot['arch']
            comp_share_ci = [round(float(np.nanpercentile(comp_boot, 2.5)), 4),
                             round(float(np.nanpercentile(comp_boot, 97.5)), 4)]
        summ['share_comp_ci'] = comp_share_ci
        summ['pass_threshold'] = bool(summ['group_share_comp'] >= 0.50 and
                                     summ['ratio_comp_over_tumor'] >= 1.5)
        summaries.append(summ)
        for r in effect_sizes(g):
            r['cohort'] = coh
            eff.append(r)
        print(json.dumps(summ, ensure_ascii=False), flush=True)

    pd.DataFrame(summaries).to_csv(OUT_M / 'factorial_v2b_verdict.csv', index=False,
                                   encoding='utf-8-sig')
    pd.DataFrame(eff).to_csv(OUT_M / 'factorial_v2b_effect_sizes.csv', index=False,
                             encoding='utf-8-sig')
    (OUT_M / 'factorial_v2b_verdict.json').write_text(
        json.dumps(summaries, ensure_ascii=False, indent=2), encoding='utf-8')
    (OUT_M / 'factorial_v2b_meta.json').write_text(
        json.dumps(metas, ensure_ascii=False, indent=2), encoding='utf-8')
    print(pd.DataFrame(eff).to_string(index=False))


if __name__ == '__main__':
    main()
