# -*- coding: utf-8 -*-
"""以 docx 为准重做 md 同步：34 条列表 + 一致的编号映射。"""
import re
import shutil
from pathlib import Path
from docx import Document
from docx.text.paragraph import Paragraph

MD = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
DOCX = r'G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx'

# 回滚到未改动的 md
shutil.copyfile(str(MD) + '.bak_refs', MD)

d = Document(DOCX)
ch = list(d.element.body)
W_P = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'
ref_start = next(i for i, el in enumerate(ch) if el.tag == W_P and Paragraph(el, d).text.strip() == '参考文献')
ref_lines = []
for el in ch[ref_start + 1:]:
    if el.tag != W_P:
        continue
    t = Paragraph(el, d).text.strip()
    if t.startswith('补充材料'):
        break
    if t:
        ref_lines.append(t)
print('docx 列表条数', len(ref_lines))

def key_of(t):
    m = re.match(r'(.+?)\s*\((\d{4})\)', t)
    if not m:
        m = re.match(r'\d+\.\s+(.+?)\s*\((?:19|20)\d{2}\)', t)
    sn = m.group(1).split(',')[0].strip()
    sn = re.sub(r'\s+(?:and\s+.*|et\s+al\.?)$', '', sn)
    return sn.split()[0]

# 以 docx 列表顺序（1..34）建立 姓 → 编号
order = []
for t in ref_lines:
    sn = re.match(r'\d+\.\s+([A-Z][A-Za-zÀ-ÿ\-]+)', t).group(1)
    order.append(sn)
num = {sn: i + 1 for i, sn in enumerate(order)}
print('编号', num)

text = MD.read_text(encoding='utf-8')
lines = text.split('\n')
start = next(i for i, l in enumerate(lines) if l.strip() == '## 参考文献')
end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith('## '))

CITE = re.compile(
    r'(?<![A-Za-z0-9])([A-Z][A-Za-zÀ-ÿ\-]{1,})'
    r'(?:\s+(?:and|&)\s+[A-Z][A-Za-zÀ-ÿ\-]{2,})?'
    r'(?:\s+et\s+al\.?)?\s*[，,]\s*((?:19|20)\d{2})(?!\d)'
)
YEAR = {}
for t in ref_lines:
    sn = re.match(r'\d+\.\s+([A-Z][A-Za-zÀ-ÿ\-]+)', t).group(1)
    y = re.search(r'\((\d{4})\)', t).group(1)
    YEAR[sn] = y

def build_label(nums):
    nums = sorted(set(nums))
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        if j - i >= 2:
            out.append('%d–%d' % (nums[i], nums[j]))
        else:
            out.extend(str(x) for x in nums[i:j + 1])
        i = j + 1
    return '[' + ', '.join(out) + ']'

def plan(full):
    spans = []
    for m in CITE.finditer(full):
        sn, y = m.group(1), m.group(2)
        if sn == 'Network' and 'Cancer' in num and YEAR.get('Cancer') == y:
            sn = 'Cancer'
        if sn not in num or YEAR.get(sn) != y:
            continue
        s, e = m.start(), m.end()
        if sn == 'Cancer':
            pre = 'Cancer Genome Atlas Research '
            if full[max(0, s - len(pre)):s] == pre:
                s -= len(pre)
        spans.append((s, e, num[sn]))
    if not spans:
        return full
    groups, cur = [], [spans[0]]
    for sp in spans[1:]:
        if re.fullmatch(r'\s*[;；]\s*', full[cur[-1][1]:sp[0]]):
            cur.append(sp)
        else:
            groups.append(cur)
            cur = [sp]
    groups.append(cur)
    out, last = [], 0
    for g in groups:
        s, e = g[0][0], g[-1][1]
        label = build_label([x[2] for x in g])
        if s > 0 and e < len(full) and full[s - 1] in '（(' and full[e] in '）)':
            out.append(full[last:s - 1] + label)
            last = e + 1
        else:
            out.append(full[last:s] + label)
            last = e
    out.append(full[last:])
    return ''.join(out)

missing = []
new_body = []
for l in lines[:start]:
    nl = plan(l)
    for m in CITE.finditer(l):
        if m.group(1) not in num:
            missing.append(m.group(0))
    new_body.append(nl)

print('未映射引用', set(missing))
out = new_body + ['## 参考文献', ''] + [x for line in ref_lines for x in (line, '')] + lines[end:]
MD.write_text('\n'.join(out), encoding='utf-8')
print('md 重写完成')
