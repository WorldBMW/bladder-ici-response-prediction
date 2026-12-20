# -*- coding: utf-8 -*-
"""按 body 子节点索引诊断段落 run 明细（避开表格造成的索引错位）。"""
import sys
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table

PATH = sys.argv[1]
idxs = [int(x) for x in sys.argv[2].split(',')]

doc = Document(PATH)
body = doc.element.body
children = list(body)
print('body children', len(children))

for i in idxs:
    el = children[i]
    tag = el.tag.split('}')[-1]
    if tag == 'p':
        p = Paragraph(el, doc)
        print(f'=== body[{i}] P style={p.style.name} len={len(p.text)}')
        acc = 0
        for r in p.runs:
            print(f'   [{acc}:{acc+len(r.text)}] bold={r.bold} :: {r.text[:70]!r}')
            acc += len(r.text)
    elif tag == 'tbl':
        print(f'=== body[{i}] TBL (use doc.tables)')
    else:
        print(f'=== body[{i}] {tag}')
