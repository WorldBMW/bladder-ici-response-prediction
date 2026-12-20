# -*- coding: utf-8 -*-
"""把 r3_* 关键指标打成短表，供改稿引用（只读）。"""
from pathlib import Path
import pandas as pd

M = Path(r"G:\predict\bladder-ici-response-prediction\outputs\metrics")
def show(name, cols=None, n=40):
    p = M / name
    if not p.exists():
        print(f"-- {name} MISSING"); return
    df = pd.read_csv(p)
    if cols:
        df = df[[c for c in cols if c in df.columns]]
    print(f"\n== {name} shape={df.shape}")
    print(df.head(n).to_string(index=False, float_format=lambda v: f"{v:.4f}"))

show("r3_variance_decomposition.csv")
show("r3_combat_attribution.csv")
show("r3_missingness_sim.csv")
show("r3_block_paired_bh.csv")
show("r3_block_auc.json" if False else "r3_block_ablation.csv")
show("r3_residual_external.csv")
print("\n== r3_residual_summary.json")
print((M / "r3_residual_summary.json").read_text(encoding="utf-8"))
