# -*- coding: utf-8 -*-
"""打印指定正文子节点全文与字体信息。"""
import sys
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

d = sys.argv[1]
idxs = [int(x) for x in sys.argv[2].split(',')]
doc = Document(d)
body = doc.element.body
i = 0
for child in body.iterchildren():
    tag = child.tag.split('}')[-1]
    if tag in ('p', 'tbl'):
        if i in idxs:
            if tag == 'p':
                p = Paragraph(child, doc)
                print(f'===== [{i}] style={p.style.name} =====')
                print(p.text)
                for j, r in enumerate(p.runs[:2]):
                    rpr = r._element.rPr
                    sz = rpr.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sz') if rpr is not None else None
                    print(f'  run{j} size={sz.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val") if sz is not None else None} bold={r.bold} font={r.font.name}')
            else:
                print(f'===== [{i}] TABLE =====')
            print()
        i += 1
