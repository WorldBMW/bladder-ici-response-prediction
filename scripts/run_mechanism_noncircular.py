"""P1-C: 非循环机制验证（替换"用同一分数分组再检验富集"的恒真检验）。

两个独立的非循环检验：

  (a) 程序分 → ICI 应答的直接关联（IMvigor210 + GSE176307）
      对每个通路/免疫程序，用其每样本 ssGSEA 分数预测应答，
      报告 AUC 与单变量逻辑回归的 OR / Wald p。
      → 与"用程序定义分组再检验程序富集"无关，直接检验临床终点关联。

  (b) 空间邻域距离：barrier-high spots 是否与 T-cell(免疫效应)-high spots 空间隔离
      用两套 *不同* 的程序复合分定义两组（barrier = CAF/内皮/排除；
      tcell = 效应/TIS），计算 barrier-high 到最近 tcell-high spot 的中位距离，
      与"在切片内随机重排 tcell-high 标签"的置换零分布比较。
      → 不依赖"用 barrier 分数定义 barrier-high"的恒真结构。

输出：
  outputs/metrics/mechanism_program_vs_response.csv
  outputs/metrics/mechanism_spatial_neighborhood.csv
  outputs/figures/mechanism_program_response_auc.png
  outputs/figures/mechanism_spatial_neighborhood.png
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.metrics import roc_auc_score, average_precision_score
import statsmodels.api as sm

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import _fontsetup  # 运行时注册中文字体，避免缓存导致方框
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.pipeline import build_response_table
from bladder_ici.utils import io, logging as blog

ROOT = Path(__file__).resolve().parents[1]
OUT_M = ROOT / "outputs" / "metrics"
OUT_F = ROOT / "outputs" / "figures"
OUT_M.mkdir(parents=True, exist_ok=True)
OUT_F.mkdir(parents=True, exist_ok=True)

BARRIER = ["fibroblast_caf", "endothelial", "immune_exclusion"]
TCELL = ["immune_effector", "tcell_inflamed"]
# 参与应答关联检验的程序（覆盖屏障/免疫/效应/耐药）
PROGRAMS_TEST = ["immune_effector", "tcell_inflamed", "apm", "checkpoint",
                 "myeloid", "fibroblast_caf", "endothelial", "immune_exclusion",
                 "proliferation", "resistance_score", "response_score"]


def program_response_association(cfg, log):
    """检验 (a): 每样本程序分 vs 应答。"""
    rows = []
    for cohort_name in ["IMvigor210", "GSE176307"]:
        cohort = load_cohort(cohort_name, cfg, log)
        table = build_response_table(cfg, cohort)
        pw = table.pathway_df.copy()
        pw["patient_id"] = pw["patient_id"].astype(str)
        # 对齐到可评估样本（与 table.y 同序）
        pids = table.patient_ids.astype(str)
        y = np.asarray(table.y)
        pw = pw.set_index("patient_id").reindex(pids)
        log.info("[%s] 可评估 n=%d, 应答者=%d (%.1f%%)", cohort_name,
                 len(y), int(y.sum()), 100 * y.mean())

        for prog in PROGRAMS_TEST:
            if prog not in pw.columns:
                continue
            s = pw[prog].values.astype(float)
            m = np.isfinite(s)
            if m.sum() < 20 or len(np.unique(y[m])) < 2:
                continue
            s2 = s[m]; y2 = y[m]
            try:
                auc = roc_auc_score(y2, s2)
            except Exception:
                auc = np.nan
            ap = average_precision_score(y2, s2)
            # 单变量逻辑回归（标准化后报告 beta，原始尺度报告 OR）
            sd = s2.std()
            if sd <= 0:
                continue
            z = (s2 - s2.mean()) / sd
            X = sm.add_constant(z)
            try:
                fit = sm.Logit(y2, X).fit(disp=0)
                beta = float(fit.params[1])
                pval = float(fit.pvalues[1])
                or_per_sd = float(np.exp(beta))
            except Exception:
                beta, pval, or_per_sd = np.nan, np.nan, np.nan
            rows.append({"cohort": cohort_name, "program": prog,
                         "n": int(m.sum()), "n_responders": int(y2.sum()),
                         "auc": auc, "ap": ap,
                         "beta_std": beta, "or_per_1sd": or_per_sd, "p_value": pval})
    df = pd.DataFrame(rows)
    if len(df):
        df["fdr"] = _bh(df["p_value"].values)
    io.save_df(df, OUT_M / "mechanism_program_vs_response.csv")
    log.info("程序-应答关联:\n%s", df.to_string(index=False))
    return df


def spatial_neighborhood(log):
    """检验 (b): barrier-high 与 tcell-high spots 的空间邻域距离。"""
    df = pd.read_csv(OUT_M / "spatial_spot_scores.csv")
    df["barrier"] = df[BARRIER].mean(axis=1)
    df["tcell"] = df[TCELL].mean(axis=1)

    rng = np.random.default_rng(42)
    n_perm = 1000
    rows = []
    all_nulls = {}
    for sec, g in df.groupby("sampleID"):
        g = g.reset_index(drop=True)
        b = g["barrier"].values
        t = g["tcell"].values
        coords = g[["x", "y"]].values.astype(float)
        n = len(g)
        thr_b = np.quantile(b, 0.75)
        thr_t = np.quantile(t, 0.75)
        is_bhigh = b >= thr_b
        is_thigh = t >= thr_t
        n_b = int(is_bhigh.sum()); n_t = int(is_thigh.sum())
        if n_b < 2 or n_t < 2:
            log.info("切片 %s 跳过 (barrier_high=%d, tcell_high=%d)", sec, n_b, n_t)
            continue

        def median_nn(bmask, tmask):
            bc = coords[bmask]; tc = coords[tmask]
            # 排除自身重合（同 spot 双阳）：对角置大
            D = cdist(bc, tc)
            if np.array_equal(bmask, tmask):
                np.fill_diagonal(D, np.inf)
            d = D.min(axis=1)
            d = d[np.isfinite(d)]
            return float(np.median(d)) if len(d) else np.nan

        obs = median_nn(is_bhigh, is_thigh)
        nulls = []
        t_idx_all = np.where(is_thigh)[0]
        for _ in range(n_perm):
            perm = np.zeros(n, dtype=bool)
            perm[rng.choice(n, size=n_t, replace=False)] = True
            nulls.append(median_nn(is_bhigh, perm))
        nulls = np.array(nulls)
        # 单侧：观察到的中位距离是否大于零分布（空间隔离）
        p_far = float((nulls >= obs).mean())
        # 另单侧：是否小于零分布（空间共定位）
        p_near = float((nulls <= obs).mean())
        rows.append({"section": sec, "n_spots": n,
                     "n_barrier_high": n_b, "n_tcell_high": n_t,
                     "observed_median_nn": obs,
                     "null_median_mean": float(nulls.mean()),
                     "null_median_std": float(nulls.std()),
                     "ratio_obs_over_null": obs / float(nulls.mean()),
                     "p_segregation": p_far, "p_colocalization": p_near})
        all_nulls[sec] = nulls
        log.info("切片 %s: barrier_high=%d tcell_high=%d  obs_medNN=%.0f  null=%.0f±%.0f  ratio=%.3f  p_seg=%.3f",
                 sec, n_b, n_t, obs, nulls.mean(), nulls.std(),
                 obs / nulls.mean(), p_far)

    res = pd.DataFrame(rows)
    # 合并（跨切片）：把所有切片的 null 中位距离汇总为全局零分布，观察值取加权中位
    if len(res):
        pooled_null = np.concatenate([all_nulls[s] for s in res["section"]])
        # 全局观察：用各切片 obs 的中位（按 barrier_high 数加权）
        weights = res["n_barrier_high"].values
        pooled_obs = float(np.average(res["observed_median_nn"].values, weights=weights))
        pooled = {"section": "POOLED", "n_spots": int(res["n_spots"].sum()),
                  "n_barrier_high": int(res["n_barrier_high"].sum()),
                  "n_tcell_high": int(res["n_tcell_high"].sum()),
                  "observed_median_nn": pooled_obs,
                  "null_median_mean": float(pooled_null.mean()),
                  "null_median_std": float(pooled_null.std()),
                  "ratio_obs_over_null": pooled_obs / float(pooled_null.mean()),
                  "p_segregation": float((pooled_null >= pooled_obs).mean()),
                  "p_colocalization": float((pooled_null <= pooled_obs).mean())}
        res = pd.concat([res, pd.DataFrame([pooled])], ignore_index=True)
        log.info("合并 POOLED: obs=%.0f null=%.0f  ratio=%.3f  p_seg=%.3f",
                 pooled_obs, pooled_null.mean(), pooled_obs / pooled_null.mean(),
                 pooled["p_segregation"])
    io.save_df(res, OUT_M / "mechanism_spatial_neighborhood.csv")
    return res, all_nulls


def plot_program_response(df):
    order = ["immune_effector", "tcell_inflamed", "apm", "checkpoint", "myeloid",
             "fibroblast_caf", "endothelial", "immune_exclusion", "proliferation",
             "resistance_score", "response_score"]
    df = df.copy()
    df["program"] = pd.Categorical(df["program"], categories=order, ordered=True)
    df = df.sort_values("program")
    cohorts = list(df["cohort"].unique())
    fig, ax = plt.subplots(figsize=(10, 5))
    width = 0.35
    x = np.arange(len(order))
    for i, coh in enumerate(cohorts):
        sub = df[df["cohort"] == coh].set_index("program").reindex(order)
        vals = sub["auc"].values.astype(float)
        xs = x + (i - (len(cohorts) - 1) / 2) * width
        ax.bar(xs, vals, width, label=f"{coh} (n={int(sub['n'].iloc[0])})", alpha=0.85)
        # 每柱标注数值（纵轴从 0 起，无截断，读者可直接验证）
        for j, v in enumerate(vals):
            if np.isfinite(v):
                ax.text(xs[j], v + 0.012, f"{v:.2f}", ha="center", va="bottom", fontsize=7)
    ax.axhline(0.5, color="gray", ls="--", lw=1, label="随机 (AUC=0.5)")
    ax.set_xticks(x); ax.set_xticklabels(order, rotation=35, ha="right")
    ax.set_ylabel("AUC (程序分预测 ICI 应答)")
    ax.legend(); ax.set_ylim(0, 0.90)
    fig.tight_layout()
    fig.savefig(OUT_F / "mechanism_program_response_auc.png", dpi=300)
    plt.close(fig)


def plot_spatial(res, all_nulls):
    sections = [s for s in res["section"] if s != "POOLED"]
    fig, axes = plt.subplots(1, len(sections) + 1, figsize=(4 * (len(sections) + 1), 4))
    if len(sections) + 1 == 1:
        axes = [axes]
    for i, sec in enumerate(sections):
        ax = axes[i]
        nulls = all_nulls[sec]
        obs = float(res.loc[res["section"] == sec, "observed_median_nn"].iloc[0])
        ax.hist(nulls, bins=30, color="#4C72B0", alpha=0.7)
        ax.axvline(obs, color="#C44E52", lw=2, label=f"观察={obs:.0f}")
        ax.set_title(f"{sec}\nratio={obs/nulls.mean():.2f}, p_seg={(nulls>=obs).mean():.3f}")
        ax.set_xlabel("中位 NN 距离 (barrier→tcell)"); ax.legend(fontsize=8)
    # pooled
    ax = axes[-1]
    pooled_null = np.concatenate([all_nulls[s] for s in sections])
    pooled_obs = float(res.loc[res["section"] == "POOLED", "observed_median_nn"].iloc[0])
    ax.hist(pooled_null, bins=40, color="#55A868", alpha=0.7)
    ax.axvline(pooled_obs, color="#C44E52", lw=2, label=f"观察={pooled_obs:.0f}")
    ax.set_title(f"POOLED\nratio={pooled_obs/pooled_null.mean():.2f}, p_seg={(pooled_null>=pooled_obs).mean():.3f}")
    ax.set_xlabel("中位 NN 距离"); ax.legend(fontsize=8)
    fig.suptitle("非循环空间检验：barrier-high 与 T-cell-high spots 的邻域距离（vs 随机重排零分布）", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT_F / "mechanism_spatial_neighborhood.png", dpi=300)
    plt.close(fig)


def _bh(pvals):
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    order = np.argsort(p)
    fdr = np.empty(n)
    fdr[order] = np.minimum.accumulate(p[order] * n / np.arange(1, n + 1))
    return np.clip(fdr, 0, 1)


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    log.info("===== P1-C: 非循环机制验证 =====")
    df = program_response_association(cfg, log)
    plot_program_response(df)
    res, all_nulls = spatial_neighborhood(log)
    plot_spatial(res, all_nulls)
    log.info("===== P1-C 完成 =====")


if __name__ == "__main__":
    main()
