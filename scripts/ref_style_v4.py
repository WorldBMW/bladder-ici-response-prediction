# -*- coding: utf-8 -*-
"""体例改造：
1) 条款列举 (1)(2)… → ①②…
2) 正文引用 [n] → (n)
用法：python scripts/ref_style_v4.py [--md] [--docx]（都不给则 dry-run 统计）
"""
import os, re, sys
sys.stdout.reconfigure(encoding='utf-8')

ROOT = r'G:\predict\bladder-ici-response-prediction'
DOCX = os.path.join(ROOT, 'papers', 'manuscript_zh_revised_v2.docx')
MD = os.path.join(ROOT, 'manuscript_zh_revised_v2.md')
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

CIRCLE = {str(i): chr(0x2460 + i - 1) for i in range(1, 10)}
RE_ITEM = re.compile(r'[（(]([1-9])[)）]')
RE_CITE = re.compile(r'\[(\d{1,2}(?:\s*[,\u2013\-]\s*\d{1,2})*)\]')
MAX_REF = 39   # 当前参考文献条数上限，用于排除 [200,6000] 这类数值区间


def fmt_cite(m):
    body = m.group(1)
    nums = [int(x) for x in re.findall(r'\d+', body)]
    if any(n < 1 or n > MAX_REF for n in nums):
        return m.group(0)          # 不是引用，保持原样
    return '(' + re.sub(r'\s+', '', body) + ')'


def do_md(apply_):
    t = open(MD, encoding='utf-8').read()
    n_item, n_cite = len(RE_ITEM.findall(t)), len(RE_CITE.findall(t))
    t2 = RE_CITE.sub(lambda m: '(' + m.group(1) + ')', RE_ITEM.sub(lambda m: CIRCLE[m.group(1)], t))
    print('md: 条款 %d 处、引用 %d 处；残留 条款 %d / 方括号 %d'
          % (n_item, n_cite, len(RE_ITEM.findall(t2)), len(RE_CITE.findall(t2))))
    if apply_:
        open(MD, 'w', encoding='utf-8').write(t2)
        print('md 已写入')


def build(ts):
    spans, pos = [], 0
    for t in ts:
        s = t.text or ''
        spans.append((t, pos, pos + len(s)))
        pos += len(s)
    return spans


def replace_range(spans, start, end, new):
    first = True
    for node, s, e in spans:
        if e <= start or s >= end:
            continue
        txt = node.text or ''
        ls = max(s, start) - s
        le = min(e, end) - s
        if first:
            node.text = txt[:ls] + new + txt[le:]
            first = False
        else:
            node.text = txt[:ls] + txt[le:]


def process_para(p):
    ts = [el for el in p._p.iter(W + 't')]
    if not ts:
        return 0, 0
    n1 = n2 = 0
    while True:
        full = ''.join(t.text or '' for t in ts)
        m = RE_ITEM.search(full)
        if not m:
            break
        replace_range(build(ts), m.start(), m.end(), CIRCLE[m.group(1)])
        n1 += 1
    while True:
        full = ''.join(t.text or '' for t in ts)
        m = RE_CITE.search(full)
        if not m:
            break
        replace_range(build(ts), m.start(), m.end(), '(' + m.group(1) + ')')
        n2 += 1
    return n1, n2


def do_docx(apply_):
    from docx import Document
    from docx.text.paragraph import Paragraph
    doc = Document(DOCX)
    ti = tc = 0
    for el in list(doc.element.body):
        if not el.tag.endswith('}p'):
            continue
        a, b = process_para(Paragraph(el, doc))
        ti += a
        tc += b
    print('docx: 条款 %d 处、引用 %d 处' % (ti, tc))
    if apply_:
        doc.save(DOCX)
        print('docx 已写入')


if __name__ == '__main__':
    do_md('--md' in sys.argv)
    do_docx('--docx' in sys.argv)
