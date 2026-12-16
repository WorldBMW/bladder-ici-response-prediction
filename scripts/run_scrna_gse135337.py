"""真实单细胞分析：GSE135337（8 例膀胱癌，~18k 细胞）。
流程（不依赖 scanpy，逐样本读取以控制内存）：
  1. 逐样本从 tar 读取 UMI 计数 → 基因去重 → 细胞 QC → log1p-CPM 标准化
  2. 用项目内置 CELL_MARKERS 按 marker 检出率（detection fraction）注释细胞类型
  3. 计算各耐药/免疫程序在每个细胞类型的平均表达
  4. 全局表达分位匹配的随机基因集阴性对照（复用项目方法论），给出经验 p 值
输出：细胞组成、程序-细胞类型富集矩阵、阴性对照检验表、细胞层评分、3 张图。
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

PIPE = Path(__file__).resolve().parents[1] / "pipelines"
sys.path.insert(0, str(PIPE))
import _bootstrap  # noqa
from bladder_ici.features.gene_sets import GENE_SETS, CELL_MARKERS
from bladder_ici.utils import io, logging as blog
from bladder_ici.config import load_config

ROOT = Path(__file__).resolve().parents[1]
OUT_M = ROOT / "outputs" / "metrics"
OUT_F = ROOT / "outputs" / "figures"
OUT_M.mkdir(parents=True, exist_ok=True)
OUT_F.mkdir(parents=True, exist_ok=True)

cfg = load_config()
log = blog.get_logger(demo=cfg.is_demo())

TAR = ROOT / "data" / "raw" / "scRNA" / "GSE135337_RAW.tar"
DET_THRESH = 0.15          # marker 检出率注释阈值
MIN_CELLS_PER_TYPE = 10    # 参与富集检验的最少细胞数
N_PERM = 500

PROGRAMS = ["immune_effector", "apm", "checkpoint", "myeloid",
            "fibroblast_caf", "endothelial", "immune_exclusion", "tcell_inflamed"]
RESISTANCE = ["myeloid", "fibroblast_caf", "endothelial", "immune_exclusion"]
CTYPES = list(CELL_MARKERS.keys())


def read_sample(member, tar):
    import gzip, io
    f = tar.extractfile(member)
    bio = io.BytesIO(gzip.decompress(f.read()))
    hdr = pd.read_csv(bio, sep="\t", nrows=0)
    if "Symbol" not in hdr.columns:
        bio.seek(0)
        hdr = pd.read_csv(bio, sep=None, engine="python", nrows=0)
    cols = list(hdr.columns)
    bio.seek(0)
    df = pd.read_csv(bio, sep="\t", dtype={c: np.float32 for c in cols[2:]},
                     low_memory=False)
    sym = df["Symbol"].astype(str).values
    expr = df.drop(columns=["Gene_ID", "Symbol"]).astype(np.float32).values
    u_sym, inv = np.unique(sym, return_inverse=True)
    agg = np.zeros((len(u_sym), expr.shape[1]), dtype=np.float64)
    np.add.at(agg, inv, expr)
    return u_sym.astype(str), agg.astype(np.float32)


def normalize_qc(expr):
    n_det = (expr > 0).sum(axis=0)
    totals = expr.sum(axis=0)
    keep = (totals > 0) & (n_det >= 200)
    expr = expr[:, keep]; totals = totals[keep]
    logcpm = np.log1p(expr / totals[None, :] * 1e6).astype(np.float32)
    return logcpm


def annotate(logcpm, g2i):
    det = np.zeros((len(CTYPES), logcpm.shape[1]), dtype=np.float32)
    for i, ct in enumerate(CTYPES):
        idx = [g2i[g] for g in CELL_MARKERS[ct] if g in g2i]
        if idx:
            det[i] = (logcpm[idx] > 1).mean(axis=0)
    assign = det.argmax(axis=0)
    dmax = det.max(axis=0)
    lab = np.array([CTYPES[i] for i in assign])
    lab[dmax < DET_THRESH] = "Unassigned"
    return lab


def program_scores(logcpm, g2i):
    sc = np.zeros((len(PROGRAMS), logcpm.shape[1]), dtype=np.float32)
    for j, p in enumerate(PROGRAMS):
        idx = [g2i[g] for g in GENE_SETS[p] if g in g2i]
        if idx:
            sc[j] = logcpm[idx].mean(axis=0)
    return sc


def main():
    import tarfile
    if not TAR.exists():
        log.error("找不到 %s", TAR); return
    tar = tarfile.open(str(TAR), "r")
    members = [m for m in tar.getmembers() if m.name.endswith(".gz")]
    log.info("scRNA 样本数: %d", len(members))

    # 累积器
    gene_sum_by_type: dict[str, np.ndarray] = {}
    n_by_type: dict[str, int] = {}
    global_gene_sum = None
    global_sym = None
    total_cells = 0
    cell_rows = []          # 细胞层评分
    comp_rows = []          # 每样本组成

    for member in members:
        sname = member.name.split("_")[1]  # e.g. BC1
        try:
            sym, expr = read_sample(member, tar)
        except Exception as e:
            log.warning("跳过 %s（读取失败）: %s", member.name, e)
            continue
        logcpm = normalize_qc(expr)
        if logcpm.shape[1] == 0:
            log.warning("%s QC 后无细胞", sname); continue
        g2i = {g: i for i, g in enumerate(sym)}
        lab = annotate(logcpm, g2i)
        psc = program_scores(logcpm, g2i)
        log.info("%s: %d cells", sname, logcpm.shape[1])

        # 组成
        for ct in CTYPES + ["Unassigned"]:
            comp_rows.append({"sample": sname, "cell_type": ct,
                              "n": int((lab == ct).sum())})

        # 细胞层评分（保存用于作图）
        n_c = logcpm.shape[1]
        cr = pd.DataFrame({"sample": sname, "cell_type": lab})
        for j, p in enumerate(PROGRAMS):
            cr[p] = psc[j]
        cell_rows.append(cr)

        # 累积每细胞类型基因和（用交集基因对齐到 global_sym）
        if global_sym is None:
            global_sym = sym
            global_gene_sum = np.zeros(len(sym), dtype=np.float64)
        # 对齐到 global_sym
        common_mask = np.isin(sym, global_sym)
        sub_sym = sym[common_mask]
        sub = logcpm[common_mask]
        gmap = {g: i for i, g in enumerate(global_sym)}
        pos = np.array([gmap[g] for g in sub_sym])
        # 重排 sub 到 global 顺序
        reordered = np.zeros((len(global_sym), sub.shape[1]), dtype=np.float32)
        reordered[pos] = sub
        for ct in np.unique(lab):
            mask = lab == ct
            nc = int(mask.sum())
            if nc == 0: continue
            gs = reordered[:, mask].sum(axis=1).astype(np.float64)
            gene_sum_by_type[ct] = gene_sum_by_type.get(ct, np.zeros(len(global_sym))) + gs
            n_by_type[ct] = n_by_type.get(ct, 0) + nc
        global_gene_sum += reordered.sum(axis=1).astype(np.float64)
        total_cells += n_c

    tar.close()
    log.info("总细胞数: %d", total_cells)
    if total_cells == 0:
        log.error("无有效细胞"); return

    # 基因均值 / 分位
    global_mean = global_gene_sum / max(total_cells, 1)
    global_mean_s = pd.Series(global_mean, index=global_sym)
    deciles = pd.qcut(global_mean_s, 10, labels=False, duplicates="drop")
    pool_by_dec: dict[int, list[str]] = {}
    for g, d in deciles.items():
        pool_by_dec.setdefault(int(d), []).append(g)
    all_genes = list(global_sym)

    # 每细胞类型基因均值
    gm_ct: dict[str, pd.Series] = {}
    for ct, gs in gene_sum_by_type.items():
        gm_ct[ct] = pd.Series(gs / max(n_by_type[ct], 1), index=global_sym)

    # 富集检验
    test_ct = [ct for ct in (CTYPES + ["Unassigned"])
               if n_by_type.get(ct, 0) >= MIN_CELLS_PER_TYPE]
    rng = np.random.default_rng(0)
    rows = []
    mean_matrix = np.zeros((len(PROGRAMS), len(test_ct)))
    for j, p in enumerate(PROGRAMS):
        present = [g for g in GENE_SETS[p] if g in set(global_sym)]
        if len(present) < 3:
            continue
        for i, ct in enumerate(test_ct):
            obs = float(gm_ct[ct].reindex(present).mean())
            nulls = []
            for _ in range(N_PERM):
                rset = []
                for g in present:
                    d = int(deciles.get(g, -1))
                    pool = pool_by_dec.get(d, all_genes)
                    rset.append(pool[rng.integers(len(pool))])
                nulls.append(float(gm_ct[ct].reindex(rset).mean()))
            nulls = np.array(nulls)
            pval = float(np.mean(nulls >= obs))
            rows.append({"program": p, "cell_type": ct, "n_cells": n_by_type[ct],
                         "n_genes": len(present), "observed": obs,
                         "null_mean": float(nulls.mean()),
                         "null_std": float(nulls.std()),
                         "fold_enrichment": obs / nulls.mean() if nulls.mean() > 0 else np.nan,
                         "p_value": pval})
            mean_matrix[j, i] = obs

    enr = pd.DataFrame(rows)
    # BH-FDR
    enr = enr.sort_values("p_value")
    enr["rank"] = np.arange(1, len(enr) + 1)
    enr["fdr"] = np.minimum.accumulate(enr["p_value"] * len(enr) / enr["rank"])
    enr = enr.drop(columns=["rank"]).sort_values(["program", "cell_type"])
    io.save_df(enr, OUT_M / "scrna_enrichment_nulltest.csv")
    log.info("富集检验 (前若干行):\n%s",
             enr[enr["program"].isin(RESISTANCE)].head(40).to_string(index=False))

    # 程序均值矩阵（细胞类型 × 程序），行内 z-score 看相对富集
    mean_df = pd.DataFrame(mean_matrix, index=PROGRAMS, columns=test_ct)
    z = mean_df.sub(mean_df.mean(axis=1), axis=0).div(mean_df.std(axis=1).replace(0, np.nan), axis=0)
    io.save_df(mean_df, OUT_M / "scrna_program_by_celltype_mean.csv")

    # 组成总表
    comp = pd.DataFrame(comp_rows)
    io.save_df(comp, OUT_M / "scrna_celltype_composition.csv")

    # 细胞层评分
    if cell_rows:
        cell_df = pd.concat(cell_rows, ignore_index=True)
        try:
            cell_df.to_parquet(OUT_M / "scrna_cell_scores.parquet")
        except Exception:
            cell_df.to_csv(OUT_M / "scrna_cell_scores.csv", index=False)

    # ===== 图 =====
    # Fig1: 各样本细胞组成堆叠柱
    pivot = comp.pivot_table(index="sample", columns="cell_type", values="n", fill_value=0)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    pivot.div(pivot.sum(axis=1), axis=0).plot(kind="bar", stacked=True, ax=ax,
                                              colormap="tab20", width=0.7)
    ax.set_ylabel("Fraction"); ax.set_title(f"GSE135337 cell-type composition ({total_cells} cells, 8 tumors)")
    ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left", fontsize=7)
    fig.tight_layout(); fig.savefig(OUT_F / "scrna_composition.png", dpi=300); plt.close(fig)

    # Fig2: 程序 × 细胞类型 富集热图（z-score）
    fig, ax = plt.subplots(figsize=(0.6 * len(test_ct) + 3, 0.55 * len(PROGRAMS) + 2))
    sns.heatmap(z, annot=True, fmt=".2f", cmap="RdBu_r", center=0, ax=ax,
                cbar_kws={"label": "z-score across cell types"})
    ax.set_title("Program enrichment across cell types (GSE135337 scRNA-seq)")
    fig.tight_layout(); fig.savefig(OUT_F / "scrna_program_enrichment_heatmap.png", dpi=300); plt.close(fig)

    # Fig3: 耐药程序在 cognate 细胞类型的观测 vs 零分布
    pairs = [("myeloid", "Macrophage"), ("myeloid", "SPP1_macrophage"),
             ("fibroblast_caf", "CAF"), ("endothelial", "Endothelial"),
             ("immune_exclusion", "CAF")]
    fig, axes = plt.subplots(1, len(pairs), figsize=(3.2 * len(pairs), 3.2))
    if len(pairs) == 1: axes = [axes]
    for ax, (p, ct) in zip(axes, pairs):
        sub = enr[(enr.program == p) & (enr.cell_type == ct)]
        if sub.empty or ct not in test_ct:
            ax.set_title(f"{p}\n(no {ct})"); ax.axis("off"); continue
        r = sub.iloc[0]
        # 重绘一次零分布用于展示
        present = [g for g in GENE_SETS[p] if g in set(global_sym)]
        nulls = []
        for _ in range(N_PERM):
            rset = [pool_by_dec.get(int(deciles.get(g, -1)), all_genes)[rng.integers(
                len(pool_by_dec.get(int(deciles.get(g, -1)), all_genes)))] for g in present]
            nulls.append(float(gm_ct[ct].reindex(rset).mean()))
        ax.hist(nulls, bins=30, color="lightgray", label="null (matched)")
        ax.axvline(r["observed"], color="red", lw=1.5, label=f"observed (p={r['p_value']:.3f})")
        ax.set_title(f"{p}\nin {ct} (n={int(r['n_cells'])})", fontsize=9)
        ax.set_xlabel("mean log-CPM"); ax.legend(fontsize=7)
    fig.suptitle("Resistance-program specificity vs expression-matched null", y=1.02)
    fig.tight_layout(); fig.savefig(OUT_F / "scrna_resistance_null_dist.png", dpi=300, bbox_inches="tight"); plt.close(fig)

    log.info("===== scRNA 真实分析完成 =====")


if __name__ == "__main__":
    main()
