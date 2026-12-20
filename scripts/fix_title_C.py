# -*- coding: utf-8 -*-
"""按方案 C 改题名，并把三处“含量”统一为“评分同升”（与 4.5 第 5 条“不报比例”一致）。"""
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

def replace_in_para(p, old, new):
    runs = p.runs
    full = ''.join(r.text for r in runs)
    idx = full.find(old)
    if idx < 0:
        return 0
    end = idx + len(old)
    pos = 0
    first = True
    for r in runs:
        rs, re_ = pos, pos + len(r.text)
        pos = re_
        if re_ <= idx or rs >= end:
            continue
        ls = max(idx - rs, 0)
        le = min(end - rs, len(r.text))
        if first:
            r.text = r.text[:ls] + new + r.text[le:]
            first = False
        else:
            r.text = r.text[:ls] + r.text[le:]
    return 1

done = []
for p in doc.paragraphs:
    t = text(p)
    if t.startswith('膀胱癌 ICI 耐药程序的信号不来自肿瘤上皮而随'):
        set_para(p, '膀胱癌 ICI 耐药程序的信号不来自肿瘤上皮而与髓系及基质细胞评分同升：对 bulk 转录组应答预测失效的细胞层面解释')
        done.append('title_zh')
    elif t.startswith('The ICI resistance program signal in bladder cancer'):
        set_para(p, 'The ICI resistance program signal in bladder cancer is not carried by tumor epithelium but rises with myeloid and stromal program scores: a cell-level account of the failure of bulk transcriptomic response prediction')
        done.append('title_en')
    elif t.startswith('Running title:'):
        set_para(p, 'Running title: Non-epithelial resistance signal')
        done.append('running')
    elif t.startswith('结论：'):
        assert replace_in_para(p, '而随髓系与基质细胞含量升高，', '而与髓系及基质细胞评分同升，') == 1
        done.append('abstract')
    elif t.startswith('在 bulk 转录组层面，膀胱癌 ICI 耐药程序的信号不来自肿瘤上皮'):
        assert replace_in_para(p, '信号随髓系与基质细胞含量升高', '信号与髓系及基质细胞评分同升') == 1
        done.append('conclusion')

assert done == ['title_zh', 'title_en', 'running', 'abstract', 'conclusion'], done
doc.save(path)
print('ok', done)
