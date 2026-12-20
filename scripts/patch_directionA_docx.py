# -*- coding: utf-8 -*-
"""把 A' 方向改动写入取回的 Canvas DOCX（就地替换，保留其余部件）。"""
import copy
import importlib.util
import json
import sys
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
DOCX = data['data']['document']['content']

spec = importlib.util.spec_from_file_location('rules', ROOT / 'scripts' / 'directionA_rules.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

doc = Document(DOCX)


def find(pred, label):
    hits = [p for p in doc.paragraphs if pred(p)]
    if len(hits) != 1:
        print('FAIL find %s: %d' % (label, len(hits)))
        sys.exit(1)
    return hits[0]


def set_text(p, text):
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def set_label_body(p, label, body):
    runs = p.runs
    if len(runs) < 2:
        set_text(p, label + ' ' + body)
        return
    runs[0].text = label
    runs[1].text = ' ' + body
    for r in runs[2:]:
        r._r.getparent().remove(r._r)


def insert_after(p, text):
    new_el = copy.deepcopy(p._p)
    p._p.addnext(new_el)
    np = Paragraph(new_el, p._parent)
    runs = np.runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    return np


def strip_label(s):
    return s.split('**', 2)[2].strip() if s.startswith('**') else s


# 标题与 running title
p = find(lambda x: x.text.startswith('临床与 TMB 主导'), 'title_zh')
set_text(p, R.TITLE_ZH_NEW.lstrip('# ').strip())

p = find(lambda x: x.text.startswith('Clinical features and TMB'), 'title_en')
set_text(p, R.TITLE_EN_NEW.strip('*'))

p = find(lambda x: x.text.startswith('Running title:'), 'running')
p.runs[0].text = 'Running title:'
p.runs[1].text = ' Myeloid origin of resistance signal'

# 摘要
p = find(lambda x: x.text.startswith('背景：'), 'abstract_bg')
set_label_body(p, '背景：', strip_label(R.ABS_BG_NEW))

p = find(lambda x: x.text.startswith('方法：'), 'abstract_method')
set_label_body(p, '方法：', strip_label(R.ABS_METHOD_NEW))

p = find(lambda x: x.text.startswith('结果：'), 'abstract_result')
set_label_body(p, '结果：', strip_label(R.ABS_RESULT_NEW))

p = find(lambda x: x.text.startswith('结论：'), 'abstract_conc')
set_label_body(p, '结论：', strip_label(R.ABS_CONC_NEW))

p = find(lambda x: x.text.startswith('关键词：'), 'keywords')
set_label_body(p, '关键词：', strip_label(R.KEYWORD_NEW))

# 3.2 段末追加衔接句
p = find(lambda x: '其价值更多体现在机制可解释性' in x.text, 's3.2_tail')
tail = p.runs[-1]
extra = ('信号存在却不带来样本级增量，需要一个来源层面的解释：若这些程序在样本间的变异主要由细胞组成差异驱动，'
         '而非肿瘤细胞自身的状态差异，则它们在样本级预测中本就不应提供超出细胞组成的信息。3.9 的细胞类型定位直接检验这一解释。')
if not tail.text.endswith('。'):
    tail.text = tail.text + ' '
tail.text = tail.text + extra

# 3.9 标题与引导段
p = find(lambda x: x.text.startswith('3.9 '), 's3.9_title')
set_text(p, R.S39_TITLE_NEW.lstrip('# ').strip())

p = find(lambda x: '本节采用两个非循环检验' in x.text, 's3.9_lead')
set_text(p, R.S39_LEAD_NEW)

# 3.9 两个子段编号对调
p = find(lambda x: x.text.startswith('(1) 程序分与 ICI 应答'), 's3.9_sub1')
p.runs[0].text = R.S39_SUB1_NEW.strip('*')

p = find(lambda x: x.text.startswith('(2) 单细胞细胞类型定位'), 's3.9_sub2')
p.runs[0].text = '(1) 细胞类型定位（GSE135337）：先给阴性对照结论。'
p.runs[1].text = (' fibroblast_caf 程序在 31,886 个肿瘤上皮细胞中完全不富集（fold=0.033，p=1.000），'
                  '而 myeloid 程序在巨噬细胞中富集（fold=13.5，p=0.006），信号来源指向髓系与基质而非肿瘤上皮。'
                  + p.runs[1].text.lstrip())

# 4.1 三段改写 + 追加边界段
p2 = find(lambda x: x.text.startswith('第三，机制与形态学层面的结果都只到方向性证据'), 'd4.1_3')

p = find(lambda x: x.text.startswith('本研究的核心发现可以归为三条判断'), 'd4.1_1')
set_text(p, R.D41_1_NEW)

p = find(lambda x: x.text.startswith('第二，本文遇到的'), 'd4.1_2')
set_text(p, R.D41_2_NEW)

set_text(p2, R.D41_3_NEW)
insert_after(p2, R.D41_4_NEW)

# 4.2 追加细胞来源解释段
p = find(lambda x: x.text.startswith('在机制层面需强调'), 'd4.2_last')
insert_after(p, R.D42_NEW_PARA)

# 结论四段
p = find(lambda x: x.text.startswith('在 IMvigor210 的患者级交叉验证中（39 维特征完整'), 'c5_1')
set_text(p, R.C5_1_NEW)

p = find(lambda x: x.text.startswith('full 模型的外部性能在本研究条件下不具可评估性'), 'c5_2')
set_text(p, R.C5_2_NEW)

p = find(lambda x: x.text.startswith('机制与形态学分支只提供方向性线索'), 'c5_3')
set_text(p, R.C5_3_NEW)

p = find(lambda x: x.text.startswith('本文提供的是一套可复现'), 'c5_4')
set_text(p, R.C5_4_NEW)

doc.save(DOCX)
print('SAVED', DOCX)
