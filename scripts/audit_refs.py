# -*- coding: utf-8 -*-
"""审计参考文献：列表条目、编号连续性、正文引用标号与列表的对应关系。"""
import re
import sys
import json
from docx import Document
from docx.text.paragraph import Paragraph

PATH = sys.argv[1]
doc = Document(PATH)
children = list(doc.element.body)
paras = []
for i, el in enumerate(children):
    if el.tag.endswith('}p'):
        p = Paragraph(el, doc)
        paras.append((i, p.style.name, p.text))

# 1. 所有 heading
print('=== HEADINGS ===')
for i, st, tx in paras:
    if st.startswith('Heading'):
        print(i, st, tx[:60])

# 2. 找参考文献起点
start = None
for i, st, tx in paras:
    if tx.strip() in ('参考文献', 'References', '参 考 文 献'):
        start = i
print('\nREF_START', start)
if start is not None:
    print('=== REF LIST ===')
    for i, st, tx in paras:
        if i >= start:
            print(i, st, '|', tx[:120])

# 3. 正文引用标记（参考文献之前）
body_text_before = [tx for i, st, tx in paras if start is None or i < start]
joined = '\n'.join(body_text_before)
sq = re.findall(r'\[[^\]]{1,40}\]', joined)
print('\n=== BRACKET TOKENS (unique, sorted) ===')
from collections import Counter
c = Counter(sq)
for k, v in sorted(c.items()):
    print(v, k)

paren = re.findall(r'[（(]\s*\d{1,3}(?:\s*[-,–]\s*\d{1,3})*\s*[）)]', joined)
print('\n=== PAREN NUMERIC TOKENS ===')
for k, v in Counter(paren).items():
    print(v, k)

# 4. 上标 run
print('\n=== SUPERSCRIPT RUNS ===')
for i, el in enumerate(children):
    if not el.tag.endswith('}p'):
        continue
    if start is not None and i >= start:
        continue
    p = Paragraph(el, doc)
    for r in p.runs:
        if r.font.superscript:
            print(i, repr(r.text), '| ctx:', p.text[:40])
