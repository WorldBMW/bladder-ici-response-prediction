# -*- coding: utf-8 -*-
"""参考文献双向核对：正文 author-year 引用 vs 列表条目；列表格式与字母序。"""
import re
import sys
import unicodedata
from collections import OrderedDict, defaultdict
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

CITE_RE = re.compile(r'[（(]([^（）()]{2,240}?)[）)]')
UNIT_RE = re.compile(r'^\s*([A-Z][A-Za-zÄÖÜäöüéèêçñ\'\-]*(?:\s+(?:and|&)\s+[A-Z][A-Za-zÄÖÜäöüéèêçñ\'\-]*)?(?:\s+et\s+al\.?)?)\s*,?\s*((?:19|20)\d{2})\s*$')

def norm_author(a):
    a = a.replace('&', 'and')
    a = re.sub(r'\s+', ' ', a).strip().rstrip(',')
    a = re.sub(r'\s+et\s+al\.?$', '', a)
    return a

cites = []   # (para_idx, author_norm, year, raw)
for i, t in body:
    for m in CITE_RE.finditer(t):
        inner = m.group(1)
        if not re.search(r'(?:19|20)\d{2}', inner):
            continue
        for part in inner.split(';'):
            part = part.strip()
            mm = UNIT_RE.match(part)
            if mm:
                cites.append((i, norm_author(mm.group(1)), mm.group(2), part))

print('=== 正文引用共 %d 处（去重前）===' % len(cites))
uniq = OrderedDict()
for i, a, y, raw in cites:
    uniq.setdefault((a, y), []).append(i)
print('唯一引用 key %d 个，按首次出现顺序：' % len(uniq))
for n, ((a, y), idxs) in enumerate(uniq.items(), 1):
    print('%2d. %s (%s)  出现 %d 段: %s' % (n, a, y, len(idxs), idxs))

print('\n=== 列表条目解析 ===')
refs = []
for i, t in reflist:
    m = re.match(r'(.+?)\s*\((\d{4})\)\s*(.*)$', t)
    first = m.group(1).split(',')[0].strip()
    first = re.sub(r'\s+(?:and\s+.*|et al\.?)$', '', first)
    refs.append({'idx': i, 'first': first, 'year': m.group(2), 'rest': m.group(3), 'full': t})

refkeys = {(r['first'], r['year']) for r in refs}
citekeys = set(uniq.keys())

print('\n--- 列表有、正文未引用（孤儿）---')
for r in refs:
    if (r['first'], r['year']) not in citekeys:
        print(r['idx'], r['first'], r['year'], '|', r['full'][:100])

print('\n--- 正文引用了、列表没有（缺失）---')
for (a, y), idxs in uniq.items():
    if (a, y) not in refkeys:
        print(a, y, '段', idxs)

print('\n--- 同姓同年匹配但作者串差异（疑似同一条）---')
for (a, y), idxs in uniq.items():
    if (a, y) not in refkeys:
        for r in refs:
            if r['year'] == y and (a.split()[0] == r['first'].split()[0]):
                print('正文:', a, y, '| 列表:', r['first'], y, '| 段', idxs)

print('\n=== 列表格式完整性 ===')
for r in refs:
    rest = r['rest']
    has_doi = 'doi' in rest.lower()
    has_year_journal = bool(re.search(r'[A-Z][A-Za-z\s\.]{2,60}\s+\d+[:：]', rest))
    print(r['idx'], r['year'], 'doi' if has_doi else 'NO-DOI', '|', rest[:95])

print('\n=== 字母序检查（按首作者规范化键）===')
def key(s):
    s = unicodedata.normalize('NFD', s)
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return s.lower()
prev = None
for n, r in enumerate(refs):
    k = key(r['first'])
    flag = ''
    if prev is not None and k < prev:
        flag = '  <-- 逆序'
    print('%2d %s%s' % (n + 1, r['first'], flag))
    prev = k
