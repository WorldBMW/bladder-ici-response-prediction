# -*- coding: utf-8 -*-
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
PKG = Path(r"G:\predict\bladder-ici-response-prediction\papers\Frontiers_in_Oncology")
pats = ["表 7", "S1–S12", "S1-S12", "7 张表", "图 9", "38 个入模", "补充图 S"]
for f in ["README.md", "Figure_Legends.md", "Peer_Review_Self_Audit_Report.md"]:
    p = PKG / f
    if not p.exists():
        continue
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        for pat in pats:
            if pat in line:
                print(f"{f}:{i}: {line.strip()[:130]}")
