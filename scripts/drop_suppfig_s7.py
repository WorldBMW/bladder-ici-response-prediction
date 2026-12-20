# -*- coding: utf-8 -*-
"""3.12 只保留表 7：删除补充图 S7，并同步正文引用与文末清单。"""
import sys

sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
from docx.text.paragraph import Paragraph

P = r'G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx'
doc = Document(P)
body = doc.element.body

# 1. 删除补充图 S7（图体 + 图题）
cap = None
for el in list(body):
    if el.tag.endswith('}p') and (Paragraph(el, doc).text or '').strip().startswith('补充图 S7.'):
        cap = el
        break
img = None
if cap is not None:
    x = cap.getprevious()
    while x is not None and not x.tag.endswith('}p'):
        x = x.getprevious()
    img = x
if cap is not None and img is not None:
    body.remove(cap)
    body.remove(img)
    print('已删除补充图 S7（图体+图题）')

# 2. 文本替换
EDITS = [
    ('（补充图 S7、表 7）', '（表 7）'),
    ('补充图 S1–S7', '补充图 S1–S6'),
    ('Supplementary Figures S1–S7', 'Supplementary Figures S1–S6'),
    ('Figures S1–S7', 'Figures S1–S6'),
    ('补充图 S1–S7 ', '补充图 S1–S6 '),
]
for old, new in EDITS:
    hit = False
    for el in list(body):
        if not el.tag.endswith('}p'):
            continue
        p = Paragraph(el, doc)
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                hit = True
                break
        if hit:
            break
        full = ''.join(r.text for r in p.runs)
        if old in full and p.runs:
            p.runs[0].text = full.replace(old, new)
            for r in p.runs[1:]:
                r.text = ''
            hit = True
            break
    print('替换 %-30s -> %s' % (old[:30], hit))

# 3. 删除文末清单中的 S7 行
for el in list(body):
    if el.tag.endswith('}p'):
        t = (Paragraph(el, doc).text or '').strip()
        if t.startswith('S7 SHAP'):
            body.remove(el)
            print('已删除清单行:', t[:40])
            break

doc.save(P)

# 复核
d = Document(P)
k = list(d.element.body)
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}blip'
print('body', len(k), 'TBL', sum(1 for x in k if x.tag.endswith('}tbl')),
      'IMG', sum(1 for x in k if x.tag.endswith('}p') and x.findall('.//' + A)))
print('补充图题:', [(Paragraph(x, d).text or '')[:14] for x in k
                   if x.tag.endswith('}p') and (Paragraph(x, d).text or '').strip().startswith('补充图 S')])
for x in k:
    if x.tag.endswith('}p'):
        t = (Paragraph(x, d).text or '').strip()
        if t.startswith('SHAP 分析显示，full_model') or t.startswith('补充图 S1–S6') or t.startswith('本文补充材料'):
            print('>>', t[:150])
