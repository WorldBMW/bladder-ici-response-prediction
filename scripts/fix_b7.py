# -*- coding: utf-8 -*-
import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)

def text(p):
    return ''.join(r.text for r in p.runs)

def replace_in_para(p, old, new):
    runs = p.runs
    full = ''.join(r.text for r in runs)
    idx = full.find(old)
    if idx < 0:
        return 0
    end = idx + len(old)
    pos = 0
    first = True
    for r in runs:
        rs, re_ = pos, pos + len(r.text)
        pos = re_
        if re_ <= idx or rs >= end:
            continue
        ls = max(idx - rs, 0)
        le = min(end - rs, len(r.text))
        if first:
            r.text = r.text[:ls] + new + r.text[le:]
            first = False
        else:
            r.text = r.text[:ls] + r.text[le:]
    return 1

n = 0
for p in doc.paragraphs:
    if '4.34/2.57/9.98' in text(p):
        n += replace_in_para(p, '4.34/2.57/9.98', '4.33/2.57/9.98')
        break
assert n == 1, 'B7 miss'
doc.save(path)
print('B7 ok')
