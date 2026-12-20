# -*- coding: utf-8 -*-
import json
import re
from docx import Document

ROOT = r'G:\predict\bladder-ici-response-prediction'
data = json.loads(open(ROOT + r'\scripts\_fetch.json', encoding='utf-8').read())
doc = Document(data['data']['document']['content'])


def cn(s):
    return len(re.findall(r'[\u4e00-\u9fff]', s))


# 按 Heading 3 切分讨论各节
secs = {}
cur = None
for p in doc.paragraphs:
    t = p.text.strip()
    if p.style.name == 'Heading 3' and re.match(r'^4\.\d', t):
        cur = t[:6]
        secs[cur] = 0
    elif p.style.name == 'Heading 2':
        cur = None
    elif cur:
        secs[cur] += cn(t)
print('讨论各节汉字数:', secs)
tot = sum(secs.values())
print('讨论合计:', tot)
for k, v in secs.items():
    print(f'  {k}: {v} 字, 占讨论 {v/tot*100:.0f}%')

# 4.5 各条
body = []
flag = False
for p in doc.paragraphs:
    t = p.text.strip()
    if p.style.name == 'Heading 3' and t.startswith('4.5'):
        flag = True
        continue
    if flag:
        if p.style.name.startswith('Heading'):
            break
        body.append(t)
full = ' '.join(body)
items = re.split(r'(?=(?<!\d)[1-7]\.\s)', full)
print('\n4.5 总字数:', cn(full))
for it in items:
    if cn(it) > 10:
        print(f'  [{cn(it):4d} 字] {it[:42]}')
