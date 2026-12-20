# -*- coding: utf-8 -*-
import re
from docx import Document

d = Document(r'G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx')
pat = re.compile(r'[\(（]\d[\d,\s\-–]*[\)）]')
rows = []
for i, p in enumerate(d.paragraphs):
    t = p.text
    for m in pat.finditer(t):
        rows.append((i, m.group(0), t[max(0, m.start()-18):m.end()+8]))
print('total markers', len(rows))
for r in rows:
    print(r[1], '|', r[2])
