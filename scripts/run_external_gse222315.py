"""GSE222315 外部复现：从 RAW.tar 流式解析 13 个样本的 10x MTX + 基因名，
独立 QC + marker 注释 + 富集检验，upsert 到 external_scrna_enrichment.csv。

数据格式（探查确认）：
  每个样本两个扁平文件：{sample}_matrix.mtx.gz（基因 x 细胞 稀疏），
  {sample}_expression.txt.gz / .xls.gz（稠密表，前两列 GeneID/Name，其余列为细胞 barcode）。
  不 extractall（避免多 GB 落盘），直接 tarfile 流式读 + gzip 解压。
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys, json, tarfile, gzip, io, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/"scripts")); sys.path.insert(0, str(ROOT/"src"))

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.io import mmread

from external_scrna_enrichment import (run_enrichment, marker_annotate, judge_direction,
                                       JUDGE_PROGRAMS, upsert_external)
from bladder_ici.features.gene_sets import GENE_SETS
from bladder_ici.utils import logging as blog

log = blog.get_logger(demo=False)
OUT_M = ROOT / "results" / "metrics"; OUT_M.mkdir(parents=True, exist_ok=True)
DATASET = "GSE222315"
RAW = ROOT / "data" / "raw" / DATASET
TAR = RAW / "GSE222315_RAW.tar"

MIN_GENES = 200
MIN_CELLS_PER_TYPE = 30
N_PERM = 500
MIN_CELLS_TOTAL = 200  # 样本细胞数过少则跳过


# ---------- 共享 helper ----------
def _is_counts(X):
    try:
        maxv = float(X.max())
    except Exception:
        return False
    if maxv <= 30:
        return False
    sample = X.data[:2000] if sp.issparse(X) else np.asarray(X[:5]).ravel()
    return bool(np.allclose(sample - np.floor(sample), 0, atol=1e-6))


def to_logcpm_T(X):
    """X: cells x genes sparse -> log1p CPM, return genes x cells (T)."""
    if _is_counts(X):
        totals = np.asarray(X.sum(axis=1)).ravel()
        Xc = X.multiply((1e6 / np.maximum(totals, 1))[:, None])
        Xc.data = np.log1p(Xc.data).astype(np.float32)
        log.info("  归一化: counts -> log1p CPM (max=%.1f)", float(X.max()))
        return Xc.T.tocsr()
    Xs = X.tocsr()
    Xs.data = Xs.data.astype(np.float32)
    log.info("  归一化: 直接使用已 log 归一化的 X (max=%.2f)", float(Xs.max()))
    return Xs.T.tocsr()


def qc_mask(X, var):
    """X: cells x genes."""
    totals = np.asarray(X.sum(axis=1)).ravel()
    n_det = np.asarray((X > 0).sum(axis=1)).ravel()
    is_mt = np.array([str(g).upper().startswith("MT-") for g in var])
    if is_mt.any():
        pct_mt = np.asarray(X[:, is_mt].sum(axis=1)).ravel() / np.maximum(totals, 1) * 100
    else:
        pct_mt = np.zeros_like(totals)
    return (totals > 0) & (n_det >= MIN_GENES) & (pct_mt < 25)


def _read_gene_names(tf, members, sample):
    """从 expression 文件只读前两列，取 Name 作为基因符号。返回 np.array。"""
    key = f"{sample}_expression.txt.gz"
    if key not in members:
        key = f"{sample}_expression.xls.gz"
    raw = gzip.decompress(tf.extractfile(members[key]).read())
    df = pd.read_csv(io.BytesIO(raw), sep="\t", engine="python", usecols=[0, 1])
    cols = list(df.columns)
    name_col = "Name" if "Name" in cols else cols[1]
    return np.array(df[name_col].astype(str), dtype=object)


def _read_matrix(tf, members, sample, n_genes):
    """读 mtx.gz 为稀疏。返回 (mat_csr_genes_x_cells) 并校验行数 == n_genes。"""
    key = f"{sample}_matrix.mtx.gz"
    raw = gzip.decompress(tf.extractfile(members[key]).read())
    mat = mmread(io.BytesIO(raw)).tocsr()
    # 方向：MTX 惯例基因 x 细胞；若行数 != n_genes 则转置
    if mat.shape[0] != n_genes and mat.shape[1] == n_genes:
        mat = mat.T.tocsr()
        log.info("  matrix 转置以对齐基因行")
    elif mat.shape[0] != n_genes:
        log.warning("  matrix shape %s 与基因数 %d 不符，按行数=基因", mat.shape, n_genes)
    return mat.tocsr()


def main():
    if not TAR.exists():
        log.error("缺失 %s", TAR); return
    tf = tarfile.open(str(TAR))
    members = {m.name: m for m in tf.getmembers() if m.isfile()}
    # 样本前缀：GSM*_p*_BCa / NAT
    samples = sorted(set(re.sub(r"_(matrix\.mtx|expression\.(txt|xls))\.gz$", "", n)
                         for n in members if "matrix.mtx.gz" in n))
    log.info("tar 文件数=%d，识别样本数=%d: %s", len(members), len(samples), samples)

    parts = []  # (X_cells_x_genes_csr, var)
    for s in samples:
        try:
            var = _read_gene_names(tf, members, s)
            mat_gxc = _read_matrix(tf, members, s, len(var))
        except Exception as e:
            log.warning("跳过 %s: 读取失败 %s", s, str(e)[:120]); continue
        # 基因 x 细胞 -> 细胞 x 基因
        X = mat_gxc.T.tocsr()
        log.info("  %s: cells=%d genes=%d range=[%.1f,%.0f] var0=%s",
                 s, X.shape[0], X.shape[1], float(X.min()), float(X.max()), var[0])
        if X.shape[0] < MIN_CELLS_TOTAL:
            log.info("  跳过 %s: 细胞数 %d < %d", s, X.shape[0], MIN_CELLS_TOTAL)
            continue
        keep = qc_mask(X, var)
        log.info("  QC %s: %d/%d", s, int(keep.sum()), X.shape[0])
        if keep.sum() < MIN_CELLS_PER_TYPE:
            continue
        parts.append((X[keep].tocsr(), var))

    tf.close()
    if not parts:
        log.error("无样本通过 QC"); return

    common = sorted(set.intersection(*[set(p[1]) for p in parts]))
    log.info("合并基因交集=%d（各样本基因数 %s）", len(common), [p[1].shape[0] for p in parts])
    Xs = []
    for X, var in parts:
        vmap = {}
        for i, g in enumerate(var):
            if g not in vmap:
                vmap[g] = i
        idx = np.array([vmap[g] for g in common if g in vmap])
        Xs.append(X[:, idx])
    Xcat = sp.vstack(Xs).tocsr()
    var_common = np.array(common, dtype=object)
    log.info("合并后 cells=%d genes=%d", Xcat.shape[0], Xcat.shape[1])

    logcpm = to_logcpm_T(Xcat)
    g2i = {g: i for i, g in enumerate(var_common)}
    labels = marker_annotate(logcpm, g2i)
    log.info("marker 注释分布: %s", dict(pd.Series(labels).value_counts()))

    programs = JUDGE_PROGRAMS + [p for p in GENE_SETS
                                 if p not in JUDGE_PROGRAMS and p != "resistance_score"]
    enr = run_enrichment(logcpm, var_common, labels, programs=programs,
                         n_perm=N_PERM, min_cells=MIN_CELLS_PER_TYPE, seed=0, log=log)
    enr.insert(0, "dataset", DATASET)
    enr.insert(1, "annotation", "marker")
    upsert_external(enr, DATASET, OUT_M / "external_scrna_enrichment.csv")
    log.info("upsert %s 完成 (%d 行)", DATASET, len(enr))

    judge = judge_direction(enr)
    judge["dataset"] = DATASET
    judge["annotation"] = "marker"
    with open(OUT_M / "external_scrna_gse222315_judgement.json", "w", encoding="utf-8") as f:
        json.dump(judge, f, indent=2, ensure_ascii=False)
    log.info("判据: %s", json.dumps(judge, indent=2, ensure_ascii=False))
    log.info("===== GSE222315 完成 =====")


if __name__ == "__main__":
    main()
