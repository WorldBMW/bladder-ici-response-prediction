# -*- coding: utf-8 -*-
"""精确双向核对：正文中"姓 + 年份"同段共现 vs 参考文献列表。"""
import re
import sys
from docx import Document
from docx.text.paragraph import Paragraph

PATH = sys.argv[1]
doc = Document(PATH)
children = list(doc.element.body)
paras = [(i, Paragraph(el, doc).text) for i, el in enumerate(children) if el.tag.endswith('}p')]

START = 209
body = [(i, t) for i, t in paras if i < START and t.strip()]
refs = [(i, t) for i, t in paras if 210 <= i <= 244]

# 列表首作者姓
ref_items = []
for i, t in refs:
    m = re.match(r'(.+?)\s*\((\d{4})\)', t)
    head = m.group(1)
    year = m.group(2)
    surname = head.split(',')[0].strip()
    surname = re.sub(r'\s+(?:and\s+.*|et\s+al\.?)$', '', surname)
    ref_items.append((i, surname, year, t))

print('=== 列表 %d 条：正文共现检查 ===' % len(ref_items))
uncited = []
for i, sn, yr, full in ref_items:
    hits = [pi for pi, t in body if sn.split()[0] in t and yr in t]
    if not hits:
        uncited.append((i, sn, yr, full))
    print(('CITED  ' if hits else 'ORPHAN '), i, sn, yr, '段', hits[:6])

print('\n=== 孤儿条目 ===')
for i, sn, yr, full in uncited:
    print(i, full)

# 反向：正文出现的 "Xxx et al., 20xx" 是否都能在列表找到
print('\n=== 正文引用串 → 列表匹配 ===')
pat = re.compile(r'([A-Z][A-Za-zÄÖÜäöüéèêçñ\'\-]{2,})((?:\s+et\s+al\.?)?(?:\s+and\s+[A-Z][A-Za-zÄÖÜäöüéèêçñ\'\-]{2,})?)\s*[，,]?\s*((?:19|20)\d{2})')
seen = {}
for pi, t in body:
    for m in pat.finditer(t):
        key = (m.group(1), m.group(3))
        seen.setdefault(key, []).append(pi)
sur_names = {sn.split()[0]: yr for i, sn, yr, _ in ref_items}
for (a, y), idxs in sorted(seen.items(), key=lambda kv: kv[1][0]):
    ok = sur_names.get(a) == y
    if not ok:
        print('NO-MATCH', a, y, '段', idxs)
print('（无输出即全部匹配）')
print('\n正文引用唯一 key 数:', len(seen), ' 列表条目数:', len(ref_items))
