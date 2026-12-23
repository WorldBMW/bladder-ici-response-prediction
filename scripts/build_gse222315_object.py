# -*- coding: utf-8 -*-
"""从 GSE222315 的 10x 矩阵建第三个单细胞队列对象。

原始包只有 mtx + 稠密表达表，没有注释，因此：
1) 只保留打分/状态/注释需要的基因（九程序 + 状态 marker + 区室 marker）；
2) 单遍扫描 mtx，累计每细胞总 counts 与检出基因数（用于 QC 与 CPM 归一）；
3) 用五区室 marker 的 log2CPM 均值 argmax 做注释，要求第一名领先第二名 ≥0.15，
   否则标为 Ambiguous 并在后续分析中剔除（注释方式写入 Methods 局限）。
"""
from __future__ import annotations

import gzip
import json
import sys
import tarfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'scripts'))
from bladder_ici.features.gene_sets import GENE_SETS  # noqa: E402

STATE_MARKERS = {
    'basal': ['KRT5', 'KRT6A', 'KRT6B', 'KRT14', 'KRT15', 'KRT16'],
    'luminal': ['KRT13', 'KRT17', 'KRT20', 'PPARG', 'UPK1A', 'UPK2', 'FOXA1', 'GATA3'],
    'emt_cdh12': ['CDH12', 'VIM', 'ZEB1', 'SNAI2', 'TWIST1', 'CDH2'],
    'cycling': ['MKI67', 'TOP2A', 'CCNB1', 'CDC20', 'BUB1', 'UBE2C', 'CDK1', 'RRM2'],
}
COMPART = {
    'Epithelial': ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'KRT7', 'KRT13', 'KRT17', 'KRT20', 'ELF3'],
    'Fibroblast': ['COL1A1', 'COL1A2', 'COL3A1', 'FAP', 'ACTA2', 'PDGFRB', 'POSTN', 'LUM', 'DCN'],
    'Endothelial': ['PECAM1', 'VWF', 'CDH5', 'CLDN5', 'FLT1', 'EMCN', 'RAMP2'],
    'Myeloid': ['CD68', 'CD163', 'C1QA', 'C1QB', 'CSF1R', 'ITGAM', 'AIF1', 'TYROBP', 'LYZ'],
    'Lymphocyte': ['PTPRC', 'CD3D', 'CD3E', 'CD2', 'CD8A', 'IL7R', 'CD52', 'MS4A1', 'TRBC1'],
}
RAW = ROOT / 'data/raw/GSE222315/GSE222315_RAW.tar'
WORK = ROOT / '_tmp/gse222315'
OUT = ROOT / 'data/processed/gse222315_counts.npz'
MIN_LIB, MIN_GENES, MARGIN = 500, 200, 0.15


def wanted_genes():
    g = {x for v in GENE_SETS.values() for x in v}
    g |= {x for v in STATE_MARKERS.values() for x in v}
    g |= {x for v in COMPART.values() for x in v}
    return g


def gene_names(gz_path, want):
    """返回 (细胞 barcode, 全部基因名, 命中基因 1-based 行号->基因名)。自动识别分隔符。"""
    names, hit = [], {}
    with gzip.open(gz_path, 'rt', errors='replace') as f:
        header_line = f.readline().rstrip('\n')
        sep = '\t' if '\t' in header_line else None
        header = header_line.split('\t') if sep else header_line.split()
        for i, line in enumerate(f, start=1):
            parts = line.rstrip('\n').split('\t') if sep else line.split()
            if len(parts) < 2:
                continue
            nm = parts[1]
            names.append(nm)
            if nm in want:
                hit[i] = nm
    return header[2:], names, hit


def mtx_shape(gz_path):
    with gzip.open(gz_path, 'rt') as f:
        line, n_skip = f.readline(), 1
        while line.startswith('%'):
            line, n_skip = f.readline(), n_skip + 1
        n_genes, n_cells = [int(x) for x in line.split()[:2]]
    return n_genes, n_cells, n_skip


