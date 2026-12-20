"""GSE169379 外部复现：合并 MIBC + non_tumor，独立 QC + 注释 + 富集检验。

按用户要求：每个数据集独立注释、独立计算 fold 与置换 p，不跨数据集合并 UMAP；
本脚本只处理 GSE169379（MIBC 与 non_tumor 是同一研究/平台的两部分，合并为一个数据集）。

输出:
  results/metrics/external_scrna_enrichment.csv
  results/metrics/external_scrna_gse169379_judgement.json
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/"scripts")); sys.path.insert(0, str(ROOT/"src"))

import gzip, shutil
import numpy as np
import pandas as pd
import scipy.sparse as sp
import anndata


def ensure_h5ad(path):
    """若 path 是 .gz，解压为同名 .h5ad（幂等），返回 .h5ad 路径。"""
    path = Path(path)
    if path.suffix == ".gz":
        dst = path.with_suffix("")
        if not (dst.exists() and dst.stat().st_size > 0):
            log.info("解压 %s -> %s", path.name, dst.name)
            with gzip.open(path, "rb") as fi, open(dst, "wb") as fo:
                shutil.copyfileobj(fi, fo, length=1024 * 1024)
        return dst
    return path

from external_scrna_enrichment import (run_enrichment, marker_annotate, judge_direction,
                                      JUDGE_PROGRAMS, upsert_external)
from bladder_ici.features.gene_sets import GENE_SETS
from bladder_ici.utils import io, logging as blog

log = blog.get_logger(demo=False)
OUT_M = ROOT / "results" / "metrics"; OUT_M.mkdir(parents=True, exist_ok=True)
DATASET = "GSE169379"
RAW = ROOT / "data" / "raw" / DATASET
FILES = [("MIBC", RAW / "GSE169379_MIBC_snSeq.h5ad.gz"),
         ("non_tumor", RAW / "GSE169379_non_tumor_snSeq.h5ad.gz")]

ANNOT_CANDIDATES = ["cell_type", "CellType", "celltype", "cell_types", "major_cell_type",
                    "annotation", "cell_type_annotation", "Cell_type", "celltype_major"]
MIN_GENES = 200
MIN_CELLS_PER_TYPE = 30
N_PERM = 500


def get_counts_layer(ad):
    if ad.raw is not None:
        X = ad.raw.X.tocsr(); var = np.array(ad.raw.var_names, dtype=object); src = ".raw"
    else:
        X = ad.X.tocsr() if sp.issparse(ad.X) else sp.csr_matrix(ad.X)
        var = np.array(ad.var_names, dtype=object); src = "X"
    log.info("  counts layer=%s shape=%s dtype=%s range=[%.1f, %.0f]",
             src, X.shape, X.dtype, float(X.min()), float(X.max()))
    return X, var


def author_labels(ad):
    for c in ANNOT_CANDIDATES:
        if c in ad.obs.columns:
            s = ad.obs[c].astype(str)
            if s.nunique() >= 3:
                log.info("  作者注释列 %s: %s", c, dict(s.value_counts().head(10)))
                return s.values
    return None


def qc_mask(X, var):
    totals = np.asarray(X.sum(axis=1)).ravel()
    n_det = np.asarray((X > 0).sum(axis=1)).ravel()
    is_mt = np.array([str(g).upper().startswith("MT-") for g in var])
    if is_mt.any():
        pct_mt = np.asarray(X[:, is_mt].sum(axis=1)).ravel() / np.maximum(totals, 1) * 100
    else:
        pct_mt = np.zeros_like(totals)
    return (totals > 0) & (n_det >= MIN_GENES) & (pct_mt < 25)


def _is_counts(X):
    """判断 X 是否原始 counts（值大且近似整数）；否则视为已 log 归一化，直接使用。"""
    try:
        maxv = float(X.max())
    except Exception:
        return False
    if maxv <= 30:
        return False
    if sp.issparse(X):
        sample = X.data[:2000]
    else:
        sample = np.asarray(X[:5]).ravel()
    return bool(np.allclose(sample - np.floor(sample), 0, atol=1e-6))


def to_logcpm_T(X_cells_x_genes):
    """返回 (genes x cells) 稀疏 log 表达。
    若为原始 counts → log1p CPM；若已归一化 → 直接转置使用（保持数据集内部尺度）。"""
    if _is_counts(X_cells_x_genes):
        totals = np.asarray(X_cells_x_genes.sum(axis=1)).ravel()
        Xc = X_cells_x_genes.multiply((1e6 / np.maximum(totals, 1))[:, None])
        Xc.data = np.log1p(Xc.data).astype(np.float32)
        log.info("  归一化: counts -> log1p CPM (max=%.1f)", float(X_cells_x_genes.max()))
        return Xc.T.tocsr()
    Xs = X_cells_x_genes.tocsr() if sp.issparse(X_cells_x_genes) else sp.csr_matrix(X_cells_x_genes)
    Xs.data = Xs.data.astype(np.float32)
    log.info("  归一化: 直接使用已 log 归一化的 X (max=%.2f)", float(Xs.max()))
    return Xs.T.tocsr()


def main():
    files = [(t, p) for t, p in FILES if p.exists()]
    missing = [p.name for _, p in FILES if not p.exists()]
    if missing:
        log.warning("暂缺文件（先处理已下载的）: %s", missing)
    if not files:
        log.error("没有可用文件"); return

    parts = []  # (X_qc, var, labels_qc)
    # 统一用 marker 注释：保证跨样本/跨数据集细胞类型命名与判据严格对齐
    annot_used = "marker"
    for tag, path in files:
        log.info("==== 读取 %s ====", tag)
        h5ad_path = ensure_h5ad(path)
        ad = anndata.read_h5ad(str(h5ad_path))
        al = author_labels(ad)
        log.info("  shape=%s obs=%s author_annot_found=%s",
                 ad.shape, list(ad.obs.columns), al is not None)
        X, var = get_counts_layer(ad)
        keep = qc_mask(X, var)
        log.info("  QC 通过 %d/%d", int(keep.sum()), X.shape[0])
        Xq = X[keep]
        g2i = {g: i for i, g in enumerate(var)}
        lab = marker_annotate(to_logcpm_T(Xq), g2i)
        parts.append((Xq, var, lab))
        log.info("  注释分布: %s", dict(pd.Series(lab).value_counts()))

    # 基因取交集合并
    common = sorted(set.intersection(*[set(p[1]) for p in parts]))
    log.info("合并基因交集=%d", len(common))
    Xs, labs = [], []
    for Xq, var, lab in parts:
        vmap = {g: i for i, g in enumerate(var)}
        idx = np.array([vmap[g] for g in common])
        Xs.append(Xq[:, idx])
        labs.append(lab)
    Xcat = sp.vstack(Xs).tocsr()
    labels = np.concatenate(labs)
    var_common = np.array(common, dtype=object)
    log.info("合并后 cells=%d genes=%d; annotation=%s", Xcat.shape[0], Xcat.shape[1], annot_used)
    log.info("总注释分布: %s", dict(pd.Series(labels).value_counts()))

    logcpm = to_logcpm_T(Xcat)
    programs = JUDGE_PROGRAMS + [p for p in GENE_SETS
                                 if p not in JUDGE_PROGRAMS and p != "resistance_score"]
    enr = run_enrichment(logcpm, var_common, labels, programs=programs,
                         n_perm=N_PERM, min_cells=MIN_CELLS_PER_TYPE, seed=0, log=log)
    enr.insert(0, "dataset", DATASET)
    enr.insert(1, "annotation", annot_used)
    upsert_external(enr, DATASET, OUT_M / "external_scrna_enrichment.csv")
    log.info("保存 external_scrna_enrichment.csv (upsert %s, %d 行)", DATASET, len(enr))

    judge = judge_direction(enr)
    judge["dataset"] = DATASET
    judge["annotation"] = annot_used
    with open(OUT_M / "external_scrna_gse169379_judgement.json", "w", encoding="utf-8") as f:
        json.dump(judge, f, indent=2, ensure_ascii=False)
    log.info("判据: %s", json.dumps(judge, indent=2, ensure_ascii=False))
    log.info("===== GSE169379 完成 =====")


if __name__ == "__main__":
    main()
