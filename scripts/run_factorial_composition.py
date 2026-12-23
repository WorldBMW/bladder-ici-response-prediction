# -*- coding: utf-8 -*-
"""全因子组成扰动实验（替换 2.9 的 OFAT 设计）。

设计（预注册，写入方法）：
  因素 A 组织构成：上皮占比 p ∈ {0.20, 0.45, 0.70, 0.96}
  因素 B 肿瘤细胞身份：上皮状态 basal / luminal / emt_cdh12 / cycling
        （三队列统一按 marker 集 z 分数 argmax 判定，不依赖各数据集自己的注释）
  因素 C 肿瘤细胞 IFN-γ 状态：上皮内 immune_effector 程序分三分位 T1/T2/T3
  全因子 4 × 4 × 3 = 48 条件，每条件 20 次重复，每次 5,000 个细胞，
  非上皮细胞按该队列观测比例分配，总量固定。

统计：
  1) 含全部交互项的 OLS 模型，3 因素精确 Shapley R² 分解（8 个子模型，序无关）
  2) Type III 偏 R²（逐项剔除）
  3) 条件内 cluster bootstrap（1,000 次）给 Shapley 份额的 95% CI
  4) 主分析限定“真实组织区间”p ∈ {0.20, 0.45, 0.70}，全区间作敏感性

预注册判定：真实区间内组成轴 Shapley 份额 ≥ 0.50，且 ≥ 1.5 ×（身份 + IFN-γ 合计）。

产物：
  results/metrics/factorial_sims.csv
  results/metrics/factorial_r2.csv
  results/metrics/factorial_condition_means.csv
  results/metrics/factorial_verdict.json
  results/metrics/factorial_meta.json
"""
from __future__ import annotations

import json
import sys
import itertools
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))

from bladder_ici.features.gene_sets import GENE_SETS  # noqa: E402

OUT_M = ROOT / 'results' / 'metrics'
OUT_M.mkdir(parents=True, exist_ok=True)

RES_PROGRAMS = ['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion']
RESP_PROGRAMS = ['immune_effector', 'apm']

STATE_MARKERS = {
    'basal': ['KRT5', 'KRT6A', 'KRT6B', 'KRT14', 'KRT15', 'KRT16'],
    'luminal': ['KRT13', 'KRT17', 'KRT20', 'PPARG', 'UPK1A', 'UPK2', 'FOXA1', 'GATA3'],
    'emt_cdh12': ['CDH12', 'VIM', 'ZEB1', 'SNAI2', 'TWIST1', 'CDH2'],
    'cycling': ['MKI67', 'TOP2A', 'CCNB1', 'CDC20', 'BUB1', 'UBE2C', 'CDK1', 'RRM2'],
}

P_LEVELS = [0.20, 0.45, 0.70, 0.96]
P_PRIMARY = [0.20, 0.45, 0.70]
N_CELLS = 5000
N_REP = 20
SEED = 20261222

COHORTS = {
    'GSE169379': dict(path=ROOT / 'data' / 'raw' / 'GSE169379' / 'GSE169379_MIBC_snSeq.h5ad',
                      ct_key='celltype', role='primary'),
    'GSE135337': dict(path=ROOT / 'data' / 'processed' / 'scrna_gse135337_reannotated.h5ad',
                      ct_key='cell_type', role='replication'),
}


# ---------------------------------------------------------------- h5ad helpers
def _decode(v):
    return v.decode() if isinstance(v, bytes) else str(v)


def cat_codes(f, key):
    node = f['obs'][key]
    if isinstance(node, h5py.Group) and 'categories' in node:
        cats = [_decode(c) for c in node['categories'][:]]
        return np.asarray(node['codes'][:]), cats
    cats = [_decode(c) for c in f['obs']['__categories'][key][:]]
    return np.asarray(node[:]), cats


def read_index(node):
    """var/obs 的 _index 可能是字符串数组，也可能是 categorical(Group: categories+codes)。"""
    if isinstance(node, h5py.Dataset):
        vals = node[:]
        if len(vals) and isinstance(vals[0], bytes):
            return [_decode(v) for v in vals]
        return [str(v) for v in vals]
    if 'values' in node:  # anndata nullable string：mask + values
        return [_decode(v) for v in node['values'][:]]
    cats_key = 'categories' if 'categories' in node else '__categories'
    cats = [_decode(c) for c in node[cats_key][:]]
    codes = np.asarray(node['codes'][:])
    if len(cats) == codes.shape[0]:
        return cats
    return [cats[c] for c in codes]


