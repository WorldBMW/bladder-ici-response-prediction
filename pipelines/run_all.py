"""一键运行全部步骤（0→8）。每步独立捕获异常，失败不中断后续步骤。

用法：在项目根目录执行
    python pipelines/run_all.py
"""
import _bootstrap  # noqa: F401

import sys
import time
import traceback

from bladder_ici.config import load_config
from bladder_ici.utils import logging as blog

STEPS = [
    ("步骤0 数据治理", "run_step0_data_governance"),
    ("步骤1 应答数据准备", "run_step1_response_data_prep"),
    ("步骤2 应答建模", "run_step2_response_model"),
    ("步骤3 病理影像分支", "run_step3_pathology_branch"),
    ("步骤4 跨模态关联", "run_step4_cross_modal_association"),
    ("步骤5 单细胞机制", "run_step5_singlecell"),
    ("步骤6 空间生态位", "run_step6_spatial_niche"),
    ("步骤7 验证评价", "run_step7_validation"),
    ("步骤8 汇总归档", "run_step8_report"),
]


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    log.info("====== 开始运行全流程（demo=%s）======", cfg.is_demo())
    status = {}
    for name, mod in STEPS:
        t0 = time.time()
        try:
            m = __import__(mod)
            m.main()
            status[name] = ("OK", round(time.time() - t0, 1))
            log.info("------ %s 完成 (%.1fs) ------", name, time.time() - t0)
        except Exception as e:
            log.error("%s 失败: %s\n%s", name, e, traceback.format_exc())
            status[name] = ("FAIL", round(time.time() - t0, 1))
    log.info("====== 全流程结束 ======")
    for name, (st, dt) in status.items():
        log.info("  %-24s %s (%.1fs)", name, st, dt)
    failed = [n for n, (st, _) in status.items() if st == "FAIL"]
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
