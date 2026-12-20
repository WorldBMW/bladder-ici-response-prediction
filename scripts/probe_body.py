# -*- coding: utf-8 -*-
"""dump body 直接子节点：索引/类型/样式/前 40 字。"""
import sys
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

d = sys.argv[1] if len(sys.argv) > 1 else r'G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx'
a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 9999)
doc = Document(d)
body = doc.element.body
i = 0
for child in body.iterchildren():
    tag = child.tag.split('}')[-1]
    if tag == 'p':
        p = Paragraph(child, doc)
        t = p.text.strip().replace('\n', ' ')
        s = p.style.name if p.style is not None else '?'
        if a <= i <= b:
            print(f'{i:3d} P [{s}] {len(t):4d} {t[:44]}')
    elif tag == 'tbl':
        tb = Table(child, doc)
        first = ' | '.join(c.text.strip()[:12] for c in tb.rows[0].cells[:4])
        if a <= i <= b:
            print(f'{i:3d} TBL rows={len(tb.rows)} cols={len(tb.columns)} :: {first}')
    else:
        if a <= i <= b:
            print(f'{i:3d} <{tag}>')
    i += 1
print('total children', i)
