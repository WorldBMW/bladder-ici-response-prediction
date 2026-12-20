# -*- coding: utf-8 -*-
"""改稿第 1 步：备份原稿并输出结构清单（只读，不修改原文件）。"""
from __future__ import annotations
import shutil, datetime, json
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

SRC = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
BAK = SRC.with_name(f"manuscript_zh.backup_{TS}.docx")
shutil.copy2(SRC, BAK)
print("backup ->", BAK)

doc = Document(str(SRC))
lines = []
pi = 0
for i, child in enumerate(doc.element.body.iterchildren()):
    tag = child.tag.split('}')[-1]
    if tag == "p":
        p = Paragraph(child, doc)
        txt = p.text
        lines.append(f"[P{i:03d}] ({p.style.name}) {len(txt)}字 :: {txt[:100]}")
        pi += 1
    elif tag == "tbl":
        t = Table(child, doc)
        nrow = len(t.rows)
        head = " | ".join(c.text.strip()[:14] for c in t.rows[0].cells)
        lines.append(f"[T{i:03d}] TABLE {nrow}x{len(t.columns)} :: {head}")
    else:
        lines.append(f"[X{i:03d}] <{tag}>")

out = SRC.parent / "_structure_dump.txt"
out.write_text("\n".join(lines), encoding="utf-8")
print("paras", len(doc.paragraphs), "tables", len(doc.tables), "-> ", out)
