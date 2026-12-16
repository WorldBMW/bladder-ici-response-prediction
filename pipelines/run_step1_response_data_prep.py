"""步骤 1：应答队列数据准备（计划书 3.3.2）。

加载主建模队列与外部验证队列，复核应答标签、样本量与缺失情况，
保存患者级主表到 data/processed，并输出队列统计摘要。
"""
import _bootstrap  # noqa: F401

import pandas as pd

from bladder_ici.config import load_config
from bladder_ici.data import load_response_datasets
from bladder_ici.utils import io, logging as blog


def _summarize(name, cohort):
    y = cohort.labels["response"] if "response" in cohort.labels.columns else None
    row = {"cohort": name, "n_patients": int(len(cohort.labels)),
           "n_genes": int(cohort.expr.shape[0]),
           "demo": cohort.is_demo, "source": cohort.source}
    if y is not None:
        row["n_responders"] = int(y.sum())
        row["response_rate"] = round(float(y.mean()), 4)
        row["n_missing_response"] = int(y.isna().sum())
    # 缺失概览
    row["clinical_na"] = int(cohort.clinical.isna().sum().sum())
    row["biomarkers_na"] = int(cohort.biomarkers.isna().sum().sum())
    return row


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    train, external = load_response_datasets(cfg, log)

    rows = [_summarize(train.id, train)]
    for c in external:
        rows.append(_summarize(c.id, c))
    summary = pd.DataFrame(rows)
    out = io.save_df(summary, cfg.path("out_metrics") / "cohort_summary.csv")
    log.info("队列统计摘要:\n%s", summary.to_string(index=False))
    log.info("摘要已写入: %s", out)

    # 保存患者级主表（标签 + 临床）到 processed
    for c in [train] + external:
        master = c.labels.merge(c.clinical, on="patient_id", how="left")
        if c.biomarkers is not None:
            master = master.merge(c.biomarkers, on="patient_id", how="left")
        io.save_df(master, cfg.path("data_processed") / f"{c.id}_master.csv")
    log.info("患者级主表已保存到 data/processed/")
    log.info("步骤 1 完成：表达标准化/缺失值处理已内联至建模前预处理。")


if __name__ == "__main__":
    main()
