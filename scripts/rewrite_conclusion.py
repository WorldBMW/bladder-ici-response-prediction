# -*- coding: utf-8 -*-
"""润色第 5 节结论，与题名口径一致。"""
import sys
from copy import deepcopy
from docx import Document
from docx.text.paragraph import Paragraph

path = sys.argv[1]
doc = Document(path)

P1 = ('在 bulk 转录组层面，膀胱癌 ICI 耐药程序的信号不来自肿瘤上皮：fibroblast_caf 等屏障程序在 31,886 个肿瘤上皮细胞中'
      '完全不富集（fold=0.033，p=1.000），该阴性对照在三个单细胞队列中同向；耐药程序分与髓系及基质细胞评分同升'
      '（myeloid 在巨噬细胞 fold=13.5，p=0.006；bulk 层面 ρ=0.48），后者受基因集构造与单个癌旁样本限制，只作方向性证据。'
      '样本间的程序分差异因此主要反映细胞组成，而不是肿瘤细胞的耐药状态。')

P2 = ('同一队列的配对消融支持这一解释：在 IMvigor210 上以 39 维完整特征做患者级交叉验证，'
      '28 维的 clinical+biomarkers 模型（AUC 0.764，HL p=0.192）在判别力与校准上均不劣于 39 维全模型（AUC 0.755，HL p=0.040），'
      '而通路程序单独建模仅 0.509。该比较在训练队列内部完成，不受外部字段缺失影响；'
      '但在 298 例、68 个事件的样本量下，检验效能仅够排除较大的增量，ΔAUC ≤0.02 的小幅增益无法排除。')

P3 = ('full 模型的外部性能在本研究条件下不具可评估性：公开队列缺失 26/39 个临床与生物标志物特征，'
      '偏低的 AUC 源于 0 填充而非模型本身；仅用共有转录组特征所得的较高 AUC 同样不能读作迁移成功，'
      '其对应模型在训练集内近乎无判别力，且受批次结构混杂。即便外部队列字段完整，外部 AUC 也不能替代同队列内的配对消融。')

P4 = ('机制与形态学分支只提供方向性线索：SPP1+ 巨噬细胞与平滑肌的富集主要来自单个配对癌旁样本，'
      'Visium 分辨率下未确证空间排斥，形态学增量取自非 ICI 队列的生存终点，且主成分由同队列数据驱动筛选。'
      '本文因此不赋予“耐药程序”与“形态学表型”因果地位或临床效用；正文数值均可在随附的指标文件中复核。')


def find(prefix):
    for p in doc.paragraphs:
        if p.text.startswith(prefix):
            return p
    raise AssertionError(prefix)


def settext(p, text):
    runs = [r for r in p.runs if r.text]
    assert runs, 'no runs'
    runs[-1].text = text
    for r in runs[:-1]:
        r.text = ''


pA = find('在 bulk 转录组层面，膀胱癌 ICI 耐药程序的信号不来自肿瘤上皮')
pB = find('上述配对消融只在训练队列内部完成')
pC = find('机制与形态学分支只提供方向性线索')

settext(pA, P1)
settext(pB, P2)
settext(pC, P4)

new_el = deepcopy(pB._p)
pB._p.addnext(new_el)
pNew = Paragraph(new_el, pB._parent)
settext(pNew, P3)

doc.save(path)
print('ok: conclusion -> 4 paragraphs')
