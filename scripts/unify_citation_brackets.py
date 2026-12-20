# -*- coding: utf-8 -*-
"""把正文的半角括号文献标号统一改成方括号式：[1]、[2, 3]、[5–7]。"""
import re
import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)

CIT = re.compile(r'\((\d{1,2}(?:\s*,\s*\d{1,2})*(?:\s*[–-]\s*\d{1,2})?)\)')
MAXREF = 43


def splice(p, start, end, new):
    pos = 0
    first = True
    for r in p.runs:
        rs, re_ = pos, pos + len(r.text)
        pos = re_
        if re_ <= start or rs >= end:
            continue
        ls = max(start - rs, 0)
        le = min(end - rs, len(r.text))
        if first:
            r.text = r.text[:ls] + new + r.text[le:]
            first = False
        else:
            r.text = r.text[:ls] + r.text[le:]


def norm(inner):
    s = re.sub(r'\s+', '', inner)
    s = re.sub(r'[-,]', lambda m: ', ' if m.group(0) == ',' else '–', s)
    return s


paras = doc.paragraphs
try:
    ref_idx = next(i for i, p in enumerate(paras) if p.text.strip().startswith('参考文献'))
except StopIteration:
    ref_idx = len(paras)

changed = 0
samples = []
for p in paras[:ref_idx]:
    full = ''.join(r.text for r in p.runs)
    ms = list(CIT.finditer(full))
    if not ms:
        continue
    for m in reversed(ms):
        inner = m.group(1)
        nums = [int(x) for x in re.findall(r'\d+', inner)]
        if not nums or any(n < 1 or n > MAXREF for n in nums):
            continue
        new = '[' + norm(inner) + ']'
        splice(p, m.start(), m.end(), new)
        changed += 1
        if len(samples) < 8:
            samples.append((m.group(0), new))

# 表 4 内上一轮改成的全角括号改回方括号
for tb in doc.tables:
    for row in tb.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for old in ('（32）', '（33）'):
                    if old in ''.join(r.text for r in p.runs):
                        i = ''.join(r.text for r in p.runs).find(old)
                        splice(p, i, i + len(old), '[' + old.strip('（）') + ']')
                        changed += 1

assert changed >= 50, changed
doc.save(path)
print('converted', changed)
for a, b in samples:
    print(a, '->', b)
