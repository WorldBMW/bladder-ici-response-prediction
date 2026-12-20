# -*- coding: utf-8 -*-
"""结论三段再润色：拆长句、清指代、去一处破折号。"""
import sys
from docx import Document
from docx.text.paragraph import Paragraph

PATH = sys.argv[1]
doc = Document(PATH)
children = list(doc.element.body)

NEW = {}

NEW[195] = (
 '在 bulk 转录组层面，膀胱癌 ICI 耐药程序的信号主要由髓系与基质细胞承载，肿瘤上皮几乎不承载：'
 'myeloid 程序富集于巨噬细胞（fold=13.5，p=0.006），而 fibroblast_caf 在 31,886 个肿瘤上皮细胞中不富集'
 '（fold=0.033，p=1.000）；该格局在另两个独立单细胞队列中方向一致，5 条可检验判据在三个数据集中 3/3 同向。'
 '这就从细胞层面解释了通路程序为何不带来样本级判别力增量：样本间的程序分差异主要反映细胞组成，而非肿瘤细胞的耐药状态。'
 '同一队列的配对消融与之一致：在 IMvigor210 上以 39 维完整特征做患者级交叉验证时，'
 '28 维的 clinical+biomarkers 模型（AUC 0.764、HL p=0.192）在判别力与校准上均不劣于 39 维全模型'
 '（AUC 0.755、HL p=0.040），而通路程序单独建模仅 0.509。'
)

NEW[196] = (
 '上述配对消融只在训练队列内部完成，不受外部字段缺失影响；但在 298 例、68 个事件的样本量下，'
 '检验效能仅够排除较大的增量，ΔAUC ≤0.02 的小幅增益无法排除。'
 'full 模型的外部性能在本研究条件下不具可评估性：公开队列缺失 26/39 个临床与生物标志物特征，'
 '偏低的 AUC 源于 0 填充而非模型本身；仅用共有转录组特征所得的较高 AUC 同样不能读作迁移成功，'
 '其对应模型在训练集内近乎无判别力，且受批次结构混杂。'
 '即便外部队列字段完整，外部 AUC 仍不能替代同队列内的配对消融。'
)

NEW[197] = (
 '机制与形态学分支只提供方向性线索：SPP1+ 巨噬细胞与平滑肌的富集主要来自单个配对癌旁样本；'
 'Visium 分辨率下未确证空间排斥；形态学增量取自非 ICI 队列的生存终点，且主成分由同队列数据驱动筛选。'
 '本文因此不赋予“耐药程序”与“形态学表型”因果地位或临床效用；正文数值均可在随附的指标文件中复核。'
)

OLD_KEY = {195: '在 bulk 转录组层面', 196: '该配对比较只在训练队列内部完成', 197: '机制与形态学分支只提供方向性线索'}

for i, txt in NEW.items():
    p = Paragraph(children[i], doc)
    assert OLD_KEY[i] in p.text, (i, p.text[:30])
    runs = p.runs
    runs[0].text = txt
    for r in runs[1:]:
        r.text = ''
    print(i, 'len', len(p.text))

doc.save(PATH)
print('saved')
