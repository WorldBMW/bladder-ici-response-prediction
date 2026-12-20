# -*- coding: utf-8 -*-
"""恢复中文主标题为“主标题：副标题”双段式，并去掉冗余的“信号”。"""
import sys
from docx import Document

PATH = sys.argv[1]
OLD = '髓系与基质细胞而非肿瘤上皮承载膀胱癌 ICI 耐药程序信号'
NEW = '髓系与基质细胞而非肿瘤上皮承载膀胱癌 ICI 耐药程序：对 bulk 转录组应答预测的机制解释'

doc = Document(PATH)
hit = 0
for p in doc.paragraphs:
    if p.style.name.startswith('Heading') and OLD in p.text:
        runs = p.runs
        if not runs:
            print('NO RUN', p.text)
            continue
        runs[0].text = NEW
        for r in runs[1:]:
            r.text = ''
        hit += 1
        print('OK', p.style.name, '->', p.text)

# 页眉页脚也扫一遍
for sec in doc.sections:
    for hf in (sec.header, sec.footer, sec.first_page_header, sec.first_page_footer):
        if hf is None:
            continue
        for p in hf.paragraphs:
            if OLD in p.text:
                print('HEADER/FOOTER HIT:', p.text)

print('hits', hit)
if hit == 0:
    sys.exit(2)
doc.save(PATH)
print('saved')
