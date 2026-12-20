# -*- coding: utf-8 -*-
"""补齐图表在正文的点名引用：表 6、图 1。"""
import sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
from docx.text.paragraph import Paragraph

DOCX = r'G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx'
MD = r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md'

EDITS = [
    ('似然比检验 LRT 统计量=147.5（df=25），p<0.001。',
     '似然比检验 LRT 统计量=147.5（df=25），p<0.001（表 6）。'),
    ('各队列的样本量、应答者数与用途见表 1。',
     '各队列的样本量、应答者数与用途见表 1，整体研究设计与分析流程见图 1。'),
]

doc = Document(DOCX)
done = []
for old, new in EDITS:
    ok = False
    for el in list(doc.element.body):
        if not el.tag.endswith('}p'):
            continue
        p = Paragraph(el, doc)
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new, 1)
                ok = True
                break
        if ok:
            break
        full = ''.join(x.text for x in p.runs)
        if old in full:
            p.runs[0].text = full.replace(old, new, 1)
            for x in p.runs[1:]:
                x.text = ''
            ok = True
            break
    done.append((old[:16], ok))
doc.save(DOCX)
print('docx:', done)

t = open(MD, encoding='utf-8').read()
n = 0
for old, new in EDITS:
    if old in t:
        t = t.replace(old, new)
        n += 1
open(MD, 'w', encoding='utf-8').write(t)
print('md 替换 %d/%d' % (n, len(EDITS)))
