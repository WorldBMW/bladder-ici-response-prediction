# -*- coding: utf-8 -*-
"""删除图 1 重复短图题（保留带面板说明的完整图题）。"""
import json
from docx import Document

ROOT = r'G:\predict\bladder-ici-response-prediction'
data = json.loads(open(ROOT + r'\scripts\_fetch.json', encoding='utf-8').read())
path = data['data']['document']['content']
doc = Document(path)
ps = doc.paragraphs
hits = [p for p in ps if p.text.startswith('图 1. ')]
print([h.text[:50] for h in hits])
assert len(hits) == 2
short = min(hits, key=lambda p: len(p.text))
print('delete:', short.text)
short._p.getparent().remove(short._p)
doc.save(path)
doc = Document(path)
print('remaining:', [p.text[:45] for p in doc.paragraphs if p.text.startswith('图 1. ')])
