# -*- coding: utf-8 -*-
"""docx：4.5 第 3 条补充癌旁样本限制 + 全文局限性引用重映射。"""
import json
from docx import Document

ROOT = r'G:\predict\bladder-ici-response-prediction'
data = json.loads(open(ROOT + r'\scripts\_fetch.json', encoding='utf-8').read())
path = data['data']['document']['content']
doc = Document(path)
ps = doc.paragraphs

# 1) 第 3 条补充“仅 1 例配对癌旁组织”
p3 = next(p for p in ps if p.text.startswith('3. 机制证据来自非治疗队列'))
old_frag = '未解析出独立的 CAF 与内皮细胞簇'
new_frag = '未解析出独立的 CAF 与内皮细胞簇，且仅 1 例配对癌旁组织，SPP1+ 巨噬细胞的阳性富集部分受该单一样本驱动'
done = False
for r in p3.runs:
    if old_frag in r.text:
        r.text = r.text.replace(old_frag + '，', new_frag + '；', 1)
        done = True
        break
if not done:
    raise AssertionError([r.text[:40] for r in p3.runs])
print('item3 patched:', new_frag in p3.text)

# 2) 引用重映射
REFS = [
    ('该权衡见局限性第 5 条', '该权衡见 4.5 第 1 条'),
    ('见局限性第 1 条', '见 4.5 第 1 条'),
    ('详见 3.7 与局限性第 2 条', '详见 3.7 与 4.5 第 2 条'),
    ('（局限性第 6 条）', '（4.5 第 4 条）'),
    ('见局限性第 4、10 条', '见 4.5 第 2、4 条'),
    ('详见局限性第 10 条', '详见 4.5 第 2 条'),
    ('记入局限性第 4 条', '记入 4.5 第 3 条'),
    ('见局限性第 7 条', '见 4.5 第 3 条'),
]
cnt = {old: 0 for old, _ in REFS}
for p in ps:
    for r in p.runs:
        for old, new in REFS:
            if old in r.text:
                cnt[old] += r.text.count(old)
                r.text = r.text.replace(old, new)
for old, c in cnt.items():
    print(f'  {c} × {old}')
missing = [k for k, v in cnt.items() if v == 0]
assert not missing, missing

doc.save(path)
doc = Document(path)
txt = '\n'.join(p.text for p in doc.paragraphs)
print('残留“局限性第”:', '局限性第' in txt)
import re
print('引用现状:', re.findall(r'4\.5 第 [\d、]+ 条', txt))
