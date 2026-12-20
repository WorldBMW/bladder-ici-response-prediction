# -*- coding: utf-8 -*-
"""导出正文全部 author-year 引用点，按首现顺序建立 Vancouver 编号映射。"""
import re
import sys
import json
from docx import Document
from docx.text.paragraph import Paragraph

PATH = sys.argv[1]
doc = Document(PATH)
children = list(doc.element.body)
paras = [(i, Paragraph(el, doc).text) for i, el in enumerate(children) if el.tag.endswith('}p')]

START = 209
body = [(i, t) for i, t in paras if i < START and t.strip()]

# 参考文献条目（用于建立 姓+年 → 全条 的映射）
refs = [(i, t) for i, t in paras if 210 <= i <= 244]
ref_map = {}
for i, t in refs:
    m = re.match(r'(.+?)\s*\((\d{4})\)', t)
    head, year = m.group(1), m.group(2)
    surname = head.split(',')[0].strip()
    surname = re.sub(r'\s+(?:and\s+.*|et\s+al\.?)$', '', surname)
    key = surname.split()[0] if surname != 'Cancer Genome Atlas Research Network' else 'Network'
    ref_map[(key, year)] = (i, t)

CITE = re.compile(
    r'(?<![A-Za-z0-9])'
    r'([A-Z][A-Za-zÀ-ÿ\-]{1,})'
    r'(?:\s+(?:and|&)\s+([A-Z][A-Za-zÀ-ÿ\-]{2,}))?'
    r'(?:\s+et\s+al\.?)?'
    r'\s*[，,]\s*'
    r'((?:19|20)\d{2})(?!\d)'
)

order = []      # 首现顺序 (key, year)
occur = []      # 明细
for pi, t in body:
    for m in CITE.finditer(t):
        key = m.group(1)
        year = m.group(3)
        k = (key, year)
        hit = None
        for rk in ref_map:
            if rk[0] == key and rk[1] == year:
                hit = rk
                break
        if hit is None and key == 'Network':
            hit = ('Network', year)
        if hit is None:
            print('!! 未匹配', pi, key, year, '|', t[max(0, m.start() - 40):m.end() + 20])
            continue
        if hit not in order:
            order.append(hit)
        occur.append({'para': pi, 'key': hit[0], 'year': hit[1],
                      'span': [m.start(), m.end()],
                      'text': m.group(0),
                      'ctx': t[max(0, m.start() - 25):m.end() + 25]})

print('引用点 %d 个，唯一文献 %d 条' % (len(occur), len(order)))
print('\n=== 编号映射（按首现顺序）===')
num = {}
for n, k in enumerate(order, 1):
    num[k] = n
    print('%2d  %-20s %s' % (n, k[0], k[1]))

print('\n=== 未被正文引用的列表条目 ===')
for (k, y), (i, t) in ref_map.items():
    if (k, y) not in num:
        print(i, t[:110])

print('\n=== 引用点明细 ===')
for o in occur:
    print(o['para'], num[(o['key'], o['year'])], '|', o['text'], '||', o['ctx'])

json.dump({'order': [list(k) for k in order], 'num': {f'{k[0]}|{k[1]}': v for k, v in num.items()},
           'occur': occur}, open(r'G:\predict\bladder-ici-response-prediction\scripts\_cite_map.json', 'w',
                                 encoding='utf-8'), ensure_ascii=False, indent=1)
