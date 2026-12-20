# -*- coding: utf-8 -*-
"""提取正文 author-year 引用与参考文献条目，做双向匹配。"""
import re
import sys
from docx import Document
from docx.text.paragraph import Paragraph

PATH = sys.argv[1]
doc = Document(PATH)
children = list(doc.element.body)
paras = []
for i, el in enumerate(children):
    if el.tag.endswith('}p'):
        p = Paragraph(el, doc)
        paras.append((i, p.text))

START = 209
body = [(i, t) for i, t in paras if i < START and t.strip()]
reflist = [(i, t) for i, t in paras if 210 <= i <= 244]

print('=== 正文中的引用候选 (含 et al. 或 年份) ===')
pat = re.compile(r'([A-Z][A-Za-zÄÖÜäöüé\-]+(?:\s+(?:and|&)\s+[A-Z][A-Za-zÄÖÜäöüé\-]+)?(?:\s+et\s+al\.?)?)[，,]?\s*[（(]?(\d{4})[）)]?')
hits = []
for i, t in body:
    for m in pat.finditer(t):
        hits.append((i, m.group(1), m.group(2), t[max(0, m.start()-30):m.end()+20]))
print('total hits', len(hits))
for h in hits:
    print(h[0], '|', h[1], h[2], '||', h[3].replace('\n', ' '))

print('\n=== 参考文献条目 key ===')
refkeys = []
for i, t in reflist:
    m = re.match(r'(.+?)\s*\((\d{4})\)', t)
    if m:
        first = m.group(1).split(',')[0].strip()
        refkeys.append((i, first, m.group(2)))
        print(i, '|', first, '|', m.group(2))
    else:
        print(i, '| UNPARSED |', t[:80])

print('\n=== 正文引用年份集合 ===')
print(sorted(set(h[2] for h in hits)))
print('=== 列表年份集合 ===')
print(sorted(set(r[2] for r in refkeys)))
