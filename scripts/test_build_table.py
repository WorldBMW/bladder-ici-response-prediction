"""快速验证 build_response_table 在真实 IMvigor210 上能否构建成功。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.pipeline import build_response_table

cfg = load_config()
try:
    cfg.demo.enabled = False
except Exception:
    pass
train = load_cohort("IMvigor210", cfg)
print("loaded:", train.id, "expr", train.expr.shape, "labels", train.labels.shape)
table = build_response_table(cfg, train)
print("BUILD OK: X", table.X.shape, "y", table.y.shape, "n_features", len(table.feature_names))
print("y dist:", {int(k): int(v) for k, v in zip(*__import__("numpy").unique(table.y, return_counts=True))})
print("feature_names[:8]:", table.feature_names[:8])
