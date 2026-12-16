"""额外实验（基于已就绪的真实数据，无需新申请）：
  A. GSE32894 生存终点验证（补管线缺口）
  B. 耐药程序分多队列一致性比较（IMvigor210 / UC_GENOME / GSE32894 / TCGA_BLCA）
  C. 特征重要性 / SHAP 可解释性（已训练 response_final.joblib）
输出统一写入 outputs/metrics 与 outputs/figures。
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.models import SurvivalExperiment
from bladder_ici.features import pathway_scores, resistance_program_score
from bladder_ici.pipeline import build_response_table
from bladder_ici.utils import io, logging as blog

ROOT = Path(__file__).resolve().parents[1]
OUT_METRICS = ROOT / "outputs" / "metrics"
OUT_FIGURES = ROOT / "outputs" / "figures"
OUT_METRICS.mkdir(parents=True, exist_ok=True)
OUT_FIGURES.mkdir(parents=True, exist_ok=True)


def resistance_of(cfg, log, cohort_id):
    c = load_cohort(cohort_id, cfg, log)
    pw = pathway_scores(c.expr)
    rp = cfg.features.resistance_program
    res = resistance_program_score(pw, include=list(rp.include),
                                   exclude=list(rp.exclude), combine=rp.combine)
    return c, res


# ---------------- A. GSE32894 生存 ----------------
def exp_a_gse32894_survival(cfg, log):
    log.info("===== 实验A: GSE32894 生存终点验证 =====")
    c, res = resistance_of(cfg, log, "GSE32894")
    df = c.labels.merge(res.rename("resistance_score").reset_index(), on="patient_id", how="inner")
    sr = SurvivalExperiment(cfg).univariate_score(df, "resistance_score",
                                                   time_col="os_months", event_col="os_event")
    out = {"cohort": "GSE32894", "c_index": float(sr.c_index),
           "hr": float(sr.hr_high_vs_low), "logrank_p": float(sr.p_value_logrank),
           "n": int(sr.summary["n"]), "n_high": int(sr.summary["n_high"]),
           "n_low": int(sr.summary["n_low"])}
    io.save_json(out, OUT_METRICS / "gse32894_survival.json")
    log.info("GSE32894: C-index=%.3f HR=%.3f logrank_p=%.2e n=%d",
             out["c_index"], out["hr"], out["logrank_p"], out["n"])
    # KM 图
    from bladder_ici.viz import plots
    km = df[["os_months", "os_event", "resistance_score"]].dropna()
    strata = (km["resistance_score"] > km["resistance_score"].median()).astype(int).values
    plots.plot_km(km["os_months"].values, km["os_event"].values, strata,
                  title="GSE32894: resistance program (median split)",
                  path=str(OUT_FIGURES / "km_gse32894_resistance.png"))
    return out


# ---------------- B. 多队列耐药分一致性 ----------------
def exp_b_cohort_consistency(cfg, log):
    log.info("===== 实验B: 耐药程序分多队列一致性 =====")
    rows = []
    dist_data = {}
    for cid in ["IMvigor210", "UC_GENOME", "GSE32894", "TCGA_BLCA"]:
        try:
            c, res = resistance_of(cfg, log, cid)
        except Exception as e:
            log.warning("%s 耐药分计算失败: %s", cid, e); continue
        s = res.dropna()
        dist_data[cid] = s.values
        row = {"cohort": cid, "n": int(len(s)),
               "mean": float(s.mean()), "std": float(s.std()),
               "median": float(s.median()), "min": float(s.min()), "max": float(s.max())}
        # 有 OS 的算生存
        if c.labels is not None and {"os_months", "os_event"}.issubset(c.labels.columns):
            df = c.labels.merge(s.rename("resistance_score").reset_index(), on="patient_id", how="inner")
            if df[["os_months", "os_event"]].notna().all(axis=1).sum() > 10:
                try:
                    sr = SurvivalExperiment(cfg).univariate_score(df, "resistance_score",
                                                                   "os_months", "os_event")
                    row.update({"c_index": float(sr.c_index), "hr": float(sr.hr_high_vs_low),
                                "logrank_p": float(sr.p_value_logrank), "surv_n": int(sr.summary["n"])})
                except Exception as e:
                    log.warning("%s 生存分析失败: %s", cid, e)
        rows.append(row)
        log.info("%s: n=%d mean=%.3f std=%.3f%s",
                 cid, row["n"], row["mean"], row["std"],
                 f" c_index={row['c_index']:.3f}" if "c_index" in row else "")
    io.save_df(pd.DataFrame(rows), OUT_METRICS / "resistance_score_cohort_consistency.csv")

    # 箱线图（中文 + 统一配色 + 300dpi）
    fig, ax = plt.subplots(figsize=(7.5, 5.0))
    data = [dist_data[k] for k in dist_data]
    bp = ax.boxplot(data, labels=list(dist_data.keys()), patch_artist=True, showfliers=False,
                    medianprops=dict(color="#C53030", lw=2))
    palette = ["#2B6CB0", "#2F855A", "#DD6B20", "#805AD5"]
    for patch, c in zip(bp["boxes"], palette * 2):
        patch.set_facecolor(c); patch.set_alpha(0.75); patch.set_edgecolor("white")
    ax.set_ylabel("耐药程序分 (Resistance program score)")
    ax.set_title("图 10  各队列耐药程序分分布")
    ax.axhline(0, color="#9CA3AF", ls="--", lw=0.9)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT_FIGURES / "resistance_score_cohort_boxplot.png", dpi=300)
    plt.close(fig)
    return rows


# ---------------- C. SHAP 特征重要性 ----------------
def exp_c_shap(cfg, log):
    log.info("===== 实验C: 特征重要性 / SHAP 可解释性 =====")
    model = joblib.load(ROOT / "outputs" / "models" / "response_final.joblib")
    feat_names = joblib.load(ROOT / "outputs" / "models" / "response_feature_names.joblib")
    train = load_cohort("IMvigor210", cfg, log)
    table = build_response_table(cfg, train)
    X = table.X[feat_names]
    y = table.y
    log.info("SHAP 输入 X shape=%s, y 分布=%s", X.shape, dict(zip(*np.unique(y, return_counts=True))))

    from sklearn.pipeline import Pipeline
    import shap

    # 最终模型外层是 CalibratedClassifierCV，内层是 sklearn Pipeline，TreeExplainer
    # 只识别最末端的 LGBMClassifier；解包取出分类器与前置预处理，并把特征名映射回原名。
    inner = model.calibrated_classifiers_[0].estimator if hasattr(model, "calibrated_classifiers_") else model
    if hasattr(inner, "steps"):
        pre = Pipeline(inner.steps[:-1])
        clf = inner.steps[-1][1]
        X_in = pre.transform(X)
        sel = getattr(inner, "named_steps", {}).get("feat")
        if sel is not None and hasattr(sel, "get_support"):
            mask = sel.get_support()
            selected_names = [feat_names[i] for i, ok in enumerate(mask) if ok]
        else:
            selected_names = list(feat_names)
    else:
        clf = inner
        X_in = X.values
        selected_names = list(feat_names)
    log.info("SHAP 底层分类器: %s | 输入特征数: %d", type(clf).__name__, len(selected_names))

    explainer = shap.TreeExplainer(clf)
    shap_values = explainer.shap_values(X_in)
    # 二分类取正类（应答=1）
    if isinstance(shap_values, list):
        sv = shap_values[1]
    elif isinstance(shap_values, np.ndarray) and shap_values.ndim == 3:
        sv = shap_values[:, :, 1]
    else:
        sv = shap_values
    sv = np.asarray(sv)
    X_in_df = pd.DataFrame(X_in, columns=selected_names)

    # 1) mean(|SHAP|) 重要性表
    mean_abs = np.abs(sv).mean(axis=0)
    imp = pd.DataFrame({"feature": selected_names, "mean_abs_shap": mean_abs})
    imp = imp.sort_values("mean_abs_shap", ascending=False).reset_index(drop=True)
    io.save_df(imp, OUT_METRICS / "feature_importance_shap.csv")
    log.info("TOP5 特征:\n%s", imp.head(5).to_string(index=False))

    # 2) beeswarm 图（300dpi + 中文标题）
    fig = plt.figure(figsize=(10, 7))
    shap.summary_plot(sv, X_in_df, feature_names=selected_names, show=False, max_display=15)
    plt.title("图 20  SHAP 特征重要性蜂群图（full_model，IMvigor210）", fontsize=14, fontweight="bold", pad=12)
    plt.tight_layout()
    plt.savefig(OUT_FIGURES / "shap_beeswarm.png", dpi=300, bbox_inches="tight")
    plt.close("all")

    # 3) 柱状重要性图
    top = imp.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 5.5))
    ax.barh(top["feature"], top["mean_abs_shap"], color="#4C72B0")
    ax.set_xlabel("mean(|SHAP value|)")
    ax.set_title("Feature importance (SHAP, IMvigor210 OOF)")
    fig.tight_layout()
    fig.savefig(OUT_FIGURES / "feature_importance_bar.png", dpi=300)
    plt.close(fig)
    return imp


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    results = {}
    try:
        results["A_gse32894_survival"] = exp_a_gse32894_survival(cfg, log)
    except Exception as e:
        log.exception("实验A失败: %s", e)
    try:
        results["B_cohort_consistency"] = exp_b_cohort_consistency(cfg, log)
    except Exception as e:
        log.exception("实验B失败: %s", e)
    try:
        results["C_shap"] = "done"
        exp_c_shap(cfg, log)
    except Exception as e:
        log.exception("实验C失败: %s", e)
    log.info("===== 额外实验完成 =====")
    for k, v in results.items():
        log.info("  %s: %s", k, v if not isinstance(v, list) else f"{len(v)} rows")


if __name__ == "__main__":
    main()
