"""数据集注册表：把 config.yaml 的 datasets 条目解析为强类型对象。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from ..config import Config


@dataclass
class Dataset:
    id: str
    role: str
    modality: List[str]
    source: str
    restricted: bool = False
    note: str = ""
    meta: Dict = field(default_factory=dict)


def load_registry(cfg: Config) -> List[Dataset]:
    out: List[Dataset] = []
    for entry in cfg.datasets:
        d = Dataset(
            id=entry.id,
            role=entry.role,
            modality=list(entry.modality),
            source=entry.source,
            restricted=bool(getattr(entry, "restricted", False)),
            note=str(getattr(entry, "note", "")),
        )
        out.append(d)
    return out


def by_role(datasets: List[Dataset], role: str) -> List[Dataset]:
    return [d for d in datasets if d.role == role]
