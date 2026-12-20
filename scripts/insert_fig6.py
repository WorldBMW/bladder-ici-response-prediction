# -*- coding: utf-8 -*-
"""补嵌入缺失的图 6（bulk 谱系富集评分）图片。"""
import copy
import json
from docx import Document
from docx.shared import Emu

ROOT = r'G:\predict\bladder-ici-response-prediction'
IMG = ROOT + r'\results\figures\fig8_lineage_marker_scores.png'
data = json.loads(open(ROOT + r'\scripts\_fetch.json', encoding='utf-8').read())
path = data['data']['document']['content']
doc = Document(path)
ps = doc.paragraphs

cap = None
for p in ps:
    if p.text.startswith('图 6. bulk 层面'):
        cap = p
        break
assert cap is not None

# 已有图片段（图 5）作模板
tpl = None
for i, p in enumerate(ps):
    if p._p.findall('.//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}drawing'):
        if ps[i + 1].text.startswith('图 5. 单细胞层面'):
            tpl = p
            break
assert tpl is not None, 'template figure paragraph not found'

ext = tpl._p.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent')
cx = int(ext.get('cx'))
print('template width EMU', cx)

new_p = cap.insert_paragraph_before()
if tpl._p.pPr is not None:
    new_p._p.insert(0, copy.deepcopy(tpl._p.pPr))
new_p.style = tpl.style
run = new_p.add_run()
run.add_picture(IMG, width=Emu(cx))

doc.save(path)
print('image inserted')
doc = Document(path)
print('inline_shapes', len(doc.inline_shapes))
for i, p in enumerate(doc.paragraphs):
    if p.text.startswith('图 6. bulk') or p.text.startswith('图 7. 空间'):
        prev = doc.paragraphs[i - 1]
        has = bool(prev._p.findall('.//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}drawing'))
        print(i, 'prev-is-image:', has, '|', prev.style.name, '|', p.text[:30])
