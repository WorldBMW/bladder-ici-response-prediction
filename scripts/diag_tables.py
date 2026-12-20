# -*- coding: utf-8 -*-
"""诊断：表格单元格格式 + 指定段落 run 明细。"""
import sys
from docx import Document

PATH = sys.argv[1]
doc = Document(PATH)

# 段 67 run 明细
p = doc.paragraphs[67]
print('--- para 67 runs ---')
acc = 0
for r in p.runs:
    t = r.text
    print(f'[{acc}:{acc+len(t)}] bold={r.bold} size={r.font.size} :: {t[:60]!r}')
    acc += len(t)

for ti in (1, 2):
    t = doc.tables[ti]
    print(f'--- table {ti} bold map ---')
    for ri, row in enumerate(t.rows):
        cells = []
        for c in row.cells:
            bolds = {r.bold for para in c.paragraphs for r in para.runs if r.text.strip()}
            sizes = {r.font.size.pt if r.font.size else None for para in c.paragraphs for r in para.runs if r.text.strip()}
            fonts = {r.font.name for para in c.paragraphs for r in para.runs if r.text.strip()}
            cells.append(f'{c.text.strip()[:14]}(b={bolds},s={sizes},f={fonts})')
        print(ri, ' || '.join(cells))
