"""外部 scRNA 数据集独立富集检验的通用模块。

复用 run_scrna_gse135337.py 的核心逻辑：
  - 每细胞类型基因均值（log1p CPM）
  - 全体基因分 10 个表达分位池
  - 程序基因 vs 同表达分位随机基因集的置换零分布（N=n_perm）
  - fold_enrichment = observed / null_mean；p = mean(null >= obs)；BH-FDR

关键设计（按用户要求）：每个数据集**独立**注释、独立计算 fold 与置换 p，
不跨数据集合并 UMAP；最后只比较方向是否一致。

用法（外部脚本）：
    from external_scrna_enrichment import run_enrichment, marker_annotate
    enr = run_enrichment(logcpm, sym, labels, programs=PROGRAMS)
"""
from __future__ import annotations
import sys
from pathlib import Path
_SRC = str(Path(__file__).resolve().parents[1] / "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from bladder_ici.features.gene_sets import GENE_SETS, CELL_MARKERS

CELL_TYPES = list(CELL_MARKERS.keys())
DET_THRESH = 0.15  # marker 阳性率阈值，低于则 Unassigned


def marker_annotate(logcpm, g2i):
    """logcpm: (n_genes, n_cells); g2i: gene->idx dict. 返回细胞标签数组。"""
    types = CELL_TYPES
    det = np.zeros((len(types), logcpm.shape[1]), dtype=np.float32)
    for i, ct in enumerate(types):
        idx = [g2i[g] for g in CELL_MARKERS[ct] if g in g2i]
        if idx:
            sub = logcpm[idx]
            # 兼容稀疏与稠密输入
            det[i] = np.asarray((sub > 1).mean(axis=0)).ravel()
    assign = det.argmax(axis=0)
    dmax = det.max(axis=0)
    lab = np.array([types[i] for i in assign])
    lab[dmax < DET_THRESH] = "Unassigned"
    return lab


def run_enrichment(logcpm, sym, labels, programs=None,
                   n_perm=500, min_cells=30, seed=0, log=None):
    """对单个数据集独立做程序—细胞类型富集检验。

    logcpm: (n_genes, n_cells) float32 （log1p CPM）
    sym:    基因符号数组 (n_genes,)
    labels: 细胞类型标签数组 (n_cells,)
    programs: 要检验的程序名列表；None 则用全部 GENE_SETS
    返回 DataFrame: program, cell_type, n_cells, n_genes, observed,
                    null_mean, null_std, fold_enrichment, p_value, fdr
    """
    def _info(msg):
        if log is not None:
            log.info(msg)
        else:
            print(msg, flush=True)

    sym = np.asarray(sym, dtype=object)
    labels = np.asarray(labels, dtype=object)
    if programs is None:
        programs = list(GENE_SETS.keys())
    _info(f"run_enrichment: genes={len(sym)} cells={len(labels)} "
          f"programs={len(programs)} n_perm={n_perm}")

    # 去重基因符号（取首个）
    sym_set = set()
    keep = []
    for i, g in enumerate(sym):
        gs = str(g)
        if gs not in sym_set:
            sym_set.add(gs)
            keep.append(i)
    if len(keep) != len(sym):
        logcpm = logcpm[keep]
        sym = sym[keep]
        _info(f"去重重复基因符号后: {len(sym)} 基因")
    g2i = {str(g): i for i, g in enumerate(sym)}

    # 每细胞类型基因均值
    gene_sum_by_type = {}
    n_by_type = {}
    global_gene_sum = np.zeros(len(sym), dtype=np.float64)
    for ct in np.unique(labels):
        mask = labels == ct
        nc = int(mask.sum())
        if nc == 0:
            continue
        gs = np.asarray(logcpm[:, mask].sum(axis=1)).ravel().astype(np.float64)
        gene_sum_by_type[ct] = gs
        n_by_type[ct] = nc
        global_gene_sum += gs
    total_cells = int(len(labels))
    _info(f"细胞类型: { {ct: n_by_type[ct] for ct in gene_sum_by_type} }")

    # 全体基因均值 + 分位池
    global_mean = global_gene_sum / max(total_cells, 1)
    global_mean_s = pd.Series(global_mean, index=sym)
    deciles = pd.qcut(global_mean_s, 10, labels=False, duplicates="drop")
    pool_by_dec = {}
    for g, d in deciles.items():
        pool_by_dec.setdefault(int(d), []).append(str(g))
    all_genes = list(sym)

    gm_ct = {ct: pd.Series(gs / max(n_by_type[ct], 1), index=sym)
             for ct, gs in gene_sum_by_type.items()}

    test_ct = [ct for ct in gm_ct if n_by_type.get(ct, 0) >= min_cells]
    _info(f"纳入检验的细胞类型 (n>={min_cells}): {test_ct}")

    rng = np.random.default_rng(seed)
    rows = []
    for p in programs:
        present = [g for g in GENE_SETS.get(p, []) if g in g2i]
        if len(present) < 3:
            _info(f"  跳过 {p}: 仅 {len(present)} 基因存在")
            continue
        for ct in test_ct:
            obs = float(gm_ct[ct].reindex(present).mean())
            nulls = np.empty(n_perm, dtype=np.float64)
            for k in range(n_perm):
                rset = []
                for g in present:
                    d = int(deciles.get(g, -1))
                    pool = pool_by_dec.get(d, all_genes)
                    rset.append(pool[int(rng.integers(len(pool)))])
                nulls[k] = float(gm_ct[ct].reindex(rset).mean())
            # (k+1)/(N+1) 避免置换 p 恰为 0，防止 BH-FDR 累积最小坍缩为 0
            pval = float((np.sum(nulls >= obs) + 1) / (n_perm + 1))
            nm = float(nulls.mean())
            rows.append({"program": p, "cell_type": ct, "n_cells": n_by_type[ct],
                         "n_genes": len(present), "observed": obs,
                         "null_mean": nm, "null_std": float(nulls.std()),
                         "fold_enrichment": obs / nm if nm > 0 else np.nan,
                         "p_value": pval})
    enr = pd.DataFrame(rows)
    if len(enr):
        enr = enr.sort_values("p_value")
        enr["rank"] = np.arange(1, len(enr) + 1)
        enr["fdr"] = np.minimum.accumulate(enr["p_value"] * len(enr) / enr["rank"])
        enr = enr.drop(columns=["rank"]).sort_values(["program", "cell_type"])
    return enr


# 判据关注的程序（用户指定）
JUDGE_PROGRAMS = ["fibroblast_caf", "endothelial", "immune_exclusion", "myeloid",
                  "immune_effector", "apm"]


def judge_direction(enr):
    """对单个数据集的富集结果判定方向：
    阴性：fibroblast_caf/endothelial/immune_exclusion 在 Epithelial_tumor 中 fold<1 且 p>0.05
    阳性：myeloid 在 Macrophage/SPP1_macrophage 中 fold>1 且 p<0.05
    返回 dict。
    """
    res = {}
    ep = "Epithelial_tumor"
    for prog in ["fibroblast_caf", "endothelial", "immune_exclusion"]:
        sub = enr[(enr.program == prog) & (enr.cell_type == ep)]
        if len(sub):
            row = sub.iloc[0]
            res[f"{prog}_in_{ep}"] = {"fold": float(row.fold_enrichment),
                                      "p": float(row.p_value),
                                      "negative_ok": bool(row.fold_enrichment < 1 and row.p_value > 0.05)}
    for ct in ["Macrophage", "SPP1_macrophage", "Monocyte"]:
        sub = enr[(enr.program == "myeloid") & (enr.cell_type == ct)]
        if len(sub):
            row = sub.iloc[0]
            res[f"myeloid_in_{ct}"] = {"fold": float(row.fold_enrichment),
                                       "p": float(row.p_value),
                                       "positive_ok": bool(row.fold_enrichment > 1 and row.p_value < 0.05)}
    return res


def upsert_external(enr, dataset, out_path):
    """把某个数据集的富集结果写入总表：删掉该数据集旧行，追加新行，保留其他数据集。"""
    import pandas as pd
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        old = pd.read_csv(out_path)
        old = old[old["dataset"].astype(str) != str(dataset)]
        enr = pd.concat([old, enr], ignore_index=True)
    enr.to_csv(out_path, index=False)
