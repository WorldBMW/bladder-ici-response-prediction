"""统一日志：带 [DEMO] / 时间戳，输出到控制台与 outputs/logs。"""
from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional

from ..config import PROJECT_ROOT

_CONFIGURED = False


def get_logger(name: str = "bladder_ici", demo: Optional[bool] = None) -> logging.Logger:
    global _CONFIGURED
    logger = logging.getLogger(name)
    if _CONFIGURED:
        return logger
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(sh)

    log_dir = PROJECT_ROOT / "outputs" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    fh = logging.FileHandler(log_dir / "pipeline.log", encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    logger.propagate = False
    _CONFIGURED = True
    if demo:
        logger.warning("[DEMO] 当前使用合成演示数据，结果仅用于验证管线，不得作为真实结论。")
    return logger
