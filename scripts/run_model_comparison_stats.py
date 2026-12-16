"""审稿意见 P1-A：多模态增量的统计检验。
对各特征块的配对 OOF 预测计算：
  1. DeLong 检验（配对 ROC 曲线差异，Sun & Xu 2014 midrank 算法）
  2. NRI（净重新分类改善，含连续 NRI 与患病率阈值分类 NRI）
  3. IDI（综合判别改善）
输出: outputs/metrics/model_comparison_stats.csv + .json
      outputs/figures/delong_nri_idi.png
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

PIPE = Path(__file__).resolve().parents[1] / "pipelines"
sys.path.insert(0, str(PIPE))
import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.pipeline import build_response_table
from bladder_ici.utils import io, logging as blog
import run_step2_response_model as s2

ROOT = Path(__file__).resolve().parents[1]
OUT_M = ROOT / "outputs" / "metrics"
OUT_F = ROOT / "outputs" / "figures"
OUT_M.mkdir(parents=True, exist_ok=True)
OUT_F.mkdir(parents=True, exist_ok=True)

cfg = load_config()
log = blog.get_logger(demo=cfg.is_demo())


# =================== DeLong (paired) ===================
def _compute_midrank(x):
    J = np.argsort(x)
    Z = x[J]
    N = len(x)
    T = np.zeros(N, dtype=float)
    i = 0
    while i < N:
        j = i
        while j < N and Z[j] == Z[i]:
            j += 1
        T[i:j] = 0.5 * (i + j - 1) + 1
        i = j
    T2 = np.empty(N, dtype=float)
    T2[J] = T
    return T2


def _fast_delong_auc_var_cov(predictions_sorted, labels_sorted):
    """predictions_sorted: (m, n) 已按 labels 排序（1 在前）；labels_sorted 已排序。"""
    m, n = predictions_sorted.shape
    cases = np.sum(labels_sorted == 1)
    controls = n - cases
    preds = predictions_sorted
    t_x = np.empty((m, cases))
    t_y = np.empty((m, controls))
    for r in range(m):
        t_x[r] = _compute_midrank(preds[r, :cases])
        t_y[r] = _compute_midrank(preds[r, cases:])
    t_z = np.empty((m, n))
    for r in range(m):
        t_z[r] = _compute_midrank(preds[r, :])
    auc = (t_z[:, :cases].sum(axis=1) / (cases * controls)
           - (cases + 1) / (2 * controls))
    # structural components
    v10 = np.zeros((m, cases))
    v01 = np.zeros((m, controls))
    for r in range(m):
        v10[r] = (t_x[r] - 0.5) / controls
        v01[r] = (t_y[r] - 0.5) / cases
    # covariance
    s10 = np.cov(v10, bias=1) if m > 1 else np.array([[np.var(v10, ddof=0)]])
    s01 = np.cov(v01, bias=1) if m > 1 else np.array([[np.var(v01, ddof=0)]])
    s10 = np.atleast_2d(s10)
    s01 = np.atleast_2d(s01)
    var_cov = s10 / cases + s01 / controls
    return auc, var_cov


def delong_test(y_true, score_a, score_b):
    """两配对 ROC 曲线的 DeLong 检验。返回 dict(auc_a, auc_b, delta, z, p)."""
    y = np.asarray(y_true).astype(int)
    order = np.argsort(-y)  # 1 在前
    labels_sorted = y[order]
    preds = np.vstack([score_a, score_b])[:, order]
    auc, vc = _fast_delong_auc_var_cov(preds, labels_sorted)
    delta = auc[0] - auc[1]
    var = vc[0, 0] + vc[1, 1] - 2 * vc[0, 1]
    var = max(var, 1e-12)
    z = delta / np.sqrt(var)
    p = 2 * (1 - norm.cdf(abs(z)))
    return {"auc_a": float(auc[0]), "auc_b": float(auc[1]),
            "delta": float(delta), "z": float(z), "p": float(p)}


# =================== NRI / IDI ===================
def nri_idi(y_true, p_old, p_new, cutoff=None):
    y = np.asarray(y_true).astype(int)
    p_old = np.asarray(p_old); p_new = np.asarray(p_new)
    if cutoff is None:
        cutoff = float(np.mean(y))  # 患病率阈值
    # 分类 NRI
    old_high = p_old >= cutoff
    new_high = p_new >= cutoff
    ev = y == 1
    nev = y == 0
    p_up_ev = np.mean(new_high[ev] & ~old_high[ev]) if ev.sum() else 0.0
    p_down_ev = np.mean(~new_high[ev] & old_high[ev]) if ev.sum() else 0.0
    p_up_nev = np.mean(new_high[nev] & ~old_high[nev]) if nev.sum() else 0.0
    p_down_nev = np.mean(~new_high[nev] & old_high[nev]) if nev.sum() else 0.0
    nri_cat = (p_up_ev - p_down_ev) - (p_up_nev - p_down_nev)
    # 连续 NRI（Pencina）：事件中 p_new>p_old 比例 - 非事件中 p_new>p_old 比例
    p_up_ev_c = np.mean(p_new[ev] > p_old[ev]) if ev.sum() else 0.0
    p_down_ev_c = np.mean(p_new[ev] < p_old[ev]) if ev.sum() else 0.0
    p_up_nev_c = np.mean(p_new[nev] > p_old[nev]) if nev.sum() else 0.0
    p_down_nev_c = np.mean(p_new[nev] < p_old[nev]) if nev.sum() else 0.0
    nri_cont = (p_up_ev_c - p_down_ev_c) - (p_up_nev_c - p_down_nev_c)
    # IDI
    mean_new_ev = np.mean(p_new[ev]) if ev.sum() else 0.0
    mean_old_ev = np.mean(p_old[ev]) if ev.sum() else 0.0
    mean_new_nev = np.mean(p_new[nev]) if nev.sum() else 0.0
    mean_old_nev = np.mean(p_old[nev]) if nev.sum() else 0.0
    idi = (mean_new_ev - mean_old_ev) - (mean_new_nev - mean_old_nev)
    # IDI 近似方差 + 检验（Pencina 近似）
    n = len(y)
    var_idi = np.var(p_new[ev] - p_old[ev]) / max(ev.sum(), 1) + \
              np.var(p_new[nev] - p_old[nev]) / max(nev.sum(), 1)
    z_idi = idi / np.sqrt(max(var_idi, 1e-12))
    p_idi = 2 * (1 - norm.cdf(abs(z_idi)))
    return {"cutoff": float(cutoff), "nri_categorical": float(nri_cat),
            "nri_continuous": float(nri_cont), "idi": float(idi),
            "idi_z": float(z_idi), "idi_p": float(p_idi)}


def main():
    log.info("===== P1-A: 配对 OOF DeLong / NRI / IDI =====")
    train = load_cohort("IMvigor210", cfg, log)
    table = build_response_table(cfg, train)

    configs = [
        ("clinical_only", ["clinical"], "logistic"),
        ("biomarkers_only", ["biomarkers"], "logistic"),
        ("pathway_only", ["pathway_scores"], "logistic"),
        ("clinical+biomarkers", ["clinical", "biomarkers"], "lightgbm"),
        ("clinical+pathway", ["clinical", "pathway_scores"], "lightgbm"),
        ("biomarkers+pathway", ["biomarkers", "pathway_scores"], "lightgbm"),
        ("full", ["clinical", "biomarkers", "pathway_scores"], "lightgbm"),
    ]

    oof_map = {}
    auc_map = {}
    for tag, blocks, mdl in configs:
        r = s2._cv_fit(cfg, table, blocks, mdl, log, tag)
        if r is None:
            continue
        oof = r["result"].oof.sort_values("patient_id").reset_index(drop=True)
        oof_map[tag] = oof.set_index("patient_id")
        auc_map[tag] = float(r["auc"])
        log.info("[%s] n=%d AUC=%.3f", tag, len(oof), auc_map[tag])

    # 配对对齐
    base = oof_map["full"]
    wide = base[["y"]].copy()
    for tag in oof_map:
        wide[f"prob_{tag}"] = oof_map[tag]["prob"]
    wide = wide.dropna()
    y = wide["y"].astype(int).values
    log.info("配对样本 n=%d (应答率=%.3f)", len(wide), y.mean())

    # 关键比较：a 是"新/更全"模型，b 是基线（增量 = a - b）
    comparisons = [
        ("full", "clinical+biomarkers", "full vs clinical+biomarkers (加通路程序)"),
        ("full", "clinical_only", "full vs clinical (三模态 vs 临床)"),
        ("full", "biomarkers_only", "full vs biomarkers"),
        ("clinical+biomarkers", "clinical_only", "clinical+biomarkers vs clinical (加生物标志物)"),
        ("clinical+pathway", "clinical_only", "clinical+pathway vs clinical (加通路)"),
        ("biomarkers+pathway", "biomarkers_only", "biomarkers+pathway vs biomarkers"),
        ("full", "pathway_only", "full vs pathway_only"),
        ("clinical+biomarkers", "biomarkers_only", "clinical+biomarkers vs biomarkers (加临床)"),
    ]

    rows = []
    for tag_a, tag_b, desc in comparisons:
        pa = wide[f"prob_{tag_a}"].values
        pb = wide[f"prob_{tag_b}"].values
        dl = delong_test(y, pa, pb)
        ni = nri_idi(y, pb, pa)  # old=b, new=a
        rows.append({"comparison": desc, "tag_a": tag_a, "tag_b": tag_b,
                     "auc_a": dl["auc_a"], "auc_b": dl["auc_b"],
                     "delta_auc": dl["delta"], "delong_z": dl["z"], "delong_p": dl["p"],
                     "cutoff": ni["cutoff"], "nri_categorical": ni["nri_categorical"],
                     "nri_continuous": ni["nri_continuous"], "idi": ni["idi"],
                     "idi_p": ni["idi_p"]})

    df = pd.DataFrame(rows)
    io.save_df(df, OUT_M / "model_comparison_stats.csv")
    log.info("统计检验结果:\n%s", df.to_string(index=False))

    # 保存逐患者配对预测（供外部复用）
    io.save_df(wide.reset_index(), OUT_M / "paired_oof_predictions.csv")

    # 图：ΔAUC + DeLong p，NRI/IDI
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
    plt.rcParams["axes.unicode_minus"] = False

    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    ys = np.arange(len(df))[::-1]
    labels = [c.replace(" vs ", "\nvs ") for c in df["comparison"]]

    ax = axes[0]
    colors = ["#C44E52" if p < 0.05 else "#4C72B0" for p in df["delong_p"]]
    ax.barh(ys, df["delta_auc"], color=colors, alpha=0.85)
    ax.axvline(0, color="gray", lw=0.8)
    ax.set_yticks(ys); ax.set_yticklabels(labels, fontsize=7)
    ax.set_xlabel("Δ AUC (a − b)"); ax.set_title("DeLong: ΔAUC (red=p<0.05)")
    for i, (v, p) in enumerate(zip(df["delta_auc"], df["delong_p"])):
        ax.text(v + (0.002 if v >= 0 else -0.002), ys[i],
                f"{v:+.3f}\np={p:.3f}", va="center",
                ha="left" if v >= 0 else "right", fontsize=6.5)

    ax = axes[1]
    ax.barh(ys, df["nri_continuous"], color="#55A868", alpha=0.85)
    ax.axvline(0, color="gray", lw=0.8)
    ax.set_yticks(ys); ax.set_yticklabels(labels, fontsize=7)
    ax.set_xlabel("continuous NRI"); ax.set_title("NRI (continuous)")

    ax = axes[2]
    idi_colors = ["#C44E52" if p < 0.05 else "#8172B3" for p in df["idi_p"]]
    ax.barh(ys, df["idi"], color=idi_colors, alpha=0.85)
    ax.axvline(0, color="gray", lw=0.8)
    ax.set_yticks(ys); ax.set_yticklabels(labels, fontsize=7)
    ax.set_xlabel("IDI"); ax.set_title("IDI (red=p<0.05)")
    fig.tight_layout(); fig.savefig(OUT_F / "delong_nri_idi.png", dpi=300); plt.close(fig)
    log.info("===== P1-A 完成 =====")


if __name__ == "__main__":
    main()
