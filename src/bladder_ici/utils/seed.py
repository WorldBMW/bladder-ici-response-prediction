"""随机种子工具。"""
from __future__ import annotations

import os
import random
from typing import Optional


def set_seed(seed: int) -> None:
    random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    try:
        import numpy as np
        np.random.seed(seed)
    except Exception:
        pass
    try:
        import torch  # noqa: F401
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
    except Exception:
        pass


def seed_from_config(cfg) -> int:
    return int(cfg.project.random_seed)
