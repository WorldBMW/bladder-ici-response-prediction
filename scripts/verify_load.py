"""验证队列能被真实加载（不回退 demo）。用法: python verify_load.py <cohort_id>"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bladder_ici.config import load_config
from bladder_ici.data.datasets import load_cohort

cid = sys.argv[1] if len(sys.argv) > 1 else "IMvigor210"
cfg = load_config()
# 强制非 demo：若真实数据缺失会抛错，避免静默回退合成
try:
    cfg.demo.enabled = False
except Exception:
    pass
print(f"--- loading {cid} ---")
ds = load_cohort(cid, cfg)
print("source:", ds.source)
print("expression shape:", ds.expr.shape, "| index[:3]:", list(ds.expr.index[:3]), "| cols[:3]:", list(ds.expr.columns[:3]))
print("labels shape:", ds.labels.shape, "| cols:", list(ds.labels.columns))
if "response" in ds.labels.columns:
    print("response dist:\n", ds.labels["response"].value_counts(dropna=False))
if "os_months" in ds.labels.columns:
    print("os non-null:", ds.labels["os_months"].notna().sum(), "/", len(ds.labels))
print("clinical:", None if ds.clinical is None else ds.clinical.shape, "biomarkers:", None if ds.biomarkers is None else ds.biomarkers.shape)
