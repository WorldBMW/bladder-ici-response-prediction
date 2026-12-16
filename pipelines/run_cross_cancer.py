"""跨癌种外部验证（补充管线缺口）：在 cross_cancer 角色队列上用主模型预测。

当前可用：GSE78220（黑色素瘤 anti-PD-1，27 例）。IMmotion150（肾癌）为 EGA 受限未下载，自动跳过。
输出 outputs/metrics/cross_cancer_validation.csv。
"""
import _bootstrap  # noqa: F401

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.evaluation import binary_metrics, bootstrap_binary_metrics
from bladder_ici.pipeline import align_to_reference, build_response_table
from bladder_ici.utils import io, logging as blog

warnings.filterwarnings("ignore")


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    import joblib
    model = joblib.load(cfg.path("out_models") / "response_final.joblib")
    feat_names = joblib.load(cfg.path("out_models") / "response_feature_names.joblib")

    train = load_cohort("IMvigor210", cfg, log)
    train_table = build_response_table(cfg, train)
    train_X = train_table.X[feat_names]

    cross_ids = [d.id for d in cfg.datasets if d.role == "cross_cancer"]
    rows = []
    for cid in cross_ids:
        try:
            c = load_cohort(cid, cfg, log)
        except FileNotFoundError as e:
            log.warning("跳过跨癌种队列 %s：%s", cid, e)
            continue
        try:
            tab = build_response_table(cfg, c)
        except Exception as e:
            log.warning("跳过 %s（建表失败）: %s", cid, e)
            continue
        X_ext = align_to_reference(train_X, tab.X)
        prob = model.predict_proba(X_ext.values)[:, 1]
        y = tab.y
        met = binary_metrics(y, prob)
        ci = bootstrap_binary_metrics(y, prob, n_resamples=cfg.evaluation.bootstrap.n_resamples,
                                      alpha=cfg.evaluation.bootstrap.ci_alpha)
        row = {"cohort": cid, "n": int(len(y)), "n_responders": int(y.sum()),
               "cancer_type": "melanoma" if cid == "GSE78220" else "unknown",
               **met,
               "auc_lower": ci["auc"]["lower"], "auc_upper": ci["auc"]["upper"],
               "ap_lower": ci["auprc"]["lower"], "ap_upper": ci["auprc"]["upper"]}
        rows.append(row)
        log.info("跨癌种验证 %s: AUC=%.3f (%.3f–%.3f), AP=%.3f (n=%d)",
                 cid, met["auc"], ci["auc"]["lower"], ci["auc"]["upper"], met["auprc"], len(y))
    if rows:
        io.save_df(pd.DataFrame(rows), cfg.path("out_metrics") / "cross_cancer_validation.csv")
        log.info("跨癌种验证结果已保存。")
    else:
        log.warning("无可用跨癌种队列（IMmotion150 需 EGA 申请）。")
    log.info("跨癌种验证完成。")


if __name__ == "__main__":
    main()