def read_selected_counts(path, genes, block=8000):
    f = h5py.File(path, 'r')
    grp = f['raw'] if 'raw' in f and 'X' in f['raw'] else f
    X = grp['X']
    names = read_index(grp['var']['_index'])
    idx = {g: i for i, g in enumerate(names)}
    sel = [idx[g] for g in genes if g in idx]
    sel_names = [g for g in genes if g in idx]

    indptr = X['indptr'][:]
    n = len(indptr) - 1
    M = np.zeros((n, len(sel)), dtype=np.float32)
    lib = np.zeros(n, dtype=np.float64)
    data_d, ind_d = X['data'], X['indices']
    pos = np.zeros(len(names) + 1, dtype=np.int64)
    pos[np.array(sel)] = np.arange(len(sel))
    in_sel = np.zeros(len(names), dtype=bool)
    in_sel[np.array(sel)] = True
    for s in range(0, n, block):
        e = min(n, s + block)
        lo, hi = indptr[s], indptr[e]
        dat = data_d[lo:hi].astype(np.float64)
        ind = ind_d[lo:hi]
        row_ids = np.repeat(np.arange(e - s), np.diff(indptr[s:e + 1]))
        if hi > lo:
            lib[s:e] = np.bincount(row_ids, weights=dat, minlength=e - s)
        m = in_sel[ind]
        if m.any():
            M[s:e][row_ids[m], pos[ind[m]]] = dat[m]
    f.close()
    return M, lib, sel_names


# ---------------------------------------------------------------- scoring
def logcpm_rows(cnt, lib):
    return np.log2(cnt / max(lib, 1.0) * 1e6 + 1.0)


def score_row(vec, sel_names, sets):
    s = pd.Series(vec, index=sel_names)
    out = {}
    for name, gs in sets.items():
        present = [g for g in gs if g in s.index]
        if present:
            out[name] = float(s.loc[present].mean())
    return out


def resistance(sc):
    a = [sc[p] for p in RES_PROGRAMS if p in sc]
    b = [sc[p] for p in RESP_PROGRAMS if p in sc]
    return float(np.mean(a) - np.mean(b))


def ssgsea_block(pb_log, sel_names):
    """在选中基因宇宙上按 ssGSEA 口径复算（敏感性核对），返回 genes x sims。"""
    ranks = pd.DataFrame(pb_log, index=sel_names).rank(axis=0, method='average')
    order = np.argsort(ranks.values, axis=0, kind='stable')
    genes_sorted = ranks.index.values[order]
    r_sorted = np.take_along_axis(ranks.values, order, axis=0)
    es = {}
    for name, gs in GENE_SETS.items():
        members = [g for g in gs if g in ranks.index]
        if len(members) < 5:
            continue
        hit = np.isin(genes_sorted, members)
        w = np.abs(r_sorted) ** 0.25 * hit
        denom = w.sum(axis=0)
        phit = np.cumsum(w, axis=0) / np.where(denom == 0, np.nan, denom)
        pmiss = np.cumsum(~hit, axis=0) / np.maximum(1, (~hit).sum(axis=0))
        es[name] = np.nanmax(phit - pmiss, axis=0)
    return pd.DataFrame(es)


# ---------------------------------------------------------------- per cohort
def build_pools(ct_codes, ct_names):
    epi, pools = [], {}
    for i, c in enumerate(ct_names):
        cl = c.lower()
        rows = np.where(ct_codes == i)[0]
        if len(rows) == 0:
            continue
        if 'epi' in cl or 'tumor' in cl or 'carcinoma' in cl:
            epi.append(rows)
            continue
        if 'fibro' in cl or 'caf' in cl:
            pools.setdefault('fibroblast', []).append(rows)
        elif 'endo' in cl:
            pools.setdefault('endothelial', []).append(rows)
        elif 'mye' in cl or 'macro' in cl or 'neutro' in cl or 'dendritic' in cl:
            pools.setdefault('myeloid', []).append(rows)
        elif 'lymph' in cl or 't_cell' in cl or 'tcell' in cl or 'b_cell' in cl or 'plasma' in cl or 'nk' in cl:
            pools.setdefault('lymphoid', []).append(rows)
        elif 'muscle' in cl or 'stromal' in cl:
            pools.setdefault('stromal_other', []).append(rows)
    epi = np.concatenate(epi) if epi else np.array([], dtype=int)
    pools = {k: np.concatenate(v) for k, v in pools.items()}
    return epi, pools


