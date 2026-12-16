"""步骤 5：单细胞机制层（计划书 3.3.6）。

真实单细胞注释/通讯（scanpy + CellChat）需下载 GEO 数据，见 data/DATA_MANIFEST.md。
本脚本默认在 bulk 表达矩阵上运行「随机基因集阴性对照」以验证分析流程的正确性：
将免疫效应 signature 映射到应答者/非应答者分组，比较观测富集与按表达十分位
匹配的随机基因集零分布，输出经验 p 值，证明富集特异性判定逻辑可运行。
"""
import _bootstrap  # noqa: F401

import warnings
from pathlib import Path
import importlib.util

import numpy as np

from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.features.gene_sets import GENE_SETS
from bladder_ici.singlecell import random_gene_set_enrichment
from bladder_ici.utils import io, logging as blog

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]


def _run_real_scrna(log):
    """若已下载 GSE135337 真实 scRNA，则运行真实单细胞机制分析（替代纯骨架）。"""
    tar = ROOT / "data" / "raw" / "scRNA" / "GSE135337_RAW.tar"
    script = ROOT / "scripts" / "run_scrna_gse135337.py"
    if not (tar.exists() and script.exists()):
        log.info("未检测到 GSE135337 真实 scRNA 数据，保留 bulk 阴性对照结果。")
        return
    try:
        log.info("检测到 GSE135337 真实 scRNA，运行真实单细胞机制分析……")
        spec = importlib.util.spec_from_file_location("run_scrna_real", str(script))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.main()
        log.info("真实单细胞机制分析完成（见 scrna_* 结果文件）。")
    except Exception as e:  # noqa: BLE001
        log.warning("真实单细胞分析失败（不影响主流程）：%s: %s", type(e).__name__, e)


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    train = load_cohort("IMvigor210", cfg, log)
    expr = train.expr  # genes x samples
    y = train.labels.set_index("patient_id")["response"]
    common = y.index.intersection(expr.columns)
    y = y.loc[common].dropna()              # 排除应答缺失（NE）样本
    common = y.index
    expr = expr[common]
    y = y.astype(int).values
    group_masks = {"responder": y == 1, "non_responder": y == 0}

    n_perm = cfg.negative_controls.random_gene_set.n_permutations
    res = random_gene_set_enrichment(
        expr, signature=GENE_SETS["immune_effector"],
        group_masks=group_masks, n_permutations=n_perm,
        random_state=cfg.project.random_seed)
    io.save_df(res, cfg.path("out_metrics") / "sc_signature_enrichment_nulltest.csv")
    log.info("免疫效应 signature 富集（随机基因集阴性对照，n_perm=%d）:\n%s",
             n_perm, res.to_string(index=False))
    log.info("流程验证完成（bulk 阴性对照）。尝试接入真实单细胞数据……")
    _run_real_scrna(log)
    log.info("步骤 5 完成。")


if __name__ == "__main__":
    main()
