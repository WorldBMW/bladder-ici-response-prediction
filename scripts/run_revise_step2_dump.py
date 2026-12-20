# -*- coding: utf-8 -*-
"""导出待改段落的完整正文与表 1/3/4 全部单元格（只读）。"""
from docx import Document
from pathlib import Path

SRC = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
doc = Document(str(SRC))
ps = doc.paragraphs
want = [0,1,2,10,11,12,13,14,33,38,42,62,68,72,75,86,91,92,93,95,
        101,105,106,107,112,115,121,140,141,142,143,147,152,155,164,165,166,176]
out = []
for i in want:
    out.append(f"===== P{i:03d} ({ps[i].style.name}) runs={len(ps[i].runs)}")
    out.append(ps[i].text)
    out.append("  -- run fonts: " + " | ".join(
        f"{r.text[:12]!r}:{r.font.name}/{r.font.size.pt if r.font.size else '-'}/{r.bold}" for r in ps[i].runs[:4]))

for ti in (0, 2, 3):
    t = doc.tables[ti]
    out.append(f"\n===== TABLE {ti} ({len(t.rows)}x{len(t.columns)}) style={t.style.name}")
    for ri, row in enumerate(t.rows):
        out.append(f"  r{ri}: " + " || ".join(c.text.strip() for c in row.cells))

Path(r"G:\predict\bladder-ici-response-prediction\papers\_targets_dump.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
