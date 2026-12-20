# -*- coding: utf-8 -*-
"""结论压成两段。"""
import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)

P1 = ('bulk 转录组的 ICI 耐药程序分不携带肿瘤细胞的耐药信息：fibroblast_caf 等屏障程序在 31,886 个肿瘤上皮细胞中'
      '完全不富集（fold=0.033），三个单细胞队列一致；程序分与髓系及基质细胞评分同升（ρ=0.48），'
      '后者受基因集构造与单样本限制，只作方向性证据。该信号因此不带来样本级判别力增量：IMvigor210 中 full 模型 AUC 0.755，'
      '与临床+生物标志物模型的 0.764 相当（DeLong p=0.880），仅用通路程序为 0.509；'
      'ΔAUC ≤0.02 的小幅增益无法排除，但样本间的程序分差异反映的是细胞组成，不是肿瘤细胞状态。')

P2 = ('外部队列的 AUC 不构成泛化证据：公开队列缺失 26/39 个临床与生物标志物特征，低值来自 0 填充；'
      '仅用共有特征的 0.741 同样不是迁移成功，其模型在训练集内近乎无判别力，并受批次结构混杂。'
      '机制与形态学分支只提供方向性线索。bulk 耐药程序分应按细胞组成的读数解读，'
      '本文不赋予“耐药程序”与“形态学表型”因果地位或临床效用；数值可在随附指标文件复核。')


def find(prefix):
    for p in doc.paragraphs:
        if p.text.startswith(prefix):
            return p
    raise AssertionError(prefix)


def settext(p, text):
    runs = [r for r in p.runs if r.text]
    assert runs
    runs[-1].text = text
    for r in runs[:-1]:
        r.text = ''


a = find('在 bulk 转录组层面，膀胱癌 ICI 耐药程序的信号不来自肿瘤上皮')
b = find('同一队列的配对消融支持这一解释')
c = find('full 模型的外部性能在本研究条件下不具可评估性')
d = find('机制与形态学分支只提供方向性线索')

settext(a, P1)
settext(b, P2)

for p in (c, d):
    p._p.getparent().remove(p._p)

doc.save(path)
print('ok: conclusion -> 2 paragraphs, %d chars' % (len(P1) + len(P2)))
