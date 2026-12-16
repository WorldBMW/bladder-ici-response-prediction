"""现有数据深挖（无需新数据）：
  1. 更多亚组分析（TMB 高低 / 免疫表型 / 既往 BCG / 性别）—— 基于训练 OOF
  2. 训练集特征子集消融 OOF 对比（增量加特征块，量化每块贡献）
  3. 校准曲线 / 决策曲线定量化解读（Brier、校准斜率、HL、ECE、DCA 净获益表）
注：IMvigor210 clinical 中 age 字段实为分类时长变量（非真实年龄），故未做年龄分层。
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from scipy.stats import chi2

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
from bladder_ici.pipeline import build_response_table
from bladder_ici.analysis import subgroup_performance
from bladder_ici.evaluation import binary_metrics, bootstrap_binary_metrics
from bladder_ici.utils import io, logging as blog
import run_step2_response_model as s2

ROOT = Path(__file__).resolve().parents[1]
OUT_M = ROOT / "outputs" / "metrics"
OUT_F = ROOT / "outputs" / "figures"
OUT_M.mkdir(parents=True, exist_ok=True)
OUT_F.mkdir(parents=True, exist_ok=True)

cfg = load_config()
log = blog.get_logger(demo=cfg.is_demo())


# =================== 1. 亚组分析 ===================
def exp_subgroups():
    log.info("===== 深挖1: 亚组分析（OOF） =====")
    oof = pd.read_csv(OUT_M / "response_oof.csv")
    oof["patient_id"] = oof["patient_id"].astype(str)
    oof = oof.set_index("patient_id")
    train = load_cohort("IMvigor210", cfg, log)
    bio = train.biomarkers.set_index("patient_id")
    clin = train.clinical.set_index("patient_id")

    specs = []
    if "tmb" in bio.columns and bio["tmb"].notna().any():
        med = bio["tmb"].median()
        specs.append(("TMB_high", (bio["tmb"] >= med).map({True: "TMB>=%.0f" % med, False: "TMB<%.0f" % med})))
    if "immune_phenotype" in bio.columns and bio["immune_phenotype"].notna().any():
        specs.append(("immune_phenotype", bio["immune_phenotype"].astype(str)))
    if "prior_bcg" in clin.columns:
        specs.append(("prior_bcg", clin["prior_bcg"].astype(str)))
    if "sex" in clin.columns:
        specs.append(("sex", clin["sex"].astype(str)))

    all_rows = []
    for name, series in specs:
        series.index = series.index.astype(str)
        common = oof.index.intersection(series.index[series.notna()])
        if len(common) < 20:
            log.warning("亚组 %s 有效样本过少(%d)，跳过", name, len(common)); continue
        sub = subgroup_performance(oof.loc[common, "y"], oof.loc[common, "prob"],
                                   series.loc[common])
        io.save_df(sub, OUT_M / f"subgroup_{name}.csv")
        log.info("亚组 %s:\n%s", name, sub.to_string(index=False))
        sub["stratification"] = name
        all_rows.append(sub)

    if all_rows:
        big = pd.concat(all_rows, ignore_index=True)
        io.save_df(big, OUT_M / "subgroup_all_extended.csv")
        # forest plot
        fig, ax = plt.subplots(figsize=(8, 0.5 * len(big) + 1.5))
        ys = np.arange(len(big))[::-1]
        labels = [f"{r['stratification']}:{r['subgroup']} (n={int(r['n'])})" for _, r in big.iterrows()]
        aucs = big["auc"].values
        lo = big["auc"].values - (big["auc"] - big.get("auc_lower", big["auc"])).values if "auc_lower" in big.columns else aucs
        hi = (big.get("auc_upper", big["auc"])).values if "auc_upper" in big.columns else aucs
        xerr = np.vstack([aucs - lo, hi - aucs])
        ax.errorbar(aucs, ys, xerr=xerr, fmt="o", color="#4C72B0", capsize=3)
        ax.axvline(0.5, color="gray", ls="--", lw=0.8)
        ax.set_yticks(ys); ax.set_yticklabels(labels, fontsize=8)
        ax.set_xlabel("AUC (95% CI)"); ax.set_title("Subgroup AUC (IMvigor210 OOF)")
        ax.set_xlim(0, 1)
        fig.tight_layout(); fig.savefig(OUT_F / "subgroup_auc_forest.png", dpi=300); plt.close(fig)


# =================== 2. 特征子集消融 ===================
def exp_ablation():
    log.info("===== 深挖2: 特征子集消融（训练集 OOF） =====")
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
    rows = []
    for tag, blocks, mdl in configs:
        r = s2._cv_fit(cfg, table, blocks, mdl, log, tag)
        if r:
            rows.append({k: v for k, v in r.items() if k != "result"})
    df = pd.DataFrame(rows)
    io.save_df(df, OUT_M / "feature_ablation_oof.csv")
    log.info("消融结果:\n%s", df[["tag", "n_features", "auc", "auc_lower", "auc_upper"]].to_string(index=False))

    fig, ax = plt.subplots(figsize=(9, 4.5))
    order = list(range(len(df)))
    ax.bar(order, df["auc"], yerr=[df["auc"] - df["auc_lower"], df["auc_upper"] - df["auc"]],
           capsize=4, color="#55A868", alpha=0.85)
    ax.axhline(0.5, color="gray", ls="--", lw=0.8)
    ax.set_xticks(order)
    ax.set_xticklabels([f"{t}\n({n}f)" for t, n in zip(df["tag"], df["n_features"])], fontsize=8, rotation=15)
    ax.set_ylabel("OOF AUC (95% CI)")
    ax.set_title("Feature-block ablation: incremental contribution (IMvigor210 nested 5x5 CV)")
    ax.set_ylim(0.4, 0.9)
    for i, v in enumerate(df["auc"]):
        ax.text(i, v + 0.008, f"{v:.3f}", ha="center", fontsize=8)
    fig.tight_layout(); fig.savefig(OUT_F / "feature_ablation_oof.png", dpi=300); plt.close(fig)


# =================== 3. 校准 / DCA 定量化 ===================
def exp_calibration_dca():
    log.info("===== 深挖3: 校准/DCA 定量化 =====")
    oof = pd.read_csv(OUT_M / "response_oof.csv").dropna(subset=["y", "prob"])
    y = oof["y"].astype(int).values
    p = oof["prob"].values.astype(float)
    n = len(y)
    prev = y.mean()

    # Brier
    brier = float(np.mean((p - y) ** 2))
    brier_ref = prev * (1 - prev)  # 常数预测=患病率的 Brier
    brier_skill = 1 - brier / brier_ref

    # 校准斜率 / 截距：logit(y) ~ logit(p)；用 prob 作为唯一自变量
    p_clip = np.clip(p, 1e-6, 1 - 1e-6)
    Xc = np.log(p_clip / (1 - p_clip)).reshape(-1, 1)
    lr = LogisticRegression(max_iter=2000).fit(Xc, y)
    cal_slope = float(lr.coef_[0, 0])
    cal_intercept = float(lr.intercept_[0])

    # 10 分箱校准 + Hosmer-Lemeshow + ECE
    bins = np.quantile(p, np.linspace(0, 1, 11))
    bins = np.unique(bins)
    bin_id = np.digitize(p, bins[1:-1])
    cal_rows = []
    hl_chi2 = 0.0
    ece = 0.0
    for b in sorted(np.unique(bin_id)):
        mask = bin_id == b
        nb = int(mask.sum())
        if nb == 0:
            continue
        obs = float(y[mask].mean())
        pred = float(p[mask].mean())
        exp = pred * nb
        exp0 = (1 - pred) * nb
        chi = (y[mask].sum() - exp) ** 2 / exp if exp > 0 else 0
        chi0 = ((~y[mask].astype(bool)).sum() - exp0) ** 2 / exp0 if exp0 > 0 else 0
        hl_chi2 += chi + chi0
        ece += nb * abs(obs - pred)
        cal_rows.append({"bin": int(b), "n": nb, "pred_mean": pred, "obs_rate": obs,
                         "gap": abs(obs - pred)})
    hl_p = float(1 - chi2.cdf(hl_chi2, max(1, len(cal_rows) - 2)))
    ece = ece / n
    cal_df = pd.DataFrame(cal_rows)

    # DCA 净获益
    thresholds = np.round(np.arange(0.01, 0.51, 0.01), 2)
    dca_rows = []
    for t in thresholds:
        tp = int(((p >= t) & (y == 1)).sum())
        fp = int(((p >= t) & (y == 0)).sum())
        nb_model = tp / n - fp / n * t / (1 - t)
        nb_all = prev - (1 - prev) * t / (1 - t)
        dca_rows.append({"threshold": t, "net_benefit_model": nb_model,
                         "net_benefit_all": nb_all, "net_benefit_none": 0.0})
    dca_df = pd.DataFrame(dca_rows)

    metrics = {
        "n": n, "prevalence": float(prev),
        "brier": brier, "brier_reference_constant": brier_ref, "brier_skill_score": brier_skill,
        "calibration_slope": cal_slope, "calibration_intercept": cal_intercept,
        "hosmer_lemeshow_chi2": float(hl_chi2), "hosmer_lemeshow_df": max(1, len(cal_rows) - 2),
        "hosmer_lemeshow_p": hl_p, "ece": float(ece),
    }
    io.save_json(metrics, OUT_M / "calibration_dca_metrics.json")
    io.save_df(cal_df, OUT_M / "calibration_bins.csv")
    io.save_df(dca_df, OUT_M / "dca_net_benefit.csv")
    log.info("校准/DCA 指标: Brier=%.3f (skill=%.3f) slope=%.3f intercept=%.3f HL_p=%.3f ECE=%.3f",
             brier, brier_skill, cal_slope, cal_intercept, hl_p, ece)

    # 合并图：左 校准曲线，右 DCA
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    ax = axes[0]
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4, label="ideal")
    ax.plot(cal_df["pred_mean"], cal_df["obs_rate"], "o-", color="#C44E52", label="model")
    ax.set_xlabel("Predicted probability"); ax.set_ylabel("Observed rate")
    ax.set_title(f"Calibration (Brier={brier:.3f}, slope={cal_slope:.2f}, ECE={ece:.3f})")
    ax.legend()
    ax = axes[1]
    ax.plot(dca_df["threshold"], dca_df["net_benefit_model"], color="#4C72B0", label="model")
    ax.plot(dca_df["threshold"], dca_df["net_benefit_all"], "k--", alpha=0.5, label="treat-all")
    ax.axhline(0, color="gray", lw=0.8, label="treat-none")
    ax.set_xlabel("Threshold"); ax.set_ylabel("Net benefit")
    ax.set_title("Decision curve analysis (OOF)")
    ax.legend()
    fig.tight_layout(); fig.savefig(OUT_F / "calibration_dca_quant.png", dpi=300); plt.close(fig)


def main():
    try:
        exp_subgroups()
    except Exception as e:
        log.exception("深挖1失败: %s", e)
    try:
        exp_ablation()
    except Exception as e:
        log.exception("深挖2失败: %s", e)
    try:
        exp_calibration_dca()
    except Exception as e:
        log.exception("深挖3失败: %s", e)
    log.info("===== 深挖实验完成 =====")


if __name__ == "__main__":
    main()
