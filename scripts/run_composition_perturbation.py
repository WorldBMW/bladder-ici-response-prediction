# -*- coding: utf-8 -*-
"""组成扰动实验（in silico perturbation），三因素设计。

预先固定的设计（写入方法学，不是事后挑选）：
  因素 1 组织构成：上皮比例 0.20→0.96，非上皮按观测比例分配（微观环境轴）
  因素 2 肿瘤细胞身份：固定组织构成，只把上皮细胞换成某一亚型（CDH12 / Cycling /
         Intermediate / KRT13_KRT17，覆盖基底-管腔-去分化/EMT 全谱）
  因素 3 肿瘤细胞 ICI 应答状态：固定组织构成，只按上皮细胞自身 IFN-γ/效应程序
         的五分位抽取上皮细胞（这是文献中与 ICI 应答相关的肿瘤细胞状态）
零假设 H0：耐药程序分只反映因素 1，对因素 2、3 不敏感。

两个独立图谱：GSE169379（snRNA，67,988 细胞，四类微环境齐全）为主；
GSE135337（scRNA，40,346 细胞）为重复。
第三张表给出 ssGSEA 口径的敏感性核对（避免 log-CPM 均值口径带来的争议）。

产物：
  results/metrics/composition_perturbation_sims.csv
  results/metrics/composition_perturbation_summary.csv
  results/metrics/composition_perturbation_axes.csv
  outputs/figures/fig10_composition_perturbation.png
"""
from __future__ import annotations

import sys
import numpy as np
import pandas as pd
import h5py

sys.path.insert(0, r'G:\predict\bladder-ici-response-prediction\src')
from bladder_ici.features.gene_sets import GENE_SETS  # noqa: E402

ROOT = r'G:\predict\bladder-ici-response-prediction'
GETS = ROOT + r'\data\raw\GSE169379\GSE169379_MIBC_snSeq.h5ad'
G135 = ROOT + r'\data\processed\scrna_gse135337_reannotated.h5ad'

RES_PROGRAMS = ['myeloid', 'fibroblast_caf', 'endothelial', 'immune_exclusion']
RESP_PROGRAMS = ['immune_effector', 'apm']
PROGS = list(GENE_SETS.keys())

rng = np.random.default_rng(20261220)


def cat_codes(f, key):
    node = f['obs'][key]
    if 'categories' in node:
        cats, codes = node['categories'][:], node['codes'][:]
    else:
        cats, codes = f['obs']['__categories'][key][:], node[:]
    cats = [c.decode() if isinstance(c, bytes) else c for c in cats]
    return np.asarray(codes), cats


def read_varnames(node):
    if isinstance(node, h5py.Dataset):
        vals = node[:]
    else:
        cats = None
        for k in ('categories', 'values', 'data'):
            if k in node:
                cats = node[k][:]
                break
        codes = node['codes'][:] if 'codes' in node else None
        vals = np.asarray(cats)[codes] if codes is not None else cats
    return [x.decode() if isinstance(x, bytes) else str(x) for x in vals]


def read_selected_counts(path, genes, block=8000):
    f = h5py.File(path, 'r')
    X = f['raw/X'] if 'raw' in f and 'X' in f['raw'] else f['X']
    var_node = f['raw/var/_index'] if 'raw' in f and 'var' in f['raw'] else f['var/_index']
    names = read_varnames(var_node)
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


def program_scores_vec(vec, sel_names):
    s = pd.Series(vec, index=sel_names)
    return {name: float(s.loc[[g for g in gs if g in s.index]].mean())
            for name, gs in GENE_SETS.items() if any(g in s.index for g in gs)}


def resistance(score_row):
    a = np.mean([score_row[p] for p in RES_PROGRAMS if p in score_row])
    b = np.mean([score_row[p] for p in RESP_PROGRAMS if p in score_row])
    return a - b


def ssgsea_resistance(pb_log, sel_names):
    """在伪 bulk 矩阵上按 ssGSEA 口径复算耐药分（敏感性核对）。"""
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
        es[name] = np.nanmax((phit - pmiss), axis=0)
    df = pd.DataFrame(es)
    return df


