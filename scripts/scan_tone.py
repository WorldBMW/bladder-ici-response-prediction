# -*- coding: utf-8 -*-
"""扫描仍可能与证据强度不符的表述。"""
import re
import sys

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
F = r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx"
doc = Document(F)
risk = ["发挥重要作用", "3/3", "5 条可检验判据", "跨越种", "跨癌种泛化能力较弱",
        "证实", "证明了", "确立了", "显著优于", "稳健泛化", "可稳健", "承载者",
        "主要结论", "首次", "填补空白"]
hit = 0
for i, p in enumerate(doc.paragraphs):
    for k in risk:
        if k in p.text:
            j = p.text.find(k)
            print(f"[{i}] «{k}» …{p.text[max(0,j-60):j+80]}…")
            hit += 1
print("命中", hit)
