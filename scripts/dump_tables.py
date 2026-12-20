# -*- coding: utf-8 -*-
"""dump 指定表格（按 body 中出现顺序）为 TSV。"""
import sys
from docx import Document
from docx.table import Table

PATH = sys.argv[1]
idxs = [int(x) for x in sys.argv[2].split(',')]

doc = Document(PATH)
tables = doc.tables
print('total tables', len(tables))
for i in idxs:
    t = tables[i]
    print(f'===== TABLE {i}  rows={len(t.rows)} cols={len(t.columns)} =====')
    for r in t.rows:
        cells = []
        for c in r.cells:
            cells.append(c.text.replace('\n', ' ').strip())
        print(' | '.join(cells))
