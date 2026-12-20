# -*- coding: utf-8 -*-
"""把 4.5 五条的条目标题恢复为粗体（与原文 1-6 条风格一致）。"""
import copy
import json
import re
from docx import Document

ROOT = r'G:\predict\bladder-ici-response-prediction'
data = json.loads(open(ROOT + r'\scripts\_fetch.json', encoding='utf-8').read())
path = data['data']['document']['content']
doc = Document(path)
ps = doc.paragraphs
i45 = next(i for i, p in enumerate(ps) if p.style.name == 'Heading 3' and p.text.startswith('4.5'))
i46 = next(i for i, p in enumerate(ps) if p.style.name == 'Heading 3' and p.text.startswith('4.6'))

n = 0
for p in ps[i45 + 1:i46]:
    m = re.match(r'^(\d+\. )(.+?)：(.*)$', p.text, re.S)
    if not m:
        continue
    base = p.runs[0]
    rpr = copy.deepcopy(base._r.rPr) if base._r.rPr is not None else None
    for r in p.runs:
        r._r.getparent().remove(r._r)

    def add(text, bold):
        r = p.add_run(text)
        if rpr is not None:
            r._r.insert(0, copy.deepcopy(rpr))
        r.bold = bold

    add(m.group(1), False)
    add(m.group(2), True)
    add('：', False)
    add(m.group(3), False)
    n += 1

doc.save(path)
print('rebuilt', n)
doc = Document(path)
ps = doc.paragraphs
i45 = next(i for i, p in enumerate(ps) if p.style.name == 'Heading 3' and p.text.startswith('4.5'))
i46 = next(i for i, p in enumerate(ps) if p.style.name == 'Heading 3' and p.text.startswith('4.6'))
for p in ps[i45 + 2:i46]:
    print([(r.text[:26], r.bold) for r in p.runs][:3])
