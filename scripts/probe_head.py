# -*- coding: utf-8 -*-
import json
from docx import Document

ROOT = r'G:\predict\bladder-ici-response-prediction'
data = json.loads(open(ROOT + r'\scripts\_fetch.json', encoding='utf-8').read())
doc = Document(data['data']['document']['content'])
ps = doc.paragraphs
for i, p in enumerate(ps[:12]):
    print(i, '|', repr(p.style.name), '|', p.text)