def epithelial_state(M, lib, sel_names, epi_idx):
    """上皮内按 marker 集平均 log2CPM 的 z 分数 argmax 定状态（三队列统一规则）。"""
    mat = np.zeros((len(epi_idx), len(STATE_MARKERS)))
    for j, (_, gs) in enumerate(STATE_MARKERS.items()):
        cols = [sel_names.index(g) for g in gs if g in sel_names]
        if not cols:
            mat[:, j] = np.nan
            continue
        mat[:, j] = M[np.ix_(epi_idx, cols)].dot(np.ones(len(cols))) / len(cols)
    mat = np.log2(mat / np.maximum(lib[epi_idx], 1)[:, None] * 1e6 + 1.0)
    z = (mat - np.nanmean(mat, axis=0)) / np.nanstd(mat, axis=0)
    z = np.nan_to_num(z, nan=-9.0)
    return np.argmax(z, axis=1), z


def run_cohort(name, cfg):
    path = cfg['path']
    with h5py.File(path, 'r') as f:
        codes, ct_names = cat_codes(f, cfg['ct_key'])
    genes = sorted({g for gs in GENE_SETS.values() for g in gs}
                   | {g for gs in STATE_MARKERS.values() for g in gs}
                   | {'EPCAM', 'KRT8', 'KRT18', 'KRT19'})
    M, lib, sel = read_selected_counts(path, genes)
    print(f'[{name}] cells={M.shape[0]} genes={len(sel)}', flush=True)

    epi, pools = build_pools(codes, ct_names)
    n_by = {k: int(len(v)) for k, v in pools.items()}
    tot_non = sum(n_by.values())
    weights = {k: n_by[k] / tot_non for k in n_by if n_by[k] > 0}

    # 上皮状态
    state_idx, state_z = epithelial_state(M, lib, sel, epi)

    # 上皮 IFN-γ 状态：immune_effector 平均 log2CPM 三分位
    eff_cols = [sel.index(g) for g in GENE_SETS['immune_effector'] if g in sel]
    eff_epi = M[np.ix_(epi, eff_cols)].dot(np.ones(len(eff_cols))) / len(eff_cols)
    eff_epi = np.log2(eff_epi / np.maximum(lib[epi], 1) * 1e6 + 1.0)
    q1, q2 = np.quantile(eff_epi, [1 / 3, 2 / 3])
    tert = np.digitize(eff_epi, [q1, q2])

    rng = np.random.default_rng(SEED)
    states = list(STATE_MARKERS.keys())
    recs, pbs = [], []
    grid_missing = []

    def draw(pool, k):
        return rng.choice(pool, size=k, replace=(k > len(pool)))

    def mix(p_epi, epi_src):
        k_epi = int(round(N_CELLS * p_epi))
        idx = [draw(epi_src, k_epi)]
        k_non = N_CELLS - k_epi
        for p, w in weights.items():
            k = int(round(k_non * w))
            if k > 0:
                idx.append(draw(pools[p], k))
        return np.concatenate(idx)

    for pi, p in enumerate(P_LEVELS):
        for si, sname in enumerate(states):
            for t in range(3):
                cell = epi[(state_idx == si) & (tert == t)]
                if len(cell) < 100:
                    grid_missing.append(dict(cohort=name, p=p, state=sname,
                                             ifng=f'T{t + 1}', n_cells_pool=int(len(cell))))
                    continue
                for rep in range(N_REP):
                    idx = mix(p, cell)
                    cnt = M[idx].sum(axis=0).astype(np.float64)
                    lg = logcpm_rows(cnt, float(lib[idx].sum()))
                    sc = score_row(lg, sel, GENE_SETS)
                    row = dict(cohort=name, p=p, state=sname, ifng=f'T{t + 1}', rep=rep,
                               n_cells=len(idx), **{k: round(v, 6) for k, v in sc.items()})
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

    meta = dict(cohort=name, role=cfg['role'], n_cells_total=int(M.shape[0]),
                n_epithelial=int(len(epi)), non_epi_pools=n_by,
                non_epi_weights={k: round(v, 4) for k, v in weights.items()},
                obs_epi_fraction=round(float(len(epi) / M.shape[0]), 4),
                grid_missing=grid_missing,
                n_conditions=int(df.groupby(['p', 'state', 'ifng']).ngroups),
                n_sims=int(len(df)))
    del M, lib
    return df, meta


