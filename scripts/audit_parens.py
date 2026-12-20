# -*- coding: utf-8 -*-
"""全文括号体检：相邻括号、嵌套括号、超长括号。"""
import re
import sys
from docx import Document
from docx.text.paragraph import Paragraph

PATH = sys.argv[1]
doc = Document(PATH)
ps = [Paragraph(c, doc) for c in doc.element.body.iterchildren() if c.tag.endswith('}p')]

REF_START = None
for i, p in enumerate(ps):
    if p.text.strip().startswith('参考文献') or p.text.strip().startswith('References'):
        REF_START = i
        break

def spans(t):
    """返回最外层中文括号内容区间（含括号）。"""
    res, depth, start = [], 0, None
    for i, ch in enumerate(t):
        if ch in '（(':
            if depth == 0:
                start = i
            depth += 1
        elif ch in '）)':
            if depth > 0:
                depth -= 1
                if depth == 0 and start is not None:
                    res.append((start, i + 1))
    return res

adj, nest, longp, total = [], [], [], 0
for i, p in enumerate(ps):
    if REF_START is not None and i >= REF_START:
        break
    t = p.text
    if not t.strip():
        continue
    sp = spans(t)
    total += len(sp)
    # 相邻括号
    for a, b in zip(sp, sp[1:]):
        gap = t[a[1]:b[0]]
        if gap.strip() in ('', '；', ';', '，'):
            adj.append((i, t[max(0, a[0] - 20):b[1] + 10]))
    # 嵌套
    for s, e in sp:
        inner = t[s:e]
        if re.search(r'[（(]', inner[1:]):
            nest.append((i, inner[:110]))
    # 超长
    for s, e in sp:
        if e - s > 55:
            longp.append((i, e - s, t[s:s + 90]))

print(f'正文外层括号总数 = {total}')
print(f'相邻括号 {len(adj)} 处 / 嵌套括号 {len(nest)} 处 / 超长(>55字) {len(longp)} 处')
print('\n=== 相邻括号 ===')
for i, s in adj:
    print(f'[{i}] ...{s}')
print('\n=== 嵌套括号 ===')
for i, s in nest:
    print(f'[{i}] {s}')
print('\n=== 超长括号 ===')
for i, n, s in longp:
    print(f'[{i}] {n}字 {s}')
