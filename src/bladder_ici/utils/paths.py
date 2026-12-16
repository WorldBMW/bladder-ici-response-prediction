"""路径解析辅助。"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from ..config import PROJECT_ROOT, load_config


def data_dir(subdir: str = "raw", dataset: Optional[str] = None) -> Path:
    cfg = load_config()
    key = {"raw": "data_raw", "interim": "data_interim",
           "processed": "data_processed", "external": "data_external"}.get(subdir, "data_raw")
    base = Path(cfg.path(key))
    return base / dataset if dataset else base


def output_dir(subdir: str = "metrics") -> Path:
    cfg = load_config()
    key = {"metrics": "out_metrics", "models": "out_models", "figures": "out_figures"}.get(subdir, subdir)
    return Path(cfg.path(key))


def project_root() -> Path:
    return PROJECT_ROOT