# ---------------------------------------------------------------- statistics
def design_matrix(df):
    """48 列：截距 + 三个主效应 + 全部二阶与三阶交互（哑变量）。"""
    p_lv = sorted(df.p.unique())
    s_lv = sorted(df.state.unique())
    f_lv = sorted(df.ifng.unique())
    n = len(df)

    def dum(col, levels):
        out = {}
        for lv in levels[1:]:
            out[lv] = (df[col].values == lv).astype(float)
        return out

    dp, ds, df_ = dum('p', p_lv), dum('state', s_lv), dum('ifng', f_lv)
    cols, blocks = [np.ones(n)], {'intercept': [0]}
    for key, d in (('p', dp), ('state', ds), ('ifng', df_)):
        for lv, v in d.items():
            cols.append(v)
            blocks.setdefault(key, []).append(len(cols) - 1)
    for k1, k2, d1, d2 in (('p', 'state', dp, ds), ('p', 'ifng', dp, df_), ('state', 'ifng', ds, df_)):
        name = f'{k1}:{k2}'
        for l1, v1 in d1.items():
            for l2, v2 in d2.items():
                cols.append(v1 * v2)
                blocks.setdefault(name, []).append(len(cols) - 1)
    for l1, v1 in dp.items():
        for l2, v2 in ds.items():
            for l3, v3 in df_.items():
                cols.append(v1 * v2 * v3)
                blocks.setdefault('p:state:ifng', []).append(len(cols) - 1)
    X = np.column_stack(cols)
    groups = {
        'p': ['p'],
        'state': ['state'],
        'ifng': ['ifng'],
        'p:state': ['p', 'state', 'p:state'],
        'p:ifng': ['p', 'ifng', 'p:ifng'],
        'state:ifng': ['state', 'ifng', 'state:ifng'],
        'p:state:ifng': ['p', 'state', 'ifng', 'p:state', 'p:ifng', 'state:ifng', 'p:state:ifng'],
    }
    return X, blocks, groups


