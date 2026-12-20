"""实验D：外部验证偏弱（GSE176307 AUC~0.52）的归因分析。

量化两个因素的贡献：
  1) 特征覆盖缺口：GSE176307 缺临床/标志物 → 42 个模型特征中有 29 个被 0 填充
  2) 通路分批次偏移：ssGSEA 归一化是队列内的，跨队列存在系统性尺度偏移

对比方案（在 GSE176307 上预测）：
  - full_model（当前，29 列 0 填充）
  - full_model + 参考分位数标准化通路特征
  - pathway_only logistic（仅 11 个两队列都存在的通路特征，无 0 填充）
  - pathway_only logistic + 参考分位数标准化

输出：
  outputs/metrics/external_feature_coverage_gap.csv
  outputs/metrics/external_attribution_auc_comparison.csv
  outputs/metrics/pathway_shift_ks.csv
  outputs/figures/external_feature_coverage.png
  outputs/figures/pathway_shift_boxplot.png
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from scipy.stats import ks_2samp
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.pipeline import build_response_table, align_to_reference
from bladder_ici.evaluation import binary_metrics, bootstrap_binary_metrics
from bladder_ici.utils import logging as blog
from bladder_ici.features.gene_sets import GENE_SETS

ROOT = Path(__file__).resolve().parents[1]
OUT_M = ROOT / "outputs" / "metrics"
OUT_F = ROOT / "outputs" / "figures"
OUT_M.mkdir(parents=True, exist_ok=True)
OUT_F.mkdir(parents=True, exist_ok=True)

PATHWAY_COLS = list(GENE_SETS.keys()) + ["resistance_score", "response_score"]


def ref_quantile_norm(train_s, ext_s):
    """参考分位数标准化：把外部队列的值按秩映射到训练集的分位数值。"""
    tr = np.sort(train_s.dropna().values)
    n = len(tr)
    if n == 0:
        return ext_s.values
    ranks = ext_s.rank(method="average").values
    idx = np.clip(np.floor(ranks / (len(ext_s) + 1) * n).astype(int), 0, n - 1)
    return tr[idx]


def auc_with_ci(y, prob, cfg):
    met = binary_metrics(y, prob)
    ci = bootstrap_binary_metrics(y, prob, n_resamples=cfg.evaluation.bootstrap.n_resamples,
                                  alpha=cfg.evaluation.bootstrap.ci_alpha)
    return met, ci


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    log.info("===== 实验D: 外部验证归因分析（GSE176307）=====")

    model = joblib.load(ROOT / "outputs" / "models" / "response_final.joblib")
    feat_names = joblib.load(ROOT / "outputs" / "models" / "response_feature_names.joblib")
    pw_cols = [c for c in PATHWAY_COLS if c in feat_names]
    log.info("模型特征数=%d, 其中通路相关=%d", len(feat_names), len(pw_cols))

    tr = load_cohort("IMvigor210", cfg, log)
    t_tr = build_response_table(cfg, tr)
    train_X = t_tr.X[feat_names]
    from _sklearn_compat import patch_legacy_model  # 兼容旧版 sklearn 工件
    patch_legacy_model(model, train_X)

    ext = load_cohort("GSE176307", cfg, log)
    t_ext = build_response_table(cfg, ext)
    X_ext = align_to_reference(train_X, t_ext.X)
    y = t_ext.y

    # ---------- 1. 特征覆盖缺口表 ----------
    gap_rows = []
    for c in feat_names:
        col = X_ext[c]
        real = bool(col.notna().any() and col.std() > 0)
        gap_rows.append({"feature": c, "in_gse176307": real,
                         "std": float(col.std()) if real else 0.0})
    gap_df = pd.DataFrame(gap_rows)
    gap_df.to_csv(OUT_M / "external_feature_coverage_gap.csv", index=False)
    n_real = int(gap_df["in_gse176307"].sum())
    log.info("特征覆盖: %d/%d 真实, %d 个 0 填充", n_real, len(feat_names), len(feat_names) - n_real)

    # ---------- 2. 通路偏移 KS 检验 ----------
    ks_rows = []
    for c in pw_cols:
        a = train_X[c].dropna().values
        b = X_ext[c].dropna().values
        ks = ks_2samp(a, b)
        ks_rows.append({"pathway": c, "train_mean": float(a.mean()), "ext_mean": float(b.mean()),
                        "ks_stat": float(ks.statistic), "ks_p": float(ks.pvalue)})
    ks_df = pd.DataFrame(ks_rows).sort_values("ks_stat", ascending=False)
    ks_df.to_csv(OUT_M / "pathway_shift_ks.csv", index=False)
    log.info("通路偏移 KS (TOP5):\n%s", ks_df.head(5).to_string(index=False))

    # ---------- 3. 参考分位数标准化外部通路特征 ----------
    X_ext_q = X_ext.copy()
    for c in pw_cols:
        X_ext_q[c] = ref_quantile_norm(train_X[c], X_ext[c])

    # ---------- 4. 训练 pathway-only logistic（仅通路特征，无 0 填充） ----------
    pw_model = Pipeline([("imp", SimpleImputer(strategy="median")),
                         ("sc", StandardScaler()),
                         ("clf", LogisticRegression(max_iter=2000, C=1.0))])
    pw_model.fit(train_X[pw_cols].values, t_tr.y)

    # ---------- 5. AUC 对比 ----------
    rows = []
    for name, X_use, mdl in [
        ("full_model (29 cols zero-filled)", X_ext.values, model),
        ("full_model + quantile-norm pathways", X_ext_q.values, model),
        ("pathway_only logistic (11 real cols)", X_ext[pw_cols].values, pw_model),
        ("pathway_only + quantile-norm", X_ext_q[pw_cols].values, pw_model),
    ]:
        prob = mdl.predict_proba(X_use)[:, 1]
        met, ci = auc_with_ci(y, prob, cfg)
        row = {"method": name, "n": int(len(y)), "n_responders": int(y.sum()),
               "auc": met["auc"], "auc_lower": ci["auc"]["lower"],
               "auc_upper": ci["auc"]["upper"], "auprc": met["auprc"]}
        rows.append(row)
        log.info("  %-40s AUC=%.3f (%.3f–%.3f) AP=%.3f",
                 name, met["auc"], ci["auc"]["lower"], ci["auc"]["upper"], met["auprc"])
    pd.DataFrame(rows).to_csv(OUT_M / "external_attribution_auc_comparison.csv", index=False)

    # ---------- 图1：特征覆盖 ----------
    n_feat = len(gap_df)
    # 按是否真实存在排序（真实在前），让绿/红分块呈现，可读性更强
    plot_df = gap_df.copy().sort_values("in_gse176307", ascending=False).reset_index(drop=True)
    colors = plot_df["in_gse176307"].map({True: "#55A868", False: "#C44E52"})
    fig, ax = plt.subplots(figsize=(8.5, max(6.0, 0.22 * n_feat + 1.2)))
    ax.barh(plot_df["feature"][::-1], [1] * n_feat, color=colors[::-1],
            edgecolor="none", height=0.8)
    ax.set_xlim(0, 1.15); ax.set_xticks([])
    ax.tick_params(axis="y", labelsize=7, length=0, pad=2)
    ax.set_xlabel(f"Features present in GSE176307: {n_real}/{n_feat}  "
                  f"(green = real, red = zero-filled)", fontsize=9)
    for s in ["top", "right", "bottom"]:
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT_F / "external_feature_coverage.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ---------- 图2：通路分布偏移（训练 vs 外部 校正前/后） ----------
    ncol = len(pw_cols)
    fig, axes = plt.subplots(1, ncol, figsize=(2.4 * ncol, 4), sharey=False)
    if ncol == 1:
        axes = [axes]
    for i, c in enumerate(pw_cols):
        data = [train_X[c].dropna().values, X_ext[c].dropna().values, X_ext_q[c].dropna().values]
        bp = axes[i].boxplot(data, tick_labels=["train", "ext", "ext_QN"], patch_artist=True, showfliers=False)
        for patch, color in zip(bp["boxes"], ["#4C72B0", "#DD8452", "#55A868"]):
            patch.set_facecolor(color)
        axes[i].set_title(c, fontsize=9)
        axes[i].tick_params(labelsize=8)
    fig.suptitle("Pathway score distribution: train vs GSE176307 (before/after quantile norm)", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT_F / "pathway_shift_boxplot.png", dpi=300)
    plt.close(fig)

    log.info("===== 实验D 完成 =====")


if __name__ == "__main__":
    main()
