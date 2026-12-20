# -*- coding: utf-8 -*-
"""修正 3.9 新插入段落的标题样式误用 + 标点 + 图 1 重复图题。"""
import copy
import json
from docx import Document

ROOT = r'G:\predict\bladder-ici-response-prediction'
data = json.loads(open(ROOT + r'\scripts\_fetch.json', encoding='utf-8').read())
path = data['data']['document']['content']
doc = Document(path)
ps = doc.paragraphs


def adopt(src, dst):
    if dst._p.pPr is not None:
        dst._p.remove(dst._p.pPr)
    if src._p.pPr is not None:
        dst._p.insert(0, copy.deepcopy(src._p.pPr))
    dst.style = src.style


body_ref = None
for p in ps:
    if p.text.startswith('本节不检验'):
        body_ref = p
        break
assert body_ref is not None
cap_ref = None
for p in ps:
    if p.text.startswith('图 7. 空间转录组'):
        cap_ref = p
        break
assert cap_ref is not None

# 1) 137/138 正文段被误设 Heading 3
for p in ps:
    if p.text.startswith('bulk 层面的谱系一致性（IMvigor210') or p.text.startswith('跨队列重复（TCGA-BLCA'):
        print('fix style:', p.style.name, '->', body_ref.style.name, '|', p.text[:30])
        adopt(body_ref, p)

# 2) 图 6 图题样式回调（原 3.10 图题是 Normal）
for p in ps:
    if p.text.startswith('图 6. bulk 层面'):
        print('fix caption:', p.style.name, '->', cap_ref.style.name)
        adopt(cap_ref, p)

# 3) 删除 3.9 里残留的空 Heading 3 段
dead = [p for p in ps if p.style.name == 'Heading 3' and not p.text.strip()]
print('empty heading3:', len(dead))
for p in dead:
    p._p.getparent().remove(p._p)

# 4) 标点：句号 + 括号句 -> 括号内
hit = 0
for p in ps:
    for r in p.runs:
        if '本研究据此判定信号来源。（图 5C 给出该阴性对照的表达匹配零分布。）' in r.text:
            r.text = r.text.replace(
                '本研究据此判定信号来源。（图 5C 给出该阴性对照的表达匹配零分布。）',
                '本研究据此判定信号来源（图 5C 给出该阴性对照的表达匹配零分布）。')
            hit += 1
print('punct fixed:', hit)

doc.save(path)
print('saved')

# 重新打开核对
doc = Document(path)
ps = doc.paragraphs
print('--- 3.9-3.10 区 ---')
for i, p in enumerate(ps):
    if p.text.startswith('bulk 层面的谱系一致性') or p.text.startswith('跨队列重复') or p.text.startswith('图 6. bulk') or p.text.startswith('3.10 空间'):
        print(i, repr(p.style.name), p.text[:50])
print('--- 图 1 段落 ---')
for i, p in enumerate(ps):
    if p.text.startswith('图 1'):
        print(i, repr(p.style.name), p.text[:70])
