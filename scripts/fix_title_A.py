# -*- coding: utf-8 -*-
"""题名改为方案 A。"""
import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)

def text(p):
    return ''.join(r.text for r in p.runs)

def set_para(p, new):
    assert p.runs
    p.runs[0].text = new
    for r in p.runs[1:]:
        r.text = ''

done = []
for p in doc.paragraphs:
    t = text(p)
    if t.startswith('膀胱癌 ICI 耐药程序的信号不来自肿瘤上皮而与髓系及基质细胞评分同升'):
        set_para(p, 'Bulk 耐药程序分反映细胞组成而非肿瘤细胞状态：膀胱癌 ICI 应答预测的边界与解释')
        done.append('zh')
    elif t.startswith('The ICI resistance program signal in bladder cancer is not carried'):
        set_para(p, 'Bulk resistance scores reflect cell composition, not tumor-cell state: the limits and interpretation of ICI response prediction in bladder cancer')
        done.append('en')
    elif t.startswith('Running title:'):
        set_para(p, 'Running title: Cell composition, not tumor state')
        done.append('running')

assert done == ['zh', 'en', 'running'], done
doc.save(path)
print('ok', done)
