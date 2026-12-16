"""步骤 3：病理影像分支（计划书 3.3.4）。

在 TCGA-BLCA 上：
  1) 计算转录组耐药程序分；
  2) 单变量生存：耐药程序分、各形态学特征（TLS 密度、TSR、间质比例等）；
  3) 临床增量价值：临床基线模型 vs 临床+形态学，似然比检验（LRT）+ C-index 增量；
  4) 输出预后指标表与 KM 曲线，并按预设最低可发表标准（C-index>0.60）给出收束提示。
"""
import _bootstrap  # noqa: F401

import warnings

import numpy as np
import pandas as pd
from scipy.stats import chi2

from bladder_ici.config import load_config
from bladder_ici.data import load_cohort, preprocess
from bladder_ici.features import pathway_scores, resistance_program_score
from bladder_ici.models import SurvivalExperiment
from bladder_ici.utils import io, logging as blog
from bladder_ici.viz import plots

warnings.filterwarnings("ignore")


def _tcga_resistance(cfg, cohort):
    pw = pathway_scores(cohort.expr)  # samples x gene_sets, index=patient_id
    rp = cfg.features.resistance_program
    return resistance_program_score(pw, include=list(rp.include), exclude=list(rp.exclude),
                                    combine=rp.combine), pw


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    plots.setup_style(font=cfg.viz.font, style=cfg.viz.style, dpi=cfg.viz.dpi)

    try:
        tcga = load_cohort("TCGA_BLCA", cfg, log)
    except FileNotFoundError as e:
        log.warning("跳过步骤 3：TCGA_BLCA 数据缺失（%s）。下载 TCGA-BLCA 表达/临床/形态学后重跑。", e)
        return
    if tcga.morphology is None:
        log.error("TCGA_BLCA 缺少形态学特征（morphology.csv），影像分支无法运行。")
        return
    surv = SurvivalExperiment(cfg)
    resistance, pw = _tcga_resistance(cfg, tcga)
    log.info("TCGA-BLCA: n=%d, 已计算耐药程序分与形态学特征。", len(tcga.labels))

    # 合并 patient 级数据
    df = tcga.labels.merge(tcga.clinical, on="patient_id", how="left")
    df = df.merge(tcga.morphology, on="patient_id", how="left")
    df = df.merge(resistance.rename("resistance_score").reset_index(), on="patient_id", how="left")

    morph_cols = cfg.features.morphology.fields
    morph_num = [c for c in morph_cols if c in df.columns and pd.api.types.is_numeric_dtype(df[c])]
    time_col, event_col = cfg.survival.time_col, cfg.survival.event_col

    rows = []
    # 耐药程序分
    r = surv.univariate_score(df, "resistance_score", time_col, event_col)
    rows.append({"feature": "resistance_score", **r.summary, "c_index": r.c_index,
                 "hr": r.hr_high_vs_low, "logrank_p": r.p_value_logrank})
    # 形态学单变量
    for col in morph_num:
        r = surv.univariate_score(df, col, time_col, event_col)
        rows.append({"feature": col, **r.summary, "c_index": r.c_index,
                     "hr": r.hr_high_vs_low, "logrank_p": r.p_value_logrank})
    uni = pd.DataFrame(rows)
    io.save_df(uni, cfg.path("out_metrics") / "tcga_univariate_survival.csv")
    log.info("TCGA 单变量生存:\n%s", uni.to_string(index=False))

    # 临床增量价值：LRT + C-index 增量
    clinical_base = ["age"] + [c for c in ["stage", "grade"] if c in df.columns]
    baseline_df = preprocess.encode_categorical(df[clinical_base + [time_col, event_col]].dropna())
    cph0 = surv.fit_cox(baseline_df, [c for c in baseline_df.columns if c not in (time_col, event_col)],
                        time_col, event_col)
    cindex0 = float(cph0.concordance_index_)

    morph_df = preprocess.encode_categorical(df[clinical_base + morph_num + [time_col, event_col]].dropna())
    feat1 = [c for c in morph_df.columns if c not in (time_col, event_col)]
    cph1 = surv.fit_cox(morph_df, feat1, time_col, event_col)
    cindex1 = float(cph1.concordance_index_)

    ll0, ll1 = float(cph0.log_likelihood_), float(cph1.log_likelihood_)
    df_lrt = cph1.params_.shape[0] - cph0.params_.shape[0]
    D = -2 * (ll0 - ll1)
    p_lrt = float(1 - chi2.cdf(D, df_lrt)) if df_lrt > 0 else np.nan
    inc = {
        "model": "clinical + morphology", "c_index_baseline": cindex0, "c_index_full": cindex1,
        "c_index_increment": cindex1 - cindex0, "LRT_stat": float(D), "LRT_df": int(df_lrt),
        "LRT_p": p_lrt,
    }
    io.save_json(inc, cfg.path("out_metrics") / "tcga_clinical_increment.json")
    log.info("临床增量价值：C-index %.3f → %.3f (Δ=%.3f), LRT p=%.3g",
             cindex0, cindex1, cindex1 - cindex0, p_lrt)

    # KM：按耐药程序分中位数分层（排除 OS 缺失样本，避免 lifelines 报错）
    km_df = df[[time_col, event_col, "resistance_score"]].dropna()
    thr = km_df["resistance_score"].median()
    strata = (km_df["resistance_score"] > thr).astype(int).values
    plots.plot_km(km_df[time_col].values, km_df[event_col].values, strata,
                  title="TCGA-BLCA: resistance program (median split)",
                  path=f"{cfg.path('out_figures')}/km_tcga_resistance.png")

    # 预设最低可发表标准检查（计划书 3.3.10）
    best_morph_c = uni.loc[uni["feature"] != "resistance_score", "c_index"].max()
    if best_morph_c > 0.60:
        log.info("[达标] 形态学特征最高单变量 C-index=%.3f > 0.60，影像分支可进入正文。", best_morph_c)
    else:
        log.warning("[收束] 形态学 C-index 未达 0.60（%.3f），按预设规则影像结果降级为 supplementary。", best_morph_c)
    log.info("步骤 3 完成。")


if __name__ == "__main__":
    main()
