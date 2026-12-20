# -*- coding: utf-8 -*-
import json
import re
from docx import Document

data = json.loads(open(r'G:\predict\bladder-ici-response-prediction\scripts\_fetch.json', encoding='utf-8').read())
try:
    doc = Document(data['data']['document']['content'])
except Exception:
    doc = Document(r'G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx')


def cn(s):
    return len(re.findall(r'[\u4e00-\u9fff]', s))


ps = doc.paragraphs
i5 = next(i for i, p in enumerate(ps) if p.style.name.startswith('Heading') and p.text.strip().startswith('5. 结论'))
print('5. 结论 at', i5)
tot = 0
for i in range(i5, min(i5 + 8, len(ps))):
    p = ps[i]
    print(f'--- {i} [{p.style.name}] {cn(p.text)} 字')
    print(p.text)
    if p.style.name.startswith('Heading') and i > i5:
        break
    tot += cn(p.text)
print('结论总汉字:', tot)
