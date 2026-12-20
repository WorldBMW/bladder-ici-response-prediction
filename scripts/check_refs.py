# -*- coding: utf-8 -*-
"""全文交叉引用一致性扫描。"""
import re
import sys
from pathlib import Path

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
F = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
d = Document(str(F))

figs, tabs, secs, supps = set(), set(), set(), set()
bad = []
for p in d.paragraphs:
    t = p.text
    for m in re.finditer(r"图\s?(\d+)", t):
        figs.add(int(m.group(1)))
    for m in re.finditer(r"(?<!补充)(?<!表 )表\s?(\d+)", t):
        tabs.add(int(m.group(1)))
    for m in re.finditer(r"补充表\s?S(\d+)", t):
        supps.add(int(m.group(1)))
    for m in re.finditer(r"(?:见|详见|参见)\s?3\.(\d+)", t):
        secs.add(int(m.group(1)))
    for m in re.finditer(r"3\.(\d+)", t):
        pass

print("正文图号出现:", sorted(figs))
print("正文表号出现:", sorted(tabs))
print("补充表号出现:", sorted(supps))
print("章节交叉引用:", sorted(secs))

for i, p in enumerate(d.paragraphs):
    t = p.text
    bad2 = []
    for m in re.finditer(r"图\s?(\d+)", t):
        if int(m.group(1)) > 8:
            bad2.append(m.group(0))
    for m in re.finditer(r"(?<!补充)(?<!表 )表\s?(\d+)", t):
        if int(m.group(1)) > 6:
            bad2.append(m.group(0))
    for m in re.finditer(r"补充表\s?S(\d+)", t):
        if int(m.group(1)) > 14:
            bad2.append(m.group(0))
    for m in re.finditer(r"(?:见|详见|参见)\s?3\.(\d+)", t):
        if int(m.group(1)) > 10:
            bad2.append(m.group(0))
    if bad2:
        print("  BAD", i, bad2, "|", t[:60])

print("\n段落数:", len(d.paragraphs), "表格数:", len(d.tables))
for p in d.paragraphs:
    t = p.text.strip()
    if t.startswith("图 ") or t.startswith("表 ") or t.startswith("3.") or t.startswith("4."):
        if len(t) < 70:
            print("  ", t)
