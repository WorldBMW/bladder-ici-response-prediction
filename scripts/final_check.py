# -*- coding: utf-8 -*-
"""提交前总校验：字数、图题序列、图表引用、样式异常、摘要词数估算。"""
import json
import re
from docx import Document

ROOT = r'G:\predict\bladder-ici-response-prediction'
data = json.loads(open(ROOT + r'\scripts\_fetch.json', encoding='utf-8').read())
doc = Document(data['data']['document']['content'])
ps = doc.paragraphs


def cn(s):
    return len(re.findall(r'[\u4e00-\u9fff]', s))


# 摘要
abs_text = []
for p in ps:
    if p.text[:3] in ('背景：', '方法：', '结果：', '结论：') and cn(p.text) > 40:
        abs_text.append(p.text)
abs_cn = sum(cn(t) for t in abs_text)
print(f'摘要 {len(abs_text)} 段 {abs_cn} 汉字 ≈ {abs_cn*0.60:.0f}–{abs_cn*0.65:.0f} 英文词 (限 350)')

# 正文字数（1-5 章，排除图题/表题/参考文献）
body = 0
in_ref = False
for p in ps:
    t = p.text.strip()
    if t.startswith('参考文献'):
        in_ref = True
    if in_ref:
        continue
    if p.style.name.startswith('Heading'):
        continue
    if re.match(r'^(图|表|补充图|补充表)\s*S?\d', t) or t.startswith('注：') or t.startswith('\\*'):
        continue
    body += cn(t)
print(f'正文 {body} 汉字 ≈ {body*0.60:.0f}–{body*0.65:.0f} 英文词 (限 12,000)')

# 图题 / 表题
figs = [p.text[:8] for p in ps if re.match(r'^图\s*\d', p.text.strip()) and '.' in p.text[:8]]
print('图题:', figs)
tabs = sorted(set(re.match(r'^表\s*(\d)', p.text.strip()).group(1) for p in ps if re.match(r'^表\s*\d', p.text.strip())))
print('表题编号:', tabs)

# 图引用 / 表引用
txt = '\n'.join(p.text for p in ps)
print('图引用:', sorted(set(re.findall(r'图\s*(\d)', txt)), key=int))
print('表引用:', sorted(set(re.findall(r'(?<![补])表\s*(\d)', txt)), key=int))
print('图 8/9/10 残留:', re.findall(r'图\s*(?:8|9|10)', txt))

# 样式异常
print('空 Heading:', [(i, p.style.name) for i, p in enumerate(ps) if p.style.name.startswith('Heading') and not p.text.strip()])
print('Heading 序列:', [p.text[:12] for p in ps if p.style.name.startswith('Heading')])

# 图片
print('inline_shapes:', len(doc.inline_shapes))
print('页首行:', [p.text for p in ps if '字数与图表' in p.text[:12]])
print('DOI pending:', [p.text[:60] for p in ps if 'DOI' in p.text and 'pending' in p.text])
