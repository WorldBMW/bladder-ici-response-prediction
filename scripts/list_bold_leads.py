# -*- coding: utf-8 -*-
"""列出正文中段首加粗提示词的段落（不含表格内）。"""
import sys
from docx import Document
from docx.oxml.ns import qn

doc = Document(sys.argv[1])
body = doc.element.body
i = 0
for p in doc.paragraphs:
    i += 1
    runs = [r for r in p.runs if r.text.strip()]
    if not runs:
        continue
    r0 = runs[0]
    if not r0.bold:
        continue
    t = p.text.strip()
    print('P%03d | lead=%r | %s' % (i, r0.text, t[:60]))
