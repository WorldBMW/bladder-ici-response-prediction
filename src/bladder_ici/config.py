"""全局配置加载器。

将 configs/config.yaml 解析为支持属性访问的配置对象，并把所有相对路径
解析为以项目根目录为基准的绝对路径，保证在任意工作目录下运行都一致。
"""
from __future__ import annotations

import os
import random
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, Optional

import yaml


def _project_root() -> Path:
    """推断项目根目录：包含 configs/ 与 src/ 的目录。"""
    here = Path(__file__).resolve()  # .../src/bladder_ici/config.py
    for parent in here.parents:
        if (parent / "configs").is_dir() and (parent / "src").is_dir():
            return parent
    # 回退：环境变量
    env = os.environ.get("BLADDER_ICI_ROOT")
    if env:
        return Path(env).resolve()
    raise RuntimeError("无法定位项目根目录（需包含 configs/ 与 src/）")


PROJECT_ROOT: Path = _project_root()


def _to_namespace(obj: Any) -> Any:
    if isinstance(obj, dict):
        return SimpleNamespace(**{k: _to_namespace(v) for k, v in obj.items()})
    if isinstance(obj, list):
        return [_to_namespace(v) for v in obj]
    return obj


def _resolve_paths(ns: SimpleNamespace, base: Path) -> SimpleNamespace:
    """把 paths.* 下的相对路径解析为绝对路径。"""
    if not hasattr(ns, "paths"):
        return ns
    resolved = {}
    for key, val in vars(ns.paths).items():
        p = Path(val)
        resolved[key] = str((base / p).resolve()) if not p.is_absolute() else str(p)
    ns.paths = SimpleNamespace(**resolved)
    return ns


class Config:
    """配置容器：同时支持属性访问 (cfg.response.model_name) 与字典访问 (cfg['response'])。"""

    def __init__(self, raw: Dict[str, Any], path: Path):
        self._raw = raw
        self._path = path
        self._ns = _to_namespace(raw)
        self._ns = _resolve_paths(self._ns, PROJECT_ROOT)

    # 属性访问
    def __getattr__(self, item: str) -> Any:
        if item.startswith("_"):
            raise AttributeError(item)
        ns = self.__dict__.get("_ns")
        if ns is not None and hasattr(ns, item):
            return getattr(ns, item)
        raise AttributeError(f"Config 无字段: {item}")

    # 字典式访问
    def __getitem__(self, key: str) -> Any:
        return self._raw[key]

    def get(self, key: str, default: Any = None) -> Any:
        return self._raw.get(key, default)

    @property
    def root(self) -> Path:
        return PROJECT_ROOT

    @property
    def raw(self) -> Dict[str, Any]:
        return self._raw

    def path(self, key: str) -> Path:
        return Path(getattr(self.paths, key))

    def ensure_dirs(self) -> None:
        for key in vars(self.paths):
            Path(self.path(key)).mkdir(parents=True, exist_ok=True)

    def is_demo(self) -> bool:
        return bool(getattr(self.demo, "enabled", True))


_CONFIG: Optional[Config] = None


def load_config(config_path: Optional[str] = None, reload: bool = False) -> Config:
    """加载配置（单例）。"""
    global _CONFIG
    if _CONFIG is not None and not reload:
        return _CONFIG
    if config_path is None:
        config_path = str(PROJECT_ROOT / "configs" / "config.yaml")
    path = Path(config_path).resolve()
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    cfg = Config(raw, path)
    cfg.ensure_dirs()
    _set_seed(int(cfg.project.random_seed))
    _CONFIG = cfg
    return cfg


def _set_seed(seed: int) -> None:
    """设置全局随机种子（计划书要求：不同划分随机种子下报告性能波动）。"""
    random.seed(seed)
    try:
        import numpy as np
        np.random.seed(seed)
    except Exception:
        pass
