"""步骤 7：验证与评价（计划书 3.3.8）。

- 外部应答验证：在 GSE176307 等外部队列上用主模型预测，报告 AUC/AP + Bootstrap CI；
- 单标志物基线对比（PD-L1 IC）+ NRI/IDI 增量；
- 外部生存终点校验（UC-GENOME 等）：耐药程序分与生存的关联；
- 亚组分析：按 PD-L1 高低、既往铂类治疗分层（在训练 OOF 上）。
"""
import _bootstrap  # noqa: F401

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from bladder_ici.analysis import subgroup_performance
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort, load_response_datasets
from bladder_ici.evaluation import (binary_metrics, bootstrap_binary_metrics,
                                    metrics as M, nri, idi)
from bladder_ici.features import pathway_scores, resistance_program_score
from bladder_ici.models import SurvivalExperiment
from bladder_ici.pipeline import align_to_reference, build_response_table
from bladder_ici.utils import io, logging as blog
from bladder_ici.viz import plots

import run_step2_response_model as step2  # noqa: E402

warnings.filterwarnings("ignore")


def _load_or_train(cfg, log):
    try:
        import joblib
        model = joblib.load(cfg.path("out_models") / "response_final.joblib")
        feat_names = joblib.load(cfg.path("out_models") / "response_feature_names.joblib")
        log.info("已加载已训练主模型。")
        # 重建训练特征表以获取列顺序
        train = load_cohort("IMvigor210", cfg, log)
        table = build_response_table(cfg, train)
        return None, table, {"full_model": None}, model, feat_names
    except Exception:
        log.info("未找到已保存模型，重新训练主模型。")
        main_res, table, results = step2.run_response_modeling(cfg, log)
        return main_res, table, results, main_res.final_model, table.feature_names


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    plots.setup_style(font=cfg.viz.font, style=cfg.viz.style, dpi=cfg.viz.dpi)

    main_res, table, results, model, feat_names = _load_or_train(cfg, log)
    train_X = table.X[feat_names]

    _, externals = load_response_datasets(cfg, log)
    ext_rows = []
    fig, ax = None, None
    import matplotlib.pyplot as plt
    if externals:
        fig, ax = plt.subplots(figsize=(5.5, 5.5))
        ax.plot([0, 1], [0, 1], "k--", alpha=0.4)
    for ext in externals:
        try:
            etab = build_response_table(cfg, ext)
        except Exception as e:
            log.warning("跳过 %s: %s", ext.id, e)
            continue
        X_ext = align_to_reference(train_X, etab.X)
        prob = model.predict_proba(X_ext.values)[:, 1]
        y = etab.y
        met = binary_metrics(y, prob)
        ci = bootstrap_binary_metrics(y, prob, n_resamples=cfg.evaluation.bootstrap.n_resamples,
                                      alpha=cfg.evaluation.bootstrap.ci_alpha)
        # PD-L1 单标志物基线 + NRI/IDI
        row = {"cohort": ext.id, "n": int(len(y)), "n_responders": int(y.sum()), **met,
               "auc_lower": ci["auc"]["lower"], "auc_upper": ci["auc"]["upper"],
               "ap_lower": ci["auprc"]["lower"], "ap_upper": ci["auprc"]["upper"]}
        bio = ext.biomarkers.set_index("patient_id")
        if "pdl1_ic" in bio.columns:
            common = bio.index.intersection(pd.Index(etab.patient_ids))
            yb = pd.Series(y, index=etab.patient_ids).loc[common].astype(int).values
            pb = bio.loc[common, "pdl1_ic"].values
            base_met = binary_metrics(yb, pb)
            row["pdl1_auc"] = base_met["auc"]
            try:
                nri_res = nri(yb, pd.Series(prob, index=etab.patient_ids).loc[common].values, pb)
                idi_res = idi(yb, pd.Series(prob, index=etab.patient_ids).loc[common].values, pb)
                row["NRI"] = nri_res["nri"]; row["IDI"] = idi_res["idi"]
            except Exception:
                pass
        ext_rows.append(row)
        log.info("外部验证 %s: AUC=%.3f (%.3f–%.3f), AP=%.3f",
                 ext.id, met["auc"], ci["auc"]["lower"], ci["auc"]["upper"], met["auprc"])
        if ax is not None:
            from sklearn.metrics import roc_curve
            fpr, tpr, _ = roc_curve(y, prob)
            ax.plot(fpr, tpr, label=f"{ext.id} (AUC={met['auc']:.3f})")
    if ext_rows:
        ext_df = pd.DataFrame(ext_rows)
        io.save_df(ext_df, cfg.path("out_metrics") / "external_validation.csv")
        if ax is not None:
            ax.set_xlabel("1 - Specificity"); ax.set_ylabel("Sensitivity")
            ax.set_title("External validation ROC"); ax.legend()
            out = Path(cfg.path("out_figures")) / "roc_external.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(out); plt.close(fig)
            log.info("外部验证 ROC 图已保存: %s", out)

    # 外部生存终点校验：UC-GENOME（耐药程序分与生存关联）
    try:
        uc = load_cohort("UC_GENOME", cfg, log)
        if uc.labels is not None and cfg.survival.time_col in uc.labels.columns:
            pw = pathway_scores(uc.expr)
            rp = cfg.features.resistance_program
            res_score = resistance_program_score(pw, include=list(rp.include),
                                                 exclude=list(rp.exclude), combine=rp.combine)
            df = uc.labels.merge(res_score.rename("resistance_score").reset_index(),
                                 on="patient_id", how="inner")
            sres = SurvivalExperiment(cfg).univariate_score(
                df, "resistance_score", cfg.survival.time_col, cfg.survival.event_col)
            io.save_json({"cohort": "UC_GENOME", "c_index": sres.c_index,
                          "hr": sres.hr_high_vs_low, "logrank_p": sres.p_value_logrank,
                          "n": sres.summary["n"]},
                         cfg.path("out_metrics") / "external_survival_ucgenome.json")
            log.info("UC-GENOME 生存终点校验：耐药程序分 C-index=%.3f, logrank p=%.3g",
                     sres.c_index, sres.p_value_logrank)
    except Exception as e:
        log.warning("UC-GENOME 生存校验跳过: %s", e)

    # 亚组分析（训练 OOF 上按 PD-L1 高低、既往铂类）
    if main_res is not None:
        oof = main_res.oof.set_index("patient_id")
    else:
        oof_path = cfg.path("out_metrics") / "response_oof.csv"
        oof = pd.read_csv(oof_path).set_index("patient_id") if oof_path.exists() else None
    if oof is not None:
        oof.index = oof.index.astype(str)  # CSV 纯数字 patient_id 会被推断为 int，需与 biomarkers/clinical 的 str 对齐
        bio = table.biomarkers.set_index("patient_id")
        clin = table.clinical.set_index("patient_id")
        subgroup_specs = []
        if "pdl1_ic" in bio.columns and bio["pdl1_ic"].notna().any():
            subgroup_specs.append(("PD-L1_IC_high", (bio["pdl1_ic"] > bio["pdl1_ic"].median()).astype(str)))
        if "prior_platinum" in clin.columns:
            subgroup_specs.append(("prior_platinum", clin["prior_platinum"].astype(str)))
        for name, series in subgroup_specs:
            common = oof.index.intersection(series.index)
            sub = subgroup_performance(oof.loc[common, "y"], oof.loc[common, "prob"],
                                       series.loc[common])
            io.save_df(sub, cfg.path("out_metrics") / f"subgroup_{name}.csv")
            log.info("亚组 %s:\n%s", name, sub.to_string(index=False))

    log.info("步骤 7 完成。")


if __name__ == "__main__":
    main()
