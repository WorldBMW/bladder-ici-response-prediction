# -*- coding: utf-8 -*-
import json
from docx import Document

data = json.loads(open(r'G:\predict\bladder-ici-response-prediction\scripts\_fetch.json', encoding='utf-8').read())
doc = Document(data['data']['document']['content'])
ps = doc.paragraphs
keys = ['**背景', '背景：', '方法：', '结果：', '结论：', '字数与图表', '本节不检验', '(2) 旁证', '(1) 细胞类型定位', '图 7. bulk', '图 6. 空间']
for k in keys:
    hits = [(i, p) for i, p in enumerate(ps) if p.text.startswith(k)]
    print('===', k, 'hits', [i for i, _ in hits])
    for i, p in hits[:1]:
        print('   style:', p.style.name)
        print('   text:', p.text[:160])
        print('   runs:', len(p.runs), [r.text[:30] for r in p.runs[:6]])
print('--- contains 图 7 in body:', [i for i, p in enumerate(ps) if '（图 7）' in p.text])
print('--- contains 图 6B:', [i for i, p in enumerate(ps) if '图 6B' in p.text])
print('--- contains 图 7B:', [i for i, p in enumerate(ps) if '图 7B' in p.text])
print('--- 真正有信息量:', [i for i, p in enumerate(ps) if '真正有信息量的是阴性对照' in p.text])
print('--- 8,700:', [i for i, p in enumerate(ps) if '8,700' in p.text])
