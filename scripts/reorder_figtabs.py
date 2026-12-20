# -*- coding: utf-8 -*-
"""按正文讨论位置重排图表：
1) 图 1（研究设计）从 3.1 移到「2. 材料与方法」章首，使 3.1 只留表 1；
2) 表 5 移到外部验证 AUC 段落之后、覆盖度讨论之前，使表 5 与补充图 S2 各归其位；
3) 图 3（bulk 谱系）移到讨论 bulk 谱系一致性的段落之后。
"""
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
from docx.text.paragraph import Paragraph

P = r'G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx'
doc = Document(P)
body = doc.element.body
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}blip'


def blocks():
    return list(body)


def find_par(pred):
    for el in blocks():
        if el.tag.endswith('}p'):
            t = (Paragraph(el, doc).text or '').strip()
            if pred(t, Paragraph(el, doc).style.name):
                return el
    return None


def prev_el(el):
    x = el.getprevious()
    while x is not None and not (x.tag.endswith('}p') or x.tag.endswith('}tbl')):
        x = x.getprevious()
    return x


def next_el(el):
    x = el.getnext()
    while x is not None and not (x.tag.endswith('}p') or x.tag.endswith('}tbl')):
        x = x.getnext()
    return x


def move_block(anchor, items):
    cur = anchor
    for e in items:
        body.remove(e)
        cur.addnext(e)
        cur = e


log = []

# ---- 1. 图 1 → 「2. 材料与方法」章首 ----
cap1 = find_par(lambda t, s: t.startswith('图 1. 研究设计与多模态分析流程'))
img1 = prev_el(cap1)
h2 = find_par(lambda t, s: s == 'Heading 2' and t == '2. 材料与方法')
if cap1 is not None and img1 is not None and h2 is not None:
    move_block(h2, [img1, cap1])
    log.append('图 1 已移至「2. 材料与方法」章首')
else:
    log.append('图 1 移动失败：%s %s %s' % (cap1 is not None, img1 is not None, h2 is not None))

# ---- 2. 表 5 → 外部验证 AUC 段之后 ----
cap5 = find_par(lambda t, s: t.startswith('表 5. 外部验证与归因分析'))
tbl5 = next_el(cap5) if cap5 is not None else None
anchor5 = find_par(lambda t, s: t.startswith('在外部应答验证队列中'))
if cap5 is not None and tbl5 is not None and tbl5.tag.endswith('}tbl') and anchor5 is not None:
    move_block(anchor5, [cap5, tbl5])
    log.append('表 5 已移至外部验证段落之后')
else:
    log.append('表 5 移动失败')

# ---- 3. 图 3 → bulk 谱系一致性段之后 ----
cap3 = find_par(lambda t, s: t.startswith('图 3. bulk 层面的谱系富集评分'))
img3 = prev_el(cap3) if cap3 is not None else None
anchor3 = find_par(lambda t, s: t.startswith('bulk 层面的谱系一致性'))
if cap3 is not None and img3 is not None and anchor3 is not None:
    move_block(anchor3, [img3, cap3])
    log.append('图 3 已移至 bulk 谱系一致性段落之后')
else:
    log.append('图 3 移动失败')

doc.save(P)
print('\n'.join(log))

# 复核顺序
d2 = Document(P)
k = list(d2.element.body)
print('--- 复核 ---')
for i, x in enumerate(k):
    if x.tag.endswith('}tbl'):
        print('  %-4d [TBL]' % i)
    elif x.tag.endswith('}p'):
        t = (Paragraph(x, d2).text or '').strip()
        st = Paragraph(x, d2).style.name
        if st == 'Heading 2' or st == 'Heading 3':
            print('  %-4d [%s] %s' % (i, st, t))
        elif x.findall('.//' + A):
            print('  %-4d [IMG]' % i)
        elif re.match(r'^(图|表) ?\d+\.', t):
            print('  %-4d [题] %s' % (i, t[:40]))
