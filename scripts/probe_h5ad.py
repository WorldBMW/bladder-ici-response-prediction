# -*- coding: utf-8 -*-
"""探查 h5ad 结构：shape / obs 列与计数 / X 尺度 / .raw / 是否已有注释。
用法: python probe_h5ad.py <path.h5ad> [path2.h5ad ...]
"""
import sys
import numpy as np
import pandas as pd
import anndata

def probe(path):
    print(f"\n{'='*70}\n{path}\n{'='*70}")
    ad = anndata.read_h5ad(path)
    print(f"shape (obs x var): {ad.shape}")
    print(f"X type: {type(ad.X).__name__}  dtype: {ad.X.dtype if hasattr(ad.X,'dtype') else '?'}")
    try:
        if hasattr(ad.X, "toarray"):
            sample = ad.X[:5].toarray()
        else:
            sample = np.asarray(ad.X[:5])
        print(f"X sample range: [{float(sample.min()):.3f}, {float(sample.max()):.3f}]  "
              f"sparse_nnz_frac≈{float((sample>0).mean()):.3f}")
    except Exception as e:
        print(f"X sample err: {e}")
    print(f"var_names sample: {list(ad.var_names[:8])}")
    print(f"obs columns: {list(ad.obs.columns)}")
    for c in ad.obs.columns:
        s = ad.obs[c]
        nun = s.nunique()
        if str(s.dtype) == "category" or nun < 40:
            print(f"  obs[{c}] (n_unique={nun}): {dict(s.value_counts().head(12))}")
        else:
            print(f"  obs[{c}] dtype={s.dtype} n_unique={nun} range=[{s.min() if hasattr(s,'min') else '?'}, {s.max() if hasattr(s,'max') else '?'}]")
    print(f"has .raw: {ad.raw is not None}")
    if ad.raw is not None:
        r = ad.raw
        print(f"  .raw shape: {r.shape}  X dtype: {r.X.dtype if hasattr(r.X,'dtype') else '?'}")
        try:
            if hasattr(r.X, "toarray"):
                rs = r.X[:3].toarray()
            else:
                rs = np.asarray(r.X[:3])
            print(f"  .raw sample range: [{float(rs.min()):.2f}, {float(rs.max()):.2f}]  "
                  f"max_int={float(rs.max())}")
        except Exception as e:
            print(f"  .raw sample err: {e}")
        print(f"  .raw var_names sample: {list(r.var_names[:8])}")
    print(f"layers: {list(ad.layers.keys())}")
    # 常见注释列
    for cand in ["cell_type", "CellType", "celltype", "cell_types", "major_cell_type",
                 "annotation", "cluster", "leiden", "sample", "Sample", "batch", "Batch",
                 "tissue", "Tissue", "condition", "Condition", "patient", "Patient", "donor"]:
        if cand in ad.obs.columns:
            print(f"  >> 命中注释/元数据列: {cand}")

if __name__ == "__main__":
    for p in sys.argv[1:]:
        try:
            probe(p)
        except Exception as e:
            print(f"[ERROR] {p}: {e}")
