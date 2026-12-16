"""步骤 4：跨模态关联与建模边界（计划书 3.3.5）。

在 TCGA-BLCA 影像—转录组配对样本内：
  - 按转录组耐药程序评分中位数划分高/低组；
  - 检验形态学特征在组间的差异（Mann-Whitney U + FDR）；
  - 计算形态学特征与耐药程序分的 Spearman 相关（+FDR）；
  - 明确边界：不做跨队列连续变量直接相关，不构建跨队列影像—应答融合分类器。
"""
import _bootstrap  # noqa: F401

import warnings

import pandas as pd

from bladder_ici.analysis import correlate_with_score, group_difference
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.features import pathway_scores, resistance_program_score, high_low_split
from bladder_ici.utils import io, logging as blog

warnings.filterwarnings("ignore")


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    try:
        tcga = load_cohort("TCGA_BLCA", cfg, log)
    except FileNotFoundError as e:
        log.warning("跳过步骤 4：TCGA_BLCA 数据缺失（%s）。需 TCGA-BLCA 表达+形态学配对数据。", e)
        return
    if tcga.morphology is None:
        log.error("TCGA_BLCA 缺少形态学特征，步骤 4 无法运行。")
        return

    pw = pathway_scores(tcga.expr)
    rp = cfg.features.resistance_program
    resistance = resistance_program_score(pw, include=list(rp.include), exclude=list(rp.exclude),
                                          combine=rp.combine)
    high_low = high_low_split(resistance, method="median")

    morph = tcga.morphology.set_index("patient_id")
    common = morph.index.intersection(resistance.index)
    morph = morph.loc[common]
    resistance = resistance.loc[common]
    high_low = high_low.loc[common]

    diff = group_difference(resistance, high_low, morph)
    corr = correlate_with_score(resistance, morph, method="spearman")

    io.save_df(diff, cfg.path("out_metrics") / "cross_modal_group_diff.csv")
    io.save_df(corr, cfg.path("out_metrics") / "cross_modal_correlation.csv")
    has_diff = (not diff.empty) and ("fdr" in diff.columns)
    has_corr = (not corr.empty) and ("fdr" in corr.columns)
    if not has_diff and not has_corr:
        log.warning("TCGA_BLCA 无可用形态学数值特征（morphology.csv 仅含 patient_id），跨模态关联无可分析项。"
                    "需 WSI 形态学特征后重跑。")
    log.info("形态学—耐药程序分组差异（FDR<0.1）:\n%s",
             diff[diff["fdr"] < 0.1].to_string(index=False) if has_diff and (diff["fdr"] < 0.1).any() else "(无)")
    log.info("形态学—耐药程序相关（FDR<0.1）:\n%s",
             corr[corr["fdr"] < 0.1].to_string(index=False) if has_corr and (corr["fdr"] < 0.1).any() else "(无)")
    log.info("建模边界：仅在 TCGA-BLCA 配对样本内做关联；不构建跨队列影像—应答融合分类器，不声称融合增益。")
    log.info("步骤 4 完成。")


if __name__ == "__main__":
    main()