def read_mtx(gz_path, rowpos, n_cells, n_skip, n_genes):
    """rowpos: 长度 n_genes+1 的数组，元素为该基因在输出列中的位置，-1 表示不保留。"""
    rows, cols, vals = [], [], []
    lib = np.zeros(n_cells, dtype=np.float64)
    nnz = np.zeros(n_cells, dtype=np.int32)
    t0 = time.time()
    reader = pd.read_csv(gz_path, sep=r'\s+', header=None, skiprows=n_skip,
                         names=['g', 'c', 'v'], dtype=np.int32, chunksize=4_000_000,
                         engine='c', compression='gzip')
    total = 0
    for ch in reader:
        g = ch['g'].values
        c = ch['c'].values - 1
        v = ch['v'].values.astype(np.float64)
        lib += np.bincount(c, weights=v, minlength=n_cells)
        nnz += np.bincount(c, minlength=n_cells).astype(np.int32)
        col = rowpos[g]
        m = col >= 0
        if m.any():
            rows.append(c[m])
            cols.append(col[m].astype(np.int32))
            vals.append(v[m].astype(np.float32))
        total += len(ch)
    print(f'  mtx rows {total:,} in {time.time() - t0:.1f}s', flush=True)
    r = np.concatenate(rows) if rows else np.zeros(0, np.int32)
    c = np.concatenate(cols) if cols else np.zeros(0, np.int32)
    v = np.concatenate(vals) if vals else np.zeros(0, np.float32)
    return r, c, v, lib, nnz


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    members = [m for m in tarfile.open(RAW) .getnames() if m.endswith(('.gz',))]
    print(f'members {len(members)}', flush=True)
    if not all((WORK / m).exists() for m in members):
        with tarfile.open(RAW) as tf:
            tf.extractall(WORK)
    samples = sorted({m.rsplit('_', 1)[0] for m in members if m.endswith('matrix.mtx.gz')})
    want = wanted_genes()
    print(f'samples {len(samples)}, wanted genes {len(want)}', flush=True)

    gene_pos, gene_names_all = {}, None
    all_r, all_c, all_v, all_lib, all_nnz, all_ct, all_smp = [], [], [], [], [], [], []
    offset, meta = 0, {}
    for si, s in enumerate(samples):
        mtx = WORK / f'{s}_matrix.mtx.gz'
        expr = next(WORK.glob(f'{s}_expression.*.gz'))
        n_genes, n_cells, n_skip = mtx_shape(mtx)
        barcodes, names, hit = gene_names(expr, want)
        assert len(barcodes) == n_cells, (s, len(barcodes), n_cells)
        if gene_names_all is None:
            gene_names_all = names
            all_hits = sorted(set(hit.values()))
            gene_pos = {g: i for i, g in enumerate(sorted(all_hits))}
            print(f'gene columns {len(gene_pos)}', flush=True)
        rowpos = np.full(n_genes + 1, -1, dtype=np.int32)
        for row, nm in hit.items():
            p = gene_pos.get(nm)
            if p is not None:
                rowpos[row] = p
        r, c, v, lib, nnz = read_mtx(mtx, rowpos, n_cells, n_skip, n_genes)
        all_r.append(r + offset)
        all_c.append(c)
        all_v.append(v)
        all_lib.append(lib)
        all_nnz.append(nnz)
        all_smp.append(np.full(n_cells, si, dtype=np.int32))
        meta[s] = dict(n_cells=int(n_cells), n_genes=int(n_genes),
                       median_lib=float(np.median(lib)),
                       median_detected=float(np.median(nnz)))
        print(f'[{si + 1}/{len(samples)}] {s}: cells {n_cells:,}, kept nnz {len(v):,}', flush=True)
        offset += n_cells

    n_cells_all, n_g = offset, len(gene_pos)
    genes = [None] * n_g
    for g, p in gene_pos.items():
        genes[p] = g
    M = coo_matrix((np.concatenate(all_v), (np.concatenate(all_r), np.concatenate(all_c))),
                   shape=(n_cells_all, n_g)).tocsr()
    lib = np.concatenate(all_lib)
    nnz = np.concatenate(all_nnz)
    smp = np.concatenate(all_smp)

    keep = (lib >= MIN_LIB) & (nnz >= MIN_GENES)
    print(f'QC: {keep.sum():,}/{n_cells_all:,} cells kept', flush=True)
    M, lib, nnz, smp = M[keep], lib[keep], nnz[keep], smp[keep]

    cpm = M.toarray().astype(np.float32)
    cpm = np.log2(cpm / np.maximum(lib, 1)[:, None] * 1e6 + 1.0)
    sc = np.zeros((cpm.shape[0], len(COMPART)), dtype=np.float32)
    for j, (c, gs) in enumerate(COMPART.items()):
        cols = [genes.index(g) for g in gs if g in gene_pos]
        sc[:, j] = cpm[:, cols].mean(axis=1) if cols else 0.0
    order = np.argsort(-sc, axis=1)
    best = order[:, 0]
    margin = sc[np.arange(len(sc)), best] - sc[np.arange(len(sc)), order[:, 1]]
    ct_names = list(COMPART) + ['Ambiguous']
    ct = np.where(margin >= MARGIN, best, len(COMPART)).astype(np.int32)

    np.savez_compressed(OUT, data=M.data.astype(np.float32), indices=M.indices.astype(np.int32),
                        indptr=M.indptr.astype(np.int64), genes=np.array(genes),
                        lib=lib.astype(np.float64), nnz=nnz.astype(np.int32),
                        sample=smp.astype(np.int32), sample_names=np.array(samples),
                        celltype=ct, celltype_names=np.array(ct_names))
    counts = {c: int((ct == i).sum()) for i, c in enumerate(ct_names)}
    per_sample = pd.DataFrame({
        'sample': [samples[i] for i in smp],
        'celltype': [ct_names[i] for i in ct],
    }).groupby(['sample', 'celltype']).size().unstack(fill_value=0)
    per_sample.to_csv(ROOT / 'results/metrics/gse222315_celltype_counts.csv', encoding='utf-8-sig')
    print(json.dumps(dict(cells=int(M.shape[0]), genes=int(M.shape[1]), celltype=counts,
                          samples=meta), ensure_ascii=False, indent=2), flush=True)
    print(per_sample.to_string(), flush=True)
    print('saved', OUT)


if __name__ == '__main__':
    main()