def r2_of(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    tss = float(((y - y.mean()) ** 2).sum())
    return 1.0 - float(resid @ resid) / tss


def subset_r2(X, blocks, y, factors):
    keep = [0]
    for term, cols in blocks.items():
        if term == 'intercept':
            continue
        parts = term.split(':')
        if all(p in factors for p in parts):
            keep.extend(cols)
    return r2_of(X[:, sorted(set(keep))], y)


def shapley(X, blocks, y, factors=('p', 'state', 'ifng')):
    cache = {}
    for r in range(len(factors) + 1):
        for sub in itertools.combinations(factors, r):
            cache[tuple(sorted(sub))] = subset_r2(X, blocks, y, set(sub))
    n = len(factors)
    import math
    phi = {}
    for f in factors:
        tot = 0.0
        others = [x for x in factors if x != f]
        for r in range(n):
            for sub in itertools.combinations(others, r):
                w = math.factorial(len(sub)) * math.factorial(n - len(sub) - 1) / math.factorial(n)
                key_with = tuple(sorted(sub + (f,)))
                key_without = tuple(sorted(sub))
                tot += w * (cache[key_with] - cache[key_without])
        phi[f] = tot
    return phi, cache


def type3_partial(X, blocks, y):
    full_r2 = r2_of(X, y)
    out = {}
    for term, cols in blocks.items():
        if term == 'intercept':
            continue
        keep = [c for c in range(X.shape[1]) if c not in cols]
        r2_red = r2_of(X[:, keep], y)
        out[term] = full_r2 - r2_red
    return full_r2, out


def analyse(df, label, p_set):
    sub = df[df.p.isin(p_set)].copy()
    X, blocks, _ = design_matrix(sub)
    y = sub.resistance.values
    full_r2, t3 = type3_partial(X, blocks, y)
    phi, cache = shapley(X, blocks, y)
    total_expl = sum(phi.values())

    # cluster bootstrap（条件内重抽重复）
    cond = sub.groupby(['p', 'state', 'ifng']).indices
    rng = np.random.default_rng(SEED + 7)
    boot = []
    for _ in range(1000):
        idx = []
        for _, rows in cond.items():
            idx.extend(rng.choice(rows, size=len(rows), replace=True))
        idx = np.array(idx)
        p2, _ = shapley(X[idx], blocks, y[idx])
        tot = sum(p2.values())
        boot.append({k: (v / tot if tot > 0 else np.nan) for k, v in p2.items()})
    bdf = pd.DataFrame(boot)

    rows = []
    for f in ('p', 'state', 'ifng'):
        share = phi[f] / total_expl if total_expl > 0 else np.nan
        lo, hi = np.nanpercentile(bdf[f], [2.5, 97.5])
        rows.append(dict(cohort=df.cohort.iloc[0], window=label, factor=f,
                         shapley_R2=round(float(phi[f]), 4),
                         share=round(float(share), 4),
                         share_lo=round(float(lo), 4), share_hi=round(float(hi), 4)))
    for term, v in t3.items():
        rows.append(dict(cohort=df.cohort.iloc[0], window=label, factor='T3:' + term,
                         shapley_R2=round(float(v), 4), share=np.nan,
                         share_lo=np.nan, share_hi=np.nan))

    comp = phi['p'] / total_expl
    tumor = (phi['state'] + phi['ifng']) / total_expl
    ratio = comp / tumor if tumor > 0 else np.inf
    verdict = dict(cohort=df.cohort.iloc[0], window=label, n_sims=int(len(sub)),
                   R2_full=round(float(full_r2), 4),
                   share_p=round(float(comp), 4),
                   share_state=round(float(phi['state'] / total_expl), 4),
                   share_ifng=round(float(phi['ifng'] / total_expl), 4),
                   share_p_lo=round(float(np.nanpercentile(bdf['p'], 2.5)), 4),
                   share_p_hi=round(float(np.nanpercentile(bdf['p'], 97.5)), 4),
                   ratio_p_over_tumor=round(float(ratio), 3),
                   pass_threshold=bool(comp >= 0.50 and ratio >= 1.5))
    return rows, verdict, sub


def main():
    frames, metas = [], {}
    for name, cfg in COHORTS.items():
        df, meta = run_cohort(name, cfg)
        frames.append(df)
        metas[name] = meta
    sims = pd.concat(frames, ignore_index=True)
    sims.to_csv(OUT_M / 'factorial_sims.csv', index=False, encoding='utf-8-sig')

    r2_rows, verdicts = [], []
    for coh, g in sims.groupby('cohort'):
        rows, v_prim, sub_prim = analyse(g, 'primary_p_le_0.70', P_PRIMARY)
        r2_rows += rows
        verdicts.append(v_prim)
        rows2, v_all, _ = analyse(g, 'all_p_incl_0.96', P_LEVELS)
        r2_rows += rows2
        verdicts.append(v_all)
        means = (sub_prim.groupby(['p', 'state', 'ifng'])['resistance']
                 .agg(['mean', 'std', 'count']).reset_index())
        means['cohort'] = coh
        means.to_csv(OUT_M / f'factorial_condition_means_{coh}.csv', index=False, encoding='utf-8-sig')

    pd.DataFrame(r2_rows).to_csv(OUT_M / 'factorial_r2.csv', index=False, encoding='utf-8-sig')
    (OUT_M / 'factorial_verdict.json').write_text(
        json.dumps(verdicts, ensure_ascii=False, indent=2), encoding='utf-8')
    (OUT_M / 'factorial_meta.json').write_text(
        json.dumps(metas, ensure_ascii=False, indent=2), encoding='utf-8')

    print(pd.DataFrame(r2_rows).to_string(index=False))
    print()
    print(json.dumps(verdicts, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
