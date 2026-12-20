# -*- coding: utf-8 -*-
import json
import re
from docx import Document

data = json.loads(open(r'G:\predict\bladder-ici-response-prediction\scripts\_fetch.json', encoding='utf-8').read())
doc = Document(data['data']['document']['content'])
ps = doc.paragraphs


def cn(s):
    return len(re.findall(r'[\u4e00-\u9fff]', s))


i2 = next(i for i, p in enumerate(ps) if p.style.name.startswith('Heading') and p.text.strip().startswith('2. 材料与方法'))
i3 = next(i for i, p in enumerate(ps) if p.style.name.startswith('Heading') and p.text.strip().startswith('3. 结果'))
print('方法区', i2, '->', i3)
for i in range(i2, i3):
    p = ps[i]
    t = p.text.strip()
    if not t:
        continue
    tag = 'H' if p.style.name.startswith('Heading') else 'P'
    print(f'[{i}][{tag}][{cn(t)}] {t}')
