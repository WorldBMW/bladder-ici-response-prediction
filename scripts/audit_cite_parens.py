# -*- coding: utf-8 -*-
"""括号内引用堆叠审计：列出含 >=2 个 et al. 的括号。"""
import re
import sys
from collections import Counter
from docx import Document
from docx.text.paragraph import Paragraph

doc = Document(sys.argv[1])
ps = [Paragraph(c, doc) for c in doc.element.body.iterchildren() if c.tag.endswith('}p')]

REF_START = None
for i, p in enumerate(ps):
    if p.text.strip().startswith('参考文献'):
        REF_START = i
        break


def outer(t):
    res, depth, start = [], 0, None
    for i, ch in enumerate(t):
        if ch in '（(':
            if depth == 0:
                start = i
            depth += 1
        elif ch in '）)':
            if depth:
                depth -= 1
                if depth == 0 and start is not None:
                    res.append(t[start:i + 1])
    return res


rows = []
for i, p in enumerate(ps):
    if REF_START is not None and i >= REF_START:
        break
    for s in outer(p.text):
        n = s.count('et al.') + len(re.findall(r'[A-Z][a-z]+ (?:and|&) [A-Z][a-z]+, \d{4}', s))
        if n >= 2:
            rows.append((i, n, s))

rows.sort(key=lambda x: -x[1])
print(f'含 2 篇以上引用的括号 {len(rows)} 处')
for i, n, s in rows:
    print(f'[{i}] ({n} 引) {s[:150]}')
