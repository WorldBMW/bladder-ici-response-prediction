# -*- coding: utf-8 -*-
"""删除文末重复的那句“补充表 S1–S12 的完整表格见随稿补充文件（Supplementary Tables）。”"""
import sys
from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
path = sys.argv[1]
doc = Document(path)

target = "补充表 S1–S12 的完整表格见随稿补充文件（Supplementary Tables）。"
hits = [p._element for p in doc.paragraphs if p.text.strip() == target]
print("命中", len(hits))
# 保留第一处（章首引导句不同，故此处只会命中结尾那句）
for el in hits:
    el.getparent().remove(el)
doc.save(path)
print("done")
