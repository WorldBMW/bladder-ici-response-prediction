# -*- coding: utf-8 -*-
"""消除参数括号与引用括号的撞形：PCA(50)、邻居(15) → 明确表述。"""
import os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
ROOT = r'G:\predict\bladder-ici-response-prediction'
DOCX = os.path.join(ROOT, 'papers', 'manuscript_zh_revised_v2.docx')
MD = os.path.join(ROOT, 'manuscript_zh_revised_v2.md')

OLD = 'PCA(50) → 邻居(15)'
NEW = 'PCA（50 个主成分）→ 邻居（15）'

t = open(MD, encoding='utf-8').read()
if OLD in t:
    open(MD, 'w', encoding='utf-8').write(t.replace(OLD, NEW, 1))
    print('md ok')
else:
    print('md miss')

from docx import Document
from docx.text.paragraph import Paragraph
doc = Document(DOCX)
hit = False
for el in list(doc.element.body):
    if not el.tag.endswith('}p'):
        continue
    p = Paragraph(el, doc)
    for r in p.runs:
        if OLD in r.text:
            r.text = r.text.replace(OLD, NEW, 1)
            hit = True
            break
    if hit:
        break
if not hit:
    for el in list(doc.element.body):
        if not el.tag.endswith('}p'):
            continue
        p = Paragraph(el, doc)
        full = ''.join(x.text for x in p.runs)
        if OLD in full:
            p.runs[0].text = full.replace(OLD, NEW, 1)
            for x in p.runs[1:]:
                x.text = ''
            hit = True
            break
if hit:
    doc.save(DOCX)
    print('docx ok')
else:
    print('docx miss')
