# -*- coding: utf-8 -*-
import json
from docx import Document

data = json.loads(open(r'G:\predict\bladder-ici-response-prediction\scripts\_fetch.json', encoding='utf-8').read())
doc = Document(data['data']['document']['content'])
ps = doc.paragraphs
for k in ['背景：', '方法：', '结果：', '结论：', '字数与图表', '本节不检验', '(1) 旁证', '(2) 细胞类型定位', '图 6. bulk', '图 7. 空间']:
    hits = [p.text for p in ps if p.text.startswith(k) and len(p.text) > 20]
    print('===', k, len(hits))
    if hits:
        print(hits[0][:120])
        print('   ...tail:', hits[0][-90:])
print('图题序列:', [p.text.split('.')[0] for p in ps if p.text.startswith('图 ') and '.' in p.text[:6]])
print('（图 7）残留:', [p.text[:40] for p in ps if '（图 7）' in p.text])
print('图 6B 残留:', [p.text[:40] for p in ps if '图 6B' in p.text])
