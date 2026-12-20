# -*- coding: utf-8 -*-
"""把文末「补充图」清单按 S1→S7 重排段落顺序。"""
import re, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
from docx.text.paragraph import Paragraph

MAIN = r'G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2_final.docx'
doc = Document(MAIN)
body = doc.element.body
els = list(body)
start = end = None
for idx, el in enumerate(els):
    if el.tag.endswith('}p'):
        t = (Paragraph(el, doc).text or '').strip()
        if t == '补充图' and start is None:
            start = idx
        elif t == '补充表' and start is not None and end is None:
            end = idx
items = []
for e in els[start + 1:end]:
    if not e.tag.endswith('}p'):
        continue
    t = (Paragraph(e, doc).text or '').strip()
    m = re.match(r'^S(\d+)\s', t)
    if m:
        items.append((int(m.group(1)), e))
items.sort(key=lambda x: x[0])
print('排序前:', [int(re.match(r'^S(\d+)', (Paragraph(e, doc).text or '').strip()).group(1)) for _, e in items])
anchor = els[start]
for _, e in items:
    anchor.addnext(e)
    anchor = e
doc.save(MAIN)
doc2 = Document(MAIN)
k2 = list(doc2.element.body)
flag = False
order = []
for e in k2:
    if not e.tag.endswith('}p'):
        continue
    t = (Paragraph(e, doc2).text or '').strip()
    if t == '补充图':
        flag = True
        continue
    if t == '补充表':
        break
    if flag:
        m = re.match(r'^S(\d+)\s(.*)$', t)
        if m:
            order.append((m.group(1), m.group(2)[:34]))
print('排序后:')
for o in order:
    print('  S%s %s' % o)
