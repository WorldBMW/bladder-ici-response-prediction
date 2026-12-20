# -*- coding: utf-8 -*-
"""收尾：md 与 docx 各补最后一处空间叙事引用。"""
import json
from pathlib import Path
from docx import Document

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')

# md
MD = ROOT / 'manuscript_zh_revised_v2.md'
txt = MD.read_text(encoding='utf-8')
old = '（见 3.10 与局限性第 4 条）'
new = '（见 3.10 与 4.5 第 3 条）'
assert txt.count(old) == 1
MD.write_text(txt.replace(old, new), encoding='utf-8')
print('md ok')

# docx
data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
path = data['data']['document']['content']
doc = Document(path)
n = 0
for p in doc.paragraphs:
    for r in p.runs:
        if '与局限性第 8 条' in r.text:
            r.text = r.text.replace('与局限性第 8 条', '与 4.5 第 3 条')
            n += 1
assert n == 1, n
doc.save(path)
doc = Document(path)
allt = '\n'.join(p.text for p in doc.paragraphs)
print('残留 局限性第:', '局限性第' in allt)
print('清点 4.5 引用:', allt.count('4.5 第'))
