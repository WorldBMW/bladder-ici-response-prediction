"""真实空间转录组分析：GSE171351（4 例膀胱癌 Visium，4086 spots），替换 step6 骨架。
流程：
  1. 读取 h5ad（raw counts, spot×gene）→ 每 spot log1p-CPM 标准化
  2. 用项目 GENE_SETS 给每个 spot 打分：耐药/免疫程序
  3. 检验核心假设：CAF/内皮/免疫排除 等屏障程序是否与免疫效应程序空间共分布且负相关
  4. 表达匹配随机基因集阴性对照（spot 级），证明屏障信号特异
  5. 空间 map：4 张切片分别着色各程序，可视化屏障区 vs 免疫区
输出：spot 评分表、程序相关矩阵、屏障-免疫对比、阴性对照、空间图。
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
import gzip, shutil
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, mannwhitneyu
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import _fontsetup  # 运行时注册中文字体，避免缓存导致方框
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

PIPE = Path(__file__).resolve().parents[1] / "pipelines"
sys.path.insert(0, str(PIPE))
import _bootstrap  # noqa
import anndata as ad
from bladder_ici.features.gene_sets import GENE_SETS
from bladder_ici.utils import io, logging as blog
from bladder_ici.config import load_config

ROOT = Path(__file__).resolve().parents[1]
cfg = load_config()
log = blog.get_logger(demo=cfg.is_demo())
OUT_M = ROOT / "outputs" / "metrics"
OUT_F = ROOT / "outputs" / "figures"

H5AD_GZ = ROOT / "data" / "raw" / "spatial" / "GSE171351_combined_visium.h5ad.gz"
H5AD = ROOT / "data" / "raw" / "spatial" / "_gse171351.h5ad"

PROGRAMS = ["immune_effector", "apm", "checkpoint", "myeloid",
            "fibroblast_caf", "endothelial", "immune_exclusion", "tcell_inflamed",
            "proliferation"]
BARRIER = ["fibroblast_caf", "endothelial", "immune_exclusion"]
IMMUNE = ["immune_effector", "tcell_inflamed", "apm"]
N_PERM = 300


def ensure_h5ad():
    if not H5AD.exists() or H5AD.stat().st_size < 1e6:
        log.info("解压 %s -> %s", H5AD_GZ.name, H5AD.name)
        with gzip.open(H5AD_GZ, "rb") as fi, open(H5AD, "wb") as fo:
            shutil.copyfileobj(fi, fo)


def main():
    ensure_h5ad()
    adata = ad.read_h5ad(H5AD)
    log.info("GSE171351: %d spots x %d genes", adata.shape[0], adata.shape[1])
    spots = adata.obs_names.values
    genes = adata.var_names.astype(str).values
    g2i = {g: i for i, g in enumerate(genes)}
    sample = adata.obs["sampleID"].astype(str).values if "sampleID" in adata.obs else np.array(["?"] * adata.shape[0])
    patient = adata.obs["Patient"].astype(str).values if "Patient" in adata.obs else sample
    coords = np.asarray(adata.obsm["spatial"]) if "spatial" in adata.obsm else None
    X = adata.X  # sparse CSR spot x gene, raw counts

    # ---- 每 spot 总计数（用于 CPM） ----
    import scipy.sparse as sp
    if sp.issparse(X):
        totals = np.asarray(X.sum(axis=1)).ravel().astype(np.float64)
    else:
        totals = X.sum(axis=1).astype(np.float64)
    nz = totals > 0
    log.info("spots with nonzero total: %d/%d", int(nz.sum()), len(totals))

    # ---- 给每个 program 打分：mean log1p(CPM) ----
    def score_program(gene_list):
        idx = [g2i[g] for g in gene_list if g in g2i]
        if not idx:
            return np.full(X.shape[0], np.nan), 0
        sub = X[:, idx]
        if sp.issparse(sub):
            sub = sub.toarray()
        sub = sub.astype(np.float64)
        cpm = sub / np.where(totals[:, None] > 0, totals[:, None], 1.0) * 1e6
        return np.log1p(cpm).mean(axis=1), len(idx)

    scores = {}
    ng = {}
    for p in PROGRAMS:
        s, n = score_program(GENE_SETS[p])
        scores[p] = s; ng[p] = n
        log.info("program %-18s genes=%d  mean=%.3f", p, n, np.nanmean(s))

    score_df = pd.DataFrame(scores, index=spots)
    score_df["sampleID"] = sample
    score_df["Patient"] = patient
    if coords is not None:
        score_df["x"] = coords[:, 0]; score_df["y"] = coords[:, 1]
    score_df.index.name = "spot_id"
    score_df.to_csv(OUT_M / "spatial_spot_scores.csv")

    # ---- 程序间 Spearman 相关（spot 级） ----
    corr_rows = []
    for a in PROGRAMS:
        for b in PROGRAMS:
            if a >= b: continue
            m = np.isfinite(scores[a]) & np.isfinite(scores[b])
            r, p = spearmanr(scores[a][m], scores[b][m])
            corr_rows.append({"a": a, "b": b, "rho": r, "p": p})
    corr_df = pd.DataFrame(corr_rows)
    corr_df["fdr"] = _bh(corr_df["p"])
    io.save_df(corr_df, OUT_M / "spatial_program_correlation.csv")
    corr_mat = pd.DataFrame(np.eye(len(PROGRAMS)), index=PROGRAMS, columns=PROGRAMS)
    for _, r in corr_df.iterrows():
        corr_mat.loc[r["a"], r["b"]] = r["rho"]; corr_mat.loc[r["b"], r["a"]] = r["rho"]

    # ---- 屏障-免疫负相关 + 置换检验 ----
    barrier_score = np.nanmean(np.column_stack([scores[p] for p in BARRIER]), axis=1)
    immune_score = np.nanmean(np.column_stack([scores[p] for p in IMMUNE]), axis=1)
    m = np.isfinite(barrier_score) & np.isfinite(immune_score)
    obs_rho, obs_p = spearmanr(barrier_score[m], immune_score[m])
    # 置换：保持各自 spot 身份，但重排免疫分数（破坏空间对应）
    rng = np.random.default_rng(0)
    nulls = []
    bs = barrier_score[m]; im = immune_score[m]
    for _ in range(1000):
        nulls.append(spearmanr(bs, rng.permutation(im))[0])
    nulls = np.array(nulls)
    perm_p = float(np.mean(np.abs(nulls) >= abs(obs_rho)))
    log.info("屏障-免疫 Spearman rho=%.3f (p=%.3g), 置换 p=%.3f", obs_rho, obs_p, perm_p)

    # ---- 表达匹配随机基因集阴性对照（spot 级特异性） ----
    # 每个基因在所有 spots 的均值表达
    if sp.issparse(X):
        gene_mean = np.asarray(X.mean(axis=0)).ravel()
    else:
        gene_mean = X.mean(axis=0)
    gene_mean_s = pd.Series(gene_mean, index=genes)
    deciles = pd.qcut(gene_mean_s, 10, labels=False, duplicates="drop")
    pool_by_dec = {}
    for g, d in deciles.items():
        pool_by_dec.setdefault(int(d), []).append(g)
    # 对每个屏障 program，在 barrier-high 与 barrier-low spots 间检验；null=同表达水平随机集
    median_b = np.nanmedian(barrier_score)
    is_high = barrier_score >= median_b
    enr_rows = []
    for p in BARRIER + IMMUNE:
        present = [g for g in GENE_SETS[p] if g in g2i]
        if len(present) < 3: continue
        idx = [g2i[g] for g in present]
        sub = X[:, idx].toarray() if sp.issparse(X) else X[:, idx]
        cpm = np.log1p(sub.astype(np.float64) / np.where(totals[:, None] > 0, totals[:, None], 1.0) * 1e6).mean(axis=1)
        obs_hi = np.nanmean(cpm[is_high]); obs_lo = np.nanmean(cpm[~is_high])
        # null: 每基因按表达分位随机替换
        null_hi = []
        for _ in range(N_PERM):
            rset = []
            for g in present:
                d = int(deciles.get(g, -1))
                pool = pool_by_dec.get(d, list(genes))
                rset.append(pool[rng.integers(len(pool))])
            ridx = [g2i[g] for g in rset]
            sub2 = X[:, ridx].toarray() if sp.issparse(X) else X[:, ridx]
            cpm2 = np.log1p(sub2.astype(np.float64) / np.where(totals[:, None] > 0, totals[:, None], 1.0) * 1e6).mean(axis=1)
            null_hi.append(np.nanmean(cpm2[is_high]) - np.nanmean(cpm2[~is_high]))
        obs_delta = obs_hi - obs_lo
        null_hi = np.array(null_hi)
        pval = float(np.mean(null_hi >= obs_delta)) if obs_delta > 0 else float(np.mean(null_hi <= obs_delta))
        enr_rows.append({"program": p, "n_genes": len(present),
                         "mean_barrier_high": obs_hi, "mean_barrier_low": obs_lo,
                         "delta_high_minus_low": obs_delta,
                         "null_delta_mean": float(null_hi.mean()),
                         "p_value": pval})
        log.info("特异性 [%s] high=%.3f low=%.3f delta=%.3f p=%.3f",
                 p, obs_hi, obs_lo, obs_delta, pval)
    enr = pd.DataFrame(enr_rows)
    enr["fdr"] = _bh(enr["p_value"])
    io.save_df(enr, OUT_M / "spatial_barrier_specificity_nulltest.csv")

    # 保存屏障-免疫对比摘要
    summary = {"n_spots": int(m.sum()), "n_sections": int(len(set(sample))),
               "barrier_immune_rho": float(obs_rho), "barrier_immune_p": float(obs_p),
               "barrier_immune_perm_p": perm_p,
               "barrier_high_n": int(is_high.sum()), "barrier_low_n": int((~is_high).sum())}
    io.save_json(summary, OUT_M / "spatial_barrier_immune_summary.json")

    # ===== 图 =====
    # Fig1: 程序相关热图
    fig, ax = plt.subplots(figsize=(7.5, 6))
    sns.heatmap(corr_mat, annot=True, fmt=".2f", cmap="RdBu_r", center=0, ax=ax,
                cbar_kws={"label": "Spearman rho (spot-level)"}, vmin=-1, vmax=1)
    ax.set_title(f"Program co-expression across spots (GSE171351, n={adata.shape[0]})")
    fig.tight_layout(); fig.savefig(OUT_F / "spatial_program_correlation_heatmap.png", dpi=300); plt.close(fig)

    # Fig2: 4 张切片的空间 map（barrier vs immune）
    sections = sorted(set(sample))
    fig, axes = plt.subplots(2, len(sections), figsize=(3.6 * len(sections), 7.2))
    if len(sections) == 1: axes = axes.reshape(2, 1)
    for j, sec in enumerate(sections):
        for rowi, (key, label, cmap) in enumerate(
                [("barrier", "Barrier (CAF/Endo/Excl)", "magma"),
                 ("immune", "Immune (Effector/TIS/APM)", "viridis")]):
            ax = axes[rowi, j]
            mask = sample == sec
            if coords is not None and mask.sum():
                sc = ax.scatter(coords[mask, 0], coords[mask, 1],
                                c=barrier_score[mask] if key == "barrier" else immune_score[mask],
                                s=8, cmap=cmap, vmin=0)
                ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
                ax.set_title(f"{sec}\n{label}", fontsize=9)
                plt.colorbar(sc, ax=ax, fraction=0.04)
    fig.suptitle("Spatial maps: barrier vs immune programs (GSE171351 Visium)", y=1.01)
    fig.tight_layout(); fig.savefig(OUT_F / "spatial_barrier_immune_maps.png", dpi=300,
                                   bbox_inches="tight"); plt.close(fig)

    # Fig3: barrier-high vs low 的各程序箱线 + 散点相关性
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    ax = axes[0]
    prog_order = IMMUNE + BARRIER  # 非循环免疫程序在前，循环（定义 barrier 分组）程序在后
    plot_df = pd.DataFrame({p: scores[p] for p in prog_order})
    plot_df["group"] = np.where(is_high, "barrier_high", "barrier_low")
    plot_df = plot_df.melt(id_vars="group", var_name="program", value_name="score")
    plot_df["program"] = pd.Categorical(plot_df["program"], categories=prog_order, ordered=True)
    sns.boxplot(data=plot_df, x="program", y="score", hue="group", order=prog_order, ax=ax,
                showfliers=False, palette={"barrier_high": "#C44E52", "barrier_low": "#4C72B0"})
    ax.tick_params(axis="x", rotation=30)
    # 视觉标注：右半区为循环程序（其差异由分组定义自带，仅作描述、不作机制证据）
    ytop = ax.get_ylim()[1]
    ax.axvspan(len(IMMUNE) - 0.5, len(prog_order) - 0.5, color="0.93", zorder=0)
    ax.text((len(IMMUNE) + len(prog_order)) / 2 - 0.5, ytop, "循环（定义分组）",
            ha="center", va="top", fontsize=8, color="#555", style="italic")
    ax.set_title("Program scores: barrier-high vs low spots")
    ax = axes[1]
    ax.scatter(barrier_score, immune_score, s=3, alpha=0.3, color="#55A868")
    ax.set_xlabel("Barrier score"); ax.set_ylabel("Immune score")
    ax.set_title(f"Barrier vs immune (rho={obs_rho:.2f}, perm_p={perm_p:.3f})")
    fig.tight_layout(); fig.savefig(OUT_F / "spatial_barrier_vs_immune.png", dpi=300); plt.close(fig)

    log.info("===== GSE171351 真实空间分析完成 =====")


def _bh(pvals):
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    order = np.argsort(p)
    fdr = np.empty(n)
    fdr[order] = np.minimum.accumulate(p[order] * n / np.arange(1, n + 1))
    return np.clip(fdr, 0, 1)


if __name__ == "__main__":
    main()
