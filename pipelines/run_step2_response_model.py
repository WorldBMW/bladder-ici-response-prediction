"""步骤 2：多组学应答特征建模（计划书 3.3.3）。

主流程：
  1) 加载 IMvigor210 主队列并构建特征表（临床块 + 标志物块 + 通路/程序分块）；
  2) 主模型（lightgbm/hist_gbm）做嵌套五折患者级交叉验证 + 概率校准；
  3) 基线对照：临床块 / 标志物块 / 通路块 / 单标志物（PD-L1、TMB）；
  4) 输出 OOF 预测、Bootstrap 置信区间、模型对比表与 ROC/PRC/校准/DCA 图。
"""
import _bootstrap  # noqa: F401

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from bladder_ici.config import load_config
from bladder_ici.data import Cohort, load_cohort, preprocess
from bladder_ici.evaluation import (binary_metrics, bootstrap_binary_metrics, compare_models,
                                    metrics as M)
from bladder_ici.features import assemble_feature_blocks
from bladder_ici.models import ResponseExperiment
from bladder_ici.pipeline import BuiltTable, build_response_table
from bladder_ici.utils import io, logging as blog
from bladder_ici.viz import plots

warnings.filterwarnings("ignore", category=FutureWarning)


def _build_X_for_blocks(cfg, table: BuiltTable, blocks):
    clinical_enc = preprocess.drop_garbage_features(preprocess.encode_categorical(table.clinical))
    bio_enc = preprocess.encode_categorical(table.biomarkers)
    feat = assemble_feature_blocks(clinical_enc, bio_enc, table.pathway_df, list(blocks))
    merged = feat.merge(table.labels[["patient_id", "response"]], on="patient_id", how="inner")
    merged = merged.dropna(subset=["response"])  # 排除应答标签缺失（NE）的样本
    y = merged["response"].astype(int).values
    ids = merged["patient_id"].values
    X = preprocess.impute_missing(merged.drop(columns=["patient_id", "response"]))
    return X, y, ids


def _cv_fit(cfg, table, blocks, model_name, log, tag):
    X, y, ids = _build_X_for_blocks(cfg, table, blocks)
    if X.shape[1] == 0:
        log.warning("[%s] 无可用特征，跳过。", tag)
        return None
    exp = ResponseExperiment(cfg, model_name=model_name)
    res = exp.run(X, y, ids)
    met = binary_metrics(res.oof["y"], res.oof["prob"])
    ci = bootstrap_binary_metrics(res.oof["y"], res.oof["prob"],
                                  n_resamples=cfg.evaluation.bootstrap.n_resamples,
                                  alpha=cfg.evaluation.bootstrap.ci_alpha)
    log.info("[%s] OOF AUC=%.3f (%.3f–%.3f)  AP=%.3f (%.3f–%.3f)",
             tag, met["auc"], ci["auc"]["lower"], ci["auc"]["upper"],
             met["auprc"], ci["auprc"]["lower"], ci["auprc"]["upper"])
    return {"tag": tag, "model": model_name, "blocks": "+".join(blocks),
            "n_features": int(X.shape[1]), **met,
            "auc_lower": ci["auc"]["lower"], "auc_upper": ci["auc"]["upper"],
            "ap_lower": ci["auprc"]["lower"], "ap_upper": ci["auprc"]["upper"],
            "cv_auc_mean": res.cv_metrics["cv_auc_mean"],
            "result": res}


def run_response_modeling(cfg, log):
    """主建模：返回主模型结果与特征表，供步骤 7 复用。"""
    plots.setup_style(font=cfg.viz.font, style=cfg.viz.style, dpi=cfg.viz.dpi)
    train = load_cohort("IMvigor210", cfg, log)
    table = build_response_table(cfg, train)
    log.info("主队列 %s: n=%d, 应答率=%.3f, 特征数=%d",
             train.id, len(table.y), float(table.y.mean()), len(table.feature_names))

    rows = []
    results = {}
    # 主模型：全特征块
    full = _cv_fit(cfg, table, cfg.response_model.feature_blocks,
                   cfg.response_model.model_name, log, "full_model")
    if full:
        rows.append({k: v for k, v in full.items() if k != "result"})
        results["full_model"] = full["result"]
    # 基线：临床块
    for tag, blocks, mdl in [
        ("clinical_only", ["clinical"], "logistic"),
        ("biomarkers_only", ["biomarkers"], "logistic"),
        ("pathway_only", ["pathway_scores"], "logistic"),
    ]:
        r = _cv_fit(cfg, table, blocks, mdl, log, tag)
        if r:
            rows.append({k: v for k, v in r.items() if k != "result"})
            results[tag] = r["result"]
    # 单标志物基线（PD-L1 IC、TMB）—— 直接以标志物值作为预测分数
    for col in ["pdl1_ic", "tmb"]:
        if col in table.biomarkers.columns:
            s = table.biomarkers.set_index("patient_id")[col]
            y_df = table.labels.set_index("patient_id")["response"]
            common = s.index.intersection(y_df.index)
            pair = pd.DataFrame({"y": y_df.loc[common], "s": s.loc[common]}).dropna()
            yy = pair["y"].astype(int).values         # 同时排除应答缺失(NE)与标志物缺失样本
            pp = pair["s"].values
            met = binary_metrics(yy, pp)
            rows.append({"tag": f"single_{col}", "model": "marker", "blocks": col,
                         "n_features": 1, **met, "auc_lower": np.nan, "auc_upper": np.nan,
                         "ap_lower": np.nan, "ap_upper": np.nan, "cv_auc_mean": np.nan})
            log.info("[single_%s] AUC=%.3f AP=%.3f", col, met["auc"], met["auprc"])

    comparison = pd.DataFrame(rows).sort_values("auc", ascending=False)
    io.save_df(comparison, cfg.path("out_metrics") / "response_model_comparison.csv")
    log.info("模型对比表:\n%s", comparison.to_string(index=False))

    # 保存主模型 OOF 与最终模型
    main_res = results["full_model"]
    io.save_df(main_res.oof, cfg.path("out_metrics") / "response_oof.csv")
    try:
        import joblib
        joblib.dump(main_res.final_model, cfg.path("out_models") / "response_final.joblib")
        joblib.dump(table.feature_names, cfg.path("out_models") / "response_feature_names.joblib")
    except Exception as e:
        log.warning("模型持久化失败（joblib 缺失？）: %s", e)

    # 图：主模型 OOF
    figs = cfg.path("out_figures")
    plots.plot_roc(main_res.oof["y"], main_res.oof["prob"],
                   label=f"{cfg.response_model.model_name} OOF",
                   path=f"{figs}/roc_oof.png")
    plots.plot_prc(main_res.oof["y"], main_res.oof["prob"],
                   label=f"{cfg.response_model.model_name} OOF",
                   path=f"{figs}/prc_oof.png")
    plots.plot_calibration(main_res.oof["y"], main_res.oof["prob"],
                           path=f"{figs}/calibration_oof.png")
    plots.plot_dca(main_res.oof["y"], main_res.oof["prob"],
                   path=f"{figs}/dca_oof.png")
    log.info("步骤 2 完成：图表输出至 %s", figs)
    return main_res, table, results


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    run_response_modeling(cfg, log)


if __name__ == "__main__":
    main()
