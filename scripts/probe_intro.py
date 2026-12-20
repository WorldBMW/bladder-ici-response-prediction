# -*- coding: utf-8 -*-
import json
import re
from docx import Document

data = json.loads(open(r'G:\predict\bladder-ici-response-prediction\scripts\_fetch.json', encoding='utf-8').read())
doc = Document(data['data']['document']['content'])
ps = doc.paragraphs


def cn(s):
    return len(re.findall(r'[\u4e00-\u9fff]', s))


i1 = next(i for i, p in enumerate(ps) if p.style.name.startswith('Heading') and p.text.strip().startswith('1. 引言'))
print('引言 at', i1)
for i in range(i1, i1 + 8):
    p = ps[i]
    print(f'--- {i} [{p.style.name}] {cn(p.text)} 字 runs={len(p.runs)}')
    print('   ', p.text[:70])
    if p.style.name.startswith('Heading') and i > i1:
        break