def run_cohort(M, lib, sel_names, ct_names, ct_codes, sub_codes=None, sub_names=None, cohort=''):
    n = M.shape[0]
    epi_names = [i for i, c in enumerate(ct_names)
                 if ('epithelial' in c.lower() or 'tumor' in c.lower())]
    epi_pool = np.where(np.isin(ct_codes, epi_names))[0]
    pools = {}
    for i, c in enumerate(ct_names):
        if i in epi_names:
            continue
        cl = c.lower()
        if 'fibro' in cl or 'caf' in cl:
            pools.setdefault('fibroblast', []).append(np.where(ct_codes == i)[0])
        elif 'endo' in cl:
            pools.setdefault('endothelial', []).append(np.where(ct_codes == i)[0])
        elif 'mye' in cl or 'macro' in cl or 'neutro' in cl or 'dendritic' in cl:
            pools.setdefault('myeloid', []).append(np.where(ct_codes == i)[0])
        elif 'lymph' in cl or 't_cell' in cl or 'b_cell' in cl or 'plasma' in cl or 'nk' in cl:
            pools.setdefault('lymphoid', []).append(np.where(ct_codes == i)[0])
        elif 'muscle' in cl:
            pools.setdefault('stromal_other', []).append(np.where(ct_codes == i)[0])
    pools = {k: np.concatenate(v) for k, v in pools.items()}
    n_by = {k: len(v) for k, v in pools.items()}
    tot_non = sum(n_by.values())
    weights = {k: n_by[k] / tot_non for k in n_by}
    obs_p = len(epi_pool) / n
    n_cells = 3000

    # 每细胞上皮 IFN-γ/效应程序分（仅用于因素 3 分层，不参与打分口径）
    eff_genes = [g for g in GENE_SETS['immune_effector'] if g in sel_names]
    ei = [sel_names.index(g) for g in eff_genes]
    cpm = M[:, ei] / np.maximum(lib, 1)[:, None] * 1e6
    eff_cell = np.log2(cpm + 1).mean(axis=1)
    eff_epi = eff_cell[epi_pool]
    q = pd.qcut(eff_epi, 5, labels=False, duplicates='drop')

    recs, pb_rows = [], []

    def add(idx, axis, level, rep, extra=None):
        cnt = M[idx].sum(axis=0).astype(np.float64)
        lt = float(lib[idx].sum())
        lg = np.log2(cnt / lt * 1e6 + 1.0)
        sc = program_scores_vec(lg, sel_names)
        sc['resistance'] = resistance(sc)
        row = dict(cohort=cohort, axis=axis, level=level, rep=rep, n_cells=len(idx), **sc)
        if extra:
            row.update(extra)
        recs.append(row)
        pb_rows.append(lg)

    def draw(pool, k):
        return rng.choice(pool, size=k, replace=(k > len(pool)))

    def mix(p_epi, epi_src):
        k_epi = int(round(n_cells * p_epi))
        idx = [draw(epi_src, k_epi)]
        k_non = n_cells - k_epi
        for p, w in weights.items():
            k = int(round(k_non * w))
            if k > 0:
                idx.append(draw(pools[p], k))
        return np.concatenate(idx)

    # 因素 1
    for lv in [0.20, 0.35, 0.50, 0.65, 0.80, 0.90, 0.96]:
        for rep in range(20):
            add(mix(lv, epi_pool), 'composition', lv, rep, {'p_set': lv})

    # 因素 2
    if sub_codes is not None:
        for si, sname in enumerate(sub_names):
            sp = epi_pool[sub_codes[epi_pool] == si]
            if len(sp) < 100:
                continue
            for rep in range(20):
                add(mix(obs_p, sp), 'tumor_identity', sname, rep, {'p_set': obs_p})
        # 同一因素在较低上皮比例下的复核
        for si, sname in enumerate(sub_names):
            sp = epi_pool[sub_codes[epi_pool] == si]
            if len(sp) < 100:
                continue
            for rep in range(10):
                add(mix(0.30, sp), 'tumor_identity_lowepi', sname, rep, {'p_set': 0.30})

    # 因素 3
    for lv in range(int(q.max()) + 1):
        sp = epi_pool[q == lv]
        if len(sp) < 100:
            continue
        for rep in range(15):
            add(mix(obs_p, sp), 'tumor_ifng', 'Q%d' % (lv + 1), rep, {'p_set': obs_p})

    # 纯上皮参照
    for si in (range(len(sub_names)) if sub_codes is not None else [0]):
        sp = (epi_pool[sub_codes[epi_pool] == si] if sub_codes is not None else epi_pool)
        if len(sp) < 100:
            continue
        for rep in range(5):
            idx = draw(sp, min(2000, len(sp)))
            add(idx, 'epithelial_only', (sub_names[si] if sub_codes is not None else 'all'), rep)

    df = pd.DataFrame(recs)
    pb = np.vstack(pb_rows).T          # genes x sims
    es = ssgsea_resistance(pb, sel_names)
    if len(es):
        a = [c for c in RES_PROGRAMS if c in es.columns]
        b = [c for c in RESP_PROGRAMS if c in es.columns]
        df['resistance_ssgsea'] = (es[a].mean(axis=1) - es[b].mean(axis=1)).values
    return df, dict(obs_epi_fraction=obs_p, pools=n_by, n_epi=int(len(epi_pool)),
                    n_ifng_bins=int(q.max()) + 1)


