# -*- coding: utf-8 -*-
"""把 author-year 引用改为 Vancouver 编号（方括号），重排并重写参考文献列表。
用法: python convert_refs_numbered.py <docx> [--apply]
"""
import re
import sys
import json
import shutil
from docx import Document
from docx.text.paragraph import Paragraph

PATH = sys.argv[1]
APPLY = '--apply' in sys.argv

doc = Document(PATH)
body = doc.element.body
children = list(body)

W_P = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'
W_TBL = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tbl'
W_TC = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tc'

CITE = re.compile(
    r'(?<![A-Za-z0-9])'
    r'([A-Z][A-Za-zÀ-ÿ\-]{1,})'
    r'(?:\s+(?:and|&)\s+([A-Z][A-Za-zÀ-ÿ\-]{2,}))?'
    r'(?:\s+et\s+al\.?)?'
    r'\s*[，,]\s*'
    r'((?:19|20)\d{2})(?!\d)'
)

REF_START, REF_END = 210, 244   # body 中的参考文献段区间（含）


def surname_of_ref(par_text):
    m = re.match(r'(.+?)\s*\((\d{4})\)', par_text)
    head, year = m.group(1), m.group(2)
    sn = head.split(',')[0].strip()
    sn = re.sub(r'\s+(?:and\s+.*|et\s+al\.?)$', '', sn)
    return sn.split()[0] if sn != 'Cancer Genome Atlas Research Network' else 'Network', year


# ---------- 1. 建立编号映射（按文档流顺序） ----------
ref_par_map = {}
for i in range(REF_START, REF_END + 1):
    el = children[i]
    if el.tag != W_P:
        continue
    t = Paragraph(el, doc).text.strip()
    if not t:
        continue
    k = surname_of_ref(t)
    ref_par_map[k] = (i, t)

order = []
scan_log = []


def scan_text(txt, where):
    for m in CITE.finditer(txt):
        key = m.group(1)
        year = m.group(3)
        hit = None
        for (sn, y) in ref_par_map:
            if sn == key and y == year:
                hit = (sn, y)
                break
        if hit is None:
            scan_log.append(('UNMATCHED', where, m.group(0)))
            continue
        if hit not in order:
            order.append(hit)


for i, el in enumerate(children):
    if i >= REF_START:
        break
    if el.tag == W_P:
        scan_text(Paragraph(el, doc).text, f'p{i}')
    elif el.tag == W_TBL:
        for p in el.iter(W_P):
            scan_text(Paragraph(p, doc).text, f'tbl@{i}')

num = {k: n for n, k in enumerate(order, 1)}
print('唯一文献 %d 条；未匹配 %d 处' % (len(order), len(scan_log)))
for x in scan_log[:20]:
    print('  !!', x)
print('\n=== 编号 ===')
for n, k in enumerate(order, 1):
    print('%2d %s %s' % (n, k[0], k[1]))

orphans = [k for k in ref_par_map if k not in num]
print('\n未引用条目:', orphans)


# ---------- 2. 文本级重写 ----------
def build_label(nums):
    nums = sorted(set(nums))
    out = []
    i = 0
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


def rewrite(txt):
    spans = []
    for m in CITE.finditer(txt):
        key, year = m.group(1), m.group(3)
        hit = next(((sn, y) for (sn, y) in num if sn == key and y == year), None)
        if hit:
            spans.append((m.start(), m.end(), num[hit]))
    if not spans:
        return txt, []
    groups, cur = [], [spans[0]]
    for sp in spans[1:]:
        gap = txt[cur[-1][1]:sp[0]]
        if re.fullmatch(r'\s*[;；]\s*', gap):
            cur.append(sp)
        else:
            groups.append(cur)
            cur = [sp]
    groups.append(cur)
    out, last = [], 0
    repl = []
    for g in groups:
        s, e = g[0][0], g[-1][1]
        out.append(txt[last:s])
        label = build_label([x[2] for x in g])
        out.append(label)
        repl.append((s, e, txt[s:e], label))
        last = e
    out.append(txt[last:])
    return ''.join(out), repl


