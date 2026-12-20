"""减分1改进（稳健版）：通路级 ComBat 批次校正 + 共同特征模型。

对 11 个 ssGSEA 通路分数（samples x programs）跨队列 ComBat（batch=cohort，
covariate=response 保留生物学信号），再：
  (a) 校正后通路分喂给已保存的 full_model（临床/标志物仍按原对齐，缺失→0）
  (b) 共同特征模型：仅用 11 个校正后通路分在 IMvigor210 重训 logistic → 外部无 0 填充
对比：未校正 full_model / 未校正 pathway-only（实验D基线）/ 校正 full / 校正 common。
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from pycombat import Combat
from sklearn.linear_model import LogisticRegression

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

PIPE = Path(__file__).resolve().parents[1] / "pipelines"
sys.path.insert(0, str(PIPE))
import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.pipeline import build_response_table, align_to_reference
from bladder_ici.features.pathways import pathway_scores
from bladder_ici.evaluation import binary_metrics, bootstrap_binary_metrics
from bladder_ici.utils import io, logging as blog

ROOT = Path(__file__).resolve().parents[1]
cfg = load_config()
log = blog.get_logger(demo=cfg.is_demo())
OUT_M = ROOT / "outputs" / "metrics"
OUT_F = ROOT / "outputs" / "figures"
EXT_COHORTS = ["GSE176307", "GSE328930"]


def to_log2cpm(expr):
    e = expr.astype(float).clip(lower=0)
    tot = e.sum(axis=0).replace(0, np.nan)
    return np.log2(e.divide(tot, axis=1) * 1e6 + 1.0)


def cohort_scores(cid, common_genes=None):
    """返回 (pathway_scores_df[samples x programs], response_series, patient_ids)。"""
    co = load_cohort(cid, cfg, log)
    expr = co.expr.copy()
    expr.index = expr.index.astype(str).str.upper()
    if expr.index.duplicated().any():
        expr = expr.groupby(level=0).mean()
    if common_genes is not None:
        expr = expr.loc[expr.index.intersection(common_genes)]
    lab = co.labels.copy()
    lab["patient_id"] = lab["patient_id"].astype(str)
    lab2 = lab.dropna(subset=["response"]).set_index("patient_id")
    cols = [c for c in expr.columns if str(c) in lab2.index]
    expr = expr[cols]
    e = to_log2cpm(expr)
    e.columns = [str(c) for c in e.columns]
    scores = pathway_scores(e)  # index=patient_id, cols=programs
    scores = scores.reindex([str(c) for c in cols])
    resp = lab2.loc[scores.index, "response"].astype(int).values
    return scores, resp, list(scores.index)


def safe_combat(Y, batches, cov=None):
    """ComBat 后清理 NaN/inf（低方差基因可能产生 NaN）。"""
    cb = Combat(mode="p")
    X = cb.fit_transform(Y, batches, X=cov)
    X = np.asarray(X, dtype=float)
    X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
    return X


def main():
    log.info("===== 减分1（稳健版）：通路级 ComBat 外部验证 =====")
    # 先取一次共享基因（保证三队列通路分基于相同基因集）
    exprs = {}
    for cid in ["IMvigor210"] + EXT_COHORTS:
        co = load_cohort(cid, cfg, log)
        e = co.expr.copy(); e.index = e.index.astype(str).str.upper()
        if e.index.duplicated().any(): e = e.groupby(level=0).mean()
        exprs[cid] = e
    common = set(exprs["IMvigor210"].index)
    for cid in EXT_COHORTS: common &= set(exprs[cid].index)
    common = sorted(common)
    log.info("共享基因数: %d", len(common))

    # 每队列通路分（共享基因）
    scores_raw, resps, pids_all = {}, {}, {}
    for cid in ["IMvigor210"] + EXT_COHORTS:
        s, r, p = cohort_scores(cid, common)
        scores_raw[cid] = s; resps[cid] = r; pids_all[cid] = p
        log.info("%s: 通路分 %s", cid, s.shape)

    programs = list(scores_raw["IMvigor210"].columns)

    # ---- 合并（IMvigor210 + 两外部）做 ComBat ----
    blocks = []
    batches = []
    cov = []
    for cid in ["IMvigor210"] + EXT_COHORTS:
        blocks.append(scores_raw[cid][programs].values)
        batches.extend([cid] * len(scores_raw[cid]))
        cov.extend(resps[cid].tolist())
    Y = np.vstack(blocks).astype(float)
    batches = np.array(batches); cov = np.array(cov)
    Y = np.nan_to_num(Y, nan=0.0)
    log.info("合并通路矩阵 %s, 含 NaN 行: %d", Y.shape, int(np.isnan(Y).any(axis=1).sum()))

    Yc = safe_combat(Y, batches, cov=cov.reshape(-1, 1))
    corr_df = pd.DataFrame(Yc, columns=programs)
    # 切回各队列
    scores_corr = {}
    i = 0
    for cid in ["IMvigor210"] + EXT_COHORTS:
        n = len(scores_raw[cid])
        scores_corr[cid] = pd.DataFrame(Yc[i:i+n], columns=programs, index=pids_all[cid])
        i += n
    log.info("ComBat 完成（含 response 协变量）")

    # ---- 准备模型 ----
    train = load_cohort("IMvigor210", cfg, log)
    train_tab = build_response_table(cfg, train)
    feat_names = joblib.load(cfg.path("out_models") / "response_feature_names.joblib")
    full_model = joblib.load(cfg.path("out_models") / "response_final.joblib")
    train_X_full = train_tab.X[feat_names]
    from _sklearn_compat import patch_legacy_model  # 兼容旧版 sklearn 工件
    patch_legacy_model(full_model, train_X_full)
    tr_pids = [str(p) for p in train_tab.patient_ids]

    # 共同特征模型：校正后通路分（11）重训
    Xtr_cm = scores_corr["IMvigor210"].reindex(tr_pids)[programs].values
    ytr = np.asarray(train_tab.y)
    log.info("共同特征模型训练: Xtr %s, y sum %d, 各列 std: %s",
             Xtr_cm.shape, int(ytr.sum()),
             np.round(Xtr_cm.std(axis=0), 3).tolist())
    common_model = LogisticRegression(max_iter=3000, class_weight="balanced").fit(Xtr_cm, ytr)
    log.info("共同特征模型训练完成 | 预测概率训练集 std=%.3f",
             float(common_model.predict_proba(Xtr_cm)[:, 1].std()))

    # 未校正 pathway-only 基线模型（实验D复现）：用原始通路分
    Xtr_raw = scores_raw["IMvigor210"].reindex(tr_pids)[programs].values
    pw_model = LogisticRegression(max_iter=3000, class_weight="balanced").fit(Xtr_raw, ytr)

    # ---- 评估 ----
    rows = []
    roc = {}
    for cid in EXT_COHORTS:
        ext = load_cohort(cid, cfg, log)
        ext_tab = build_response_table(cfg, ext)
        epids = [str(p) for p in ext_tab.patient_ids]
        y = np.asarray(ext_tab.y)

        ext_raw = scores_raw[cid].reindex(epids)[programs].values
        ext_corr = scores_corr[cid].reindex(epids)[programs].values
        ext_X_full_aligned = align_to_reference(train_X_full, ext_tab.X)

        probs = {
            "1_full_baseline": full_model.predict_proba(ext_X_full_aligned.values)[:, 1],
            "2_pathway_only_baseline": pw_model.predict_proba(ext_raw)[:, 1],
            "3_full_ComBat": full_model.predict_proba(
                _replace_pw(ext_X_full_aligned, programs, ext_corr, feat_names).values)[:, 1],
            "4_common_feature_ComBat": common_model.predict_proba(ext_corr)[:, 1],
        }
        for tag, pp in probs.items():
            pp = np.nan_to_num(pp, nan=0.5)
            roc[(cid, tag)] = (y, pp)
            met = binary_metrics(y, pp)
            ci = bootstrap_binary_metrics(y, pp, n_resamples=1000, alpha=0.05)
            rows.append({"cohort": cid, "model": tag, "n": len(y),
                         "n_responders": int(y.sum()), "auc": met["auc"],
                         "auprc": met["auprc"], "auc_lower": ci["auc"]["lower"],
                         "auc_upper": ci["auc"]["upper"]})
            log.info("%s %-28s AUC=%.3f (%.3f-%.3f)", cid, tag, met["auc"],
                     ci["auc"]["lower"], ci["auc"]["upper"])

    res = pd.DataFrame(rows)
    io.save_df(res, OUT_M / "external_validation_combat_comparison.csv")

    # ---- 图（统一英文科研风格）----
    from sklearn.metrics import roc_curve
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent))
    import fig_style as _fs
    _fs.apply()
    fig, axes = plt.subplots(1, 2, figsize=(6.27, 2.56))
    tags = ["1_full_baseline", "2_pathway_only_baseline", "3_full_ComBat", "4_common_feature_ComBat"]
    tag_en = {"1_full_baseline": "full_model (0-fill)",
              "2_pathway_only_baseline": "pathway-only (uncorrected)",
              "3_full_ComBat": "full_model (ComBat)",
              "4_common_feature_ComBat": "common-feature (ComBat)"}
    palette = [_fs.PALETTE["red"], _fs.PALETTE["green"], _fs.PALETTE["orange"], _fs.PALETTE["blue"]]
    for ax, cid in zip(axes, EXT_COHORTS):
        for tag, c in zip(tags, palette):
            yy, pp = roc[(cid, tag)]
            fpr, tpr, _ = roc_curve(yy, pp)
            ax.plot(fpr, tpr, color=c, lw=1.9, label=f"{tag_en[tag]} (AUC={binary_metrics(yy,pp)['auc']:.3f})")
        ax.plot([0, 1], [0, 1], "--", color=_fs.PALETTE["gray"], alpha=0.7, label="Reference")
        ax.set_xlabel("1 \u2212 Specificity (FPR)"); ax.set_ylabel("Sensitivity (TPR)")
        ax.set_title(f"{cid} (n={len(yy)})")
        ax.legend(fontsize=7.2, loc="lower right", frameon=True)
        _fs.style_ax(ax)
    fig.tight_layout()
    fig.savefig(OUT_F / "external_combat_roc.png", dpi=300, facecolor="white")
    plt.close(fig)

    pivot = res.pivot(index="cohort", columns="model", values="auc")[tags]
    fig, ax = plt.subplots(figsize=(6.27, 2.93))
    x = np.arange(len(pivot.index)); w = 0.2
    for i, col in enumerate(pivot.columns):
        ax.bar(x + (i - 1.5) * w, pivot[col].values, w, label=col)
    ax.axhline(0.5, color="gray", ls="--", lw=0.8)
    ax.set_xticks(x); ax.set_xticklabels(pivot.index)
    ax.set_ylabel("External AUC"); ax.set_ylim(0.3, 0.9)
    ax.legend(fontsize=7); ax.set_title("External AUC: baseline → pathway-only → ComBat → common-feature")
    for i, col in enumerate(pivot.columns):
        for j, v in enumerate(pivot[col].values):
            ax.text(j + (i - 1.5) * w, v + 0.006, f"{v:.2f}", ha="center", fontsize=6)
    fig.tight_layout(); fig.savefig(OUT_F / "external_combat_auc_bars.png", dpi=300); plt.close(fig)
    log.info("===== 完成 =====")


def _replace_pw(ext_X_full_aligned, programs, ext_corr, feat_names):
    X = ext_X_full_aligned.copy()
    arr = np.array(X.values, copy=True)
    for j, p in enumerate(programs):
        if p in X.columns:
            idx = list(X.columns).index(p)
            arr[:, idx] = ext_corr[:, j]
    return pd.DataFrame(arr, columns=X.columns, index=X.index)


if __name__ == "__main__":
    main()
