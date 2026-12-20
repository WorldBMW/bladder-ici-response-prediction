# -*- coding: utf-8 -*-
import json
from docx import Document

data = json.loads(open(r'G:\predict\bladder-ici-response-prediction\scripts\_fetch.json', encoding='utf-8').read())
doc = Document(data['data']['document']['content'])
ps = doc.paragraphs
i45 = i46 = None
for i, p in enumerate(ps):
    if p.style.name == 'Heading 3' and p.text.startswith('4.5'):
        i45 = i
    if p.style.name == 'Heading 3' and p.text.startswith('4.6'):
        i46 = i
print('4.5 idx', i45, '| 4.6 idx', i46)
for i in range(i45, i46 + 1):
    p = ps[i]
    print(i, '|', repr(p.style.name), '| len', len(p.text), '| runs', len(p.runs), '|', p.text[:60])
