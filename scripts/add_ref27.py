# -*- coding: utf-8 -*-
"""补齐 4.1 第三点的 [27] 引用（该处原文用直引号，前一轮未命中）。"""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
ROOT = r'G:\predict\bladder-ici-response-prediction'
DOCX = os.path.join(ROOT, 'papers', 'manuscript_zh_revised_v2.docx')
MD = os.path.join(ROOT, 'manuscript_zh_revised_v2.md')

OLD = '而非"迁移失败"（见 3.4、4.4）。'
NEW = '而非"迁移失败"（见 3.4、4.4）；按预测模型报告规范，外部验证要求特征口径完整一致[27]。'

# md
t = open(MD, encoding='utf-8').read()
if OLD in t:
    t = t.replace(OLD, NEW, 1)
    open(MD, 'w', encoding='utf-8').write(t)
    print('md ok')
else:
    print('md miss')

# docx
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
    # 尝试合并段落替换
    for el in list(doc.element.body):
        if not el.tag.endswith('}p'):
            continue
        p = Paragraph(el, doc)
        full = ''.join(r.text for r in p.runs)
        if OLD in full:
            p.runs[0].text = full.replace(OLD, NEW, 1)
            for r in p.runs[1:]:
                r.text = ''
            hit = True
            break
if hit:
    doc.save(DOCX)
    print('docx ok')
else:
    print('docx miss —— 需检查引号形式')
