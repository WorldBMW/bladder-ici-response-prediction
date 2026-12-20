# -*- coding: utf-8 -*-
"""导出当前稿全文为带编号的纯文本，便于通读审查。"""
import sys
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8")
SRC = Path(r"C:\Users\_bmw\AppData\Local\Doubao\User Data\Profile 1\DoubaoStorage\Aida\doubao-office\ai-edit\yTiCOOTIHFCbQ1LWI5j0TA7oXQW-1797688990026-z8degnac0ta.docx")
OUT = Path(r"G:\predict\bladder-ici-response-prediction\scripts\tmp_fulltext.txt")

doc = Document(str(SRC))
lines = []
i = 0
for child in doc.element.body.iterchildren():
    tag = child.tag.split("}")[-1]
    if tag == "p":
        p = Paragraph(child, doc)
        t = p.text.strip()
        style = p.style.name if p.style is not None else ""
        if t:
            lines.append(f"[{i}] ({style}) {t}")
        i += 1
    elif tag == "tbl":
        tb = Table(child, doc)
        lines.append(f"[T] 表格 {len(tb.rows)}x{len(tb.columns)}")
        for r in tb.rows:
            lines.append("    | " + " | ".join(c.text.strip() for c in r.cells))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("写入", OUT, "行数", len(lines), "字符", sum(len(x) for x in lines))
