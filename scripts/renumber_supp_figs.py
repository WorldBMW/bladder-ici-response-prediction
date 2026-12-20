# -*- coding: utf-8 -*-
"""补充图按出现顺序重编号：S7→S2, S2→S3, S3→S4, S4→S5, S5→S6, S6→S7（两阶段占位，避免连环撞）。"""
import re, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
from docx.text.paragraph import Paragraph

DOCX = r'G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx'
MD = r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md'
MAP = {'1': '1', '7': '2', '2': '3', '3': '4', '4': '5', '5': '6', '6': '7'}
PAT = re.compile(r'(补充图 ?S)(\d)')

doc = Document(DOCX)
hit = 0
miss = []
for el in list(doc.element.body):
    if not el.tag.endswith('}p'):
        continue
    p = Paragraph(el, doc)
    txt = ''.join(r.text for r in p.runs)
    if not PAT.search(txt):
        continue
    # 先尝试 run 级
    local = 0
    for r in p.runs:
        if PAT.search(r.text):
            r.text = PAT.sub(lambda m: m.group(1) + '@@' + MAP[m.group(2)] + '@@', r.text)
            local += 1
    if local and not PAT.search(''.join(r.text for r in p.runs)):
        hit += 1
        continue
    # run 被拆分：整段回写
    new = PAT.sub(lambda m: m.group(1) + '@@' + MAP[m.group(2)] + '@@', txt)
    if p.runs:
        p.runs[0].text = new
        for r in p.runs[1:]:
            r.text = ''
        hit += 1
    else:
        miss.append(txt[:40])

# 第二阶段：占位符落位
for el in list(doc.element.body):
    if not el.tag.endswith('}p'):
        continue
    for r in Paragraph(el, doc).runs:
        if '@@' in r.text:
            r.text = re.sub(r'@@(\d)@@', r'\1', r.text)
doc.save(DOCX)
print('docx 处理段 %d，未处理 %d' % (hit, len(miss)), miss)

t = open(MD, encoding='utf-8').read()
n0 = len(PAT.findall(t))
t = PAT.sub(lambda m: m.group(1) + '@@' + MAP[m.group(2)] + '@@', t)
t = re.sub(r'@@(\d)@@', r'\1', t)
open(MD, 'w', encoding='utf-8').write(t)
print('md 替换 %d 处' % n0)