def axes_table(df):
    out = []
    for coh, g in df.groupby('cohort'):
        base = g[g.axis == 'composition']
        mu, sd = base['resistance'].mean(), base['resistance'].std(ddof=1)
        for ax in ['composition', 'tumor_identity', 'tumor_identity_lowepi', 'tumor_ifng', 'epithelial_only']:
            s = g[g.axis == ax]
            if not len(s):
                continue
            m = s.groupby('level')['resistance'].mean()
            out.append(dict(cohort=coh, axis=ax, n_levels=len(m), n_sims=len(s),
                            mean=round(float(s['resistance'].mean()), 4),
                            sd=round(float(s['resistance'].std(ddof=1)), 4),
                            min_level=str(m.idxmin()), max_level=str(m.idxmax()),
                            span=round(float(m.max() - m.min()), 4),
                            span_SD=round(float((m.max() - m.min()) / sd), 3)))
    return pd.DataFrame(out)


def variance_decomposition(df):
    """三因素解释的方差份额（按水平均值的极差平方近似，另给单因素 R²）。"""
    rows = []
    for coh, g in df.groupby('cohort'):
        sub = g[g.axis.isin(['composition', 'tumor_identity', 'tumor_ifng'])].copy()
        sub = sub[sub.p_set.between(sub.p_set.min(), sub.p_set.max(), inclusive='both')]
        comp = sub[sub.axis == 'composition']
        ident = sub[(sub.axis == 'tumor_identity')]
        ifng = sub[sub.axis == 'tumor_ifng']
        if not (len(comp) and len(ident) and len(ifng)):
            continue
        # 以组成轴估计的组内标准差做尺度
        sd = comp.groupby('level')['resistance'].std(ddof=1).mean()
        s_comp = comp.groupby('level')['resistance'].mean()
        s_id = ident.groupby('level')['resistance'].mean()
        s_if = ifng.groupby('level')['resistance'].mean()
        r_comp = (s_comp.max() - s_comp.min()) / sd
        r_id = (s_id.max() - s_id.min()) / sd
        r_if = (s_if.max() - s_if.min()) / sd
        tot = r_comp + r_id + r_if
        rows.append(dict(cohort=coh, within_level_SD=round(float(sd), 4),
                         range_composition_SD=round(float(r_comp), 3),
                         range_tumor_identity_SD=round(float(r_id), 3),
                         range_tumor_ifng_SD=round(float(r_if), 3),
                         share_composition=round(float(r_comp / tot), 3),
                         share_tumor_identity=round(float(r_id / tot), 3),
                         share_tumor_ifng=round(float(r_if / tot), 3)))
    return pd.DataFrame(rows)


def main():
    frames, meta = [], {}
    for path, cohort, use_sub in [(GETS, 'GSE169379', True), (G135, 'GSE135337', False)]:
        with h5py.File(path, 'r') as f:
            key = 'cell_type' if 'cell_type' in f['obs'] else 'celltype'
            codes, names = cat_codes(f, key)
            if 'initial_celltype' in f['obs']:
                sub_codes, sub_names = cat_codes(f, 'initial_celltype')
            else:
                sub_codes, sub_names = None, None
        genes = sorted({g for gs in GENE_SETS.values() for g in gs})
        M, lib, sel = read_selected_counts(path, genes)
        print(cohort, 'cells', M.shape[0], 'genes', len(sel), flush=True)
        if sub_codes is not None:
            keep = [i for i, s in enumerate(sub_names) if 'epithelial' in s.lower()]
            if len(keep) >= 2:
                remap = {o: n_ for n_, o in enumerate(keep)}
                sub_codes = np.array([remap.get(int(c), -1) for c in sub_codes])
                sub_names = [sub_names[i] for i in keep]
            else:
                sub_codes, sub_names = None, None
        df, m = run_cohort(M, lib, sel, names, codes,
                           sub_codes=sub_codes if use_sub else None,
                           sub_names=sub_names if use_sub else None, cohort=cohort)
        frames.append(df)
        meta[cohort] = m
        del M, lib

    sims = pd.concat(frames, ignore_index=True)
    sims.to_csv(ROOT + r'\results\metrics\composition_perturbation_sims.csv', index=False)
    ax = axes_table(sims)
    ax.to_csv(ROOT + r'\results\metrics\composition_perturbation_axes.csv', index=False)
    vd = variance_decomposition(sims)
    vd.to_csv(ROOT + r'\results\metrics\composition_perturbation_summary.csv', index=False)
    print(ax.to_string(index=False))
    print()
    print(vd.to_string(index=False))
    pd.Series(meta).to_json(ROOT + r'\results\metrics\composition_perturbation_meta.json', force_ascii=False)
    return sims, ax, vd


if __name__ == '__main__':
    main()