def apply_to_paragraph(par, new_text):
    """按 run 定位替换：仅当所有改动落在单个 run 内。"""
    runs = par.runs
    full = ''.join(r.text for r in runs)
    if full == new_text:
        return True
    if full == par.text and len(runs) <= 1:
        if runs:
            runs[0].text = new_text
            return True
        return False
    # 逐 run 求差异：用前缀/后缀公共部分定位替换区间
    # 简化：把整段文本按 run 边界重算，仅允许单 run 承载全部文本
    pos, segs = 0, []
    for r in runs:
        segs.append((pos, pos + len(r.text), r))
        pos += len(r.text)
    diffs = []
    i = 0
    while i < min(len(full), len(new_text)) and full[i] == new_text[i]:
        i += 1
    j = 0
    while j < min(len(full), len(new_text)) - i and full[-1 - j] == new_text[-1 - j]:
        j += 1
    diffs.append((i, len(full) - j, new_text[i:len(new_text) - j]))
    for (s, e, rep) in diffs:
        host = None
        for (rs, re_, r) in segs:
            if rs <= s and e <= re_:
                host = (rs, re_, r)
                break
        if host is None:
            return False
        rs, re_, r = host
        r.text = r.text[:s - rs] + rep + r.text[e - rs:]
        # 重新计算边界
        segs = []
        pos = 0
        for rr in par.runs:
            segs.append((pos, pos + len(rr.text), rr))
            pos += len(rr.text)
    return ''.join(r.text for r in par.runs) == new_text


changed = []
for i, el in enumerate(children):
    if i >= REF_START:
        break
    if el.tag == W_P:
        par = Paragraph(el, doc)
        new, repl = rewrite(par.text)
        if repl:
            changed.append((f'p{i}', repl))
            if APPLY:
                ok = apply_to_paragraph(par, new)
                if not ok:
                    print('!! 无法安全替换 p%d' % i)
    elif el.tag == W_TBL:
        for p in el.iter(W_P):
            par = Paragraph(p, doc)
            new, repl = rewrite(par.text)
            if repl:
                changed.append((f'tbl@{i}', repl))
                if APPLY:
                    ok = apply_to_paragraph(par, new)
                    if not ok:
                        print('!! 无法安全替换 tbl@%d' % i)

print('\n=== 正文替换 %d 处 ===' % len(changed))
for w, repl in changed:
    for (s, e, old, label) in repl:
        print('%s | %s -> %s' % (w, old, label))


# ---------- 3. 重写参考文献列表 ----------
def to_vancouver(t):
    m = re.match(r'^(?P<a>.+?)\s*\((?P<y>\d{4})\)\s*(?P<rest>.+)$', t)
    if not m:
        return None
    a = m.group('a').strip().rstrip('.')
    y, rest = m.group('y'), m.group('rest').strip()
    m2 = re.search(r'\.\s+(?P<j>[A-Z][A-Za-z&\.\s\-]{1,45}?)\s+(?P<v>\d+)[:：](?P<p>[^.]+)\.(?P<tail>.*)$', rest)
    if m2:
        title = rest[:m2.start()].strip().rstrip('.')
        tail = m2.group('tail').strip()
        s = '%s. %s. %s. (%s) %s:%s.' % (a, title, m2.group('j').strip(), y, m2.group('v'), m2.group('p'))
        if tail:
            s += ' ' + tail
        return s
    return '%s. (%s) %s' % (a, y, rest)


new_refs = []
print('\n=== 参考文献重排（前 → 后）===')
for n, k in enumerate(order, 1):
    i, old = ref_par_map[k]
    new = to_vancouver(old)
    if new is None:
        new = old
    new_line = '%d. %s' % (n, new)
    new_refs.append(new_line)
    print('\n[%d]\nOLD: %s\nNEW: %s' % (n, old, new_line))

if APPLY:
    shutil.copyfile(PATH, PATH + '.bak_refs')
    for idx, i in enumerate(range(REF_START, REF_START + len(new_refs))):
        par = Paragraph(children[i], doc)
        if par.runs:
            par.runs[0].text = new_refs[idx]
            for r in par.runs[1:]:
                r.text = ''
    # 删除多余段落（Kamoun 及之后的空档）
    for i in range(REF_START + len(new_refs), REF_END + 1):
        el = children[i]
        if el.tag == W_P and Paragraph(el, doc).text.strip():
            body.remove(el)
            print('删除未引用条目 p%d' % i)
    doc.save(PATH)
    print('\nsaved')
