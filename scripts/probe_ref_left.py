# -*- coding: utf-8 -*-
import json
import re
from docx import Document

data = json.loads(open(r'G:\predict\bladder-ici-response-prediction\scripts\_fetch.json', encoding='utf-8').read())
doc = Document(data['data']['document']['content'])
for i, p in enumerate(doc.paragraphs):
    if '局限性第' in p.text:
        m = re.search(r'.{0,40}局限性第.{0,20}', p.text)
        print(i, '|', m.group(0) if m else p.text[:60])
        print('   runs:', [r.text[:40] for r in p.runs])
