# -*- coding: utf-8 -*-
"""表 5 只留有用信息：删“队列”列（表题已声明 GSE176307）与“AUPRC”列（3.4 不再据此立论）。"""
import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
F = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
doc = Document(str(F))

target = None
for t in doc.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if hdr[:2] == ["队列", "策略"] and "AUPRC" in hdr:
        target = t
        hdr_now = hdr
        break
assert target is not None, "未找到表 5"

print("原表头:", hdr_now, "行数", len(target.rows))


def drop_col(table, idx):
    tbl = table._tbl
    grid = tbl.find(qn("w:tblGrid"))
    cols = grid.findall(qn("w:gridCol"))
    grid.remove(cols[idx])
    for tr in tbl.findall(qn("w:tr")):
        tcs = tr.findall(qn("w:tc"))
        if idx < len(tcs):
            tr.remove(tcs[idx])


# 从右往左删，避免索引漂移
drop_col(target, len(hdr_now) - 1)   # AUPRC
drop_col(target, 0)                  # 队列

print("新表头:", [c.text.strip() for c in target.rows[0].cells])
for r in target.rows:
    print("  ", [c.text.strip() for c in r.cells])

doc.save(str(F))
print("saved")
