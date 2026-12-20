# -*- coding: utf-8 -*-
"""结论三段润色：拆长句、显性化转折、补全 3/3 语义。md | docx"""
import json
import sys
from pathlib import Path
from docx import Document

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
MD = ROOT / 'manuscript_zh_revised_v2.md'

P1 = ('在 bulk 转录组层面，膀胱癌 ICI 耐药程序的信号主要由髓系与基质细胞承载，肿瘤上皮几乎不承载：'
      'myeloid 程序在巨噬细胞中富集（fold=13.5，p=0.006），fibroblast_caf 在 31,886 个肿瘤上皮细胞中不富集'
      '（fold=0.033，p=1.000）；该格局在另两个独立单细胞队列中方向一致，5 条可检验判据在三个数据集中 3/3 同向。'
      '这从细胞层面解释了通路程序为何不带来样本级判别力增量——样本间的程序分差异主要反映细胞组成，而非肿瘤细胞的耐药状态。'
      '与之相符，在 IMvigor210 的 39 维完整特征下做患者级交叉验证，28 维的 clinical+biomarkers 模型'
      '（AUC 0.764、HL p=0.192）在判别力与校准上均不劣于 39 维全模型（AUC 0.755、HL p=0.040），'
      '而通路程序单独建模仅 0.509。')

P2 = ('该配对比较只在训练队列内部完成，不受外部字段缺失影响；但在 298 例、68 个事件的样本量下，'
      '检验效能只足以排除较大的增量，无法排除 ΔAUC ≤0.02 的小幅增益。'
      'full 模型的外部性能在本研究条件下不具可评估性：公开队列缺失 26/39 个临床与生物标志物特征，'
      '偏低的 AUC 源于 0 填充而非模型本身；而仅用共有转录组特征所得的较高 AUC，'
      '其对应模型在训练集内近乎无判别力并受批次结构混杂，同样不能读作迁移成功。'
      '即便外部队列字段完整，外部 AUC 也不能替代同队列内的配对消融。')

P3 = ('机制与形态学分支只提供方向性线索：SPP1+ 巨噬细胞与平滑肌的富集主要来自单个配对癌旁样本；'
      'Visium 分辨率下未确证空间排斥；形态学增量取自非 ICI 队列的生存终点，且主成分由同队列数据驱动筛选。'
      '本文因此不赋予“耐药程序”与“形态学表型”因果地位或临床效用；'
      '正文报告的每个数值均对应随附的指标文件，可独立复核。')

NEW = [(P1, '在 bulk 转录组层面'), (P2, '该配对比较只在训练队列内部完成'), (P3, '机制与形态学分支')]
OLD_HEADS = ['在 bulk 转录组层面', '该内部结论的证据只来自训练队列的配对比较', '机制与形态学分支']


def patch_md():
    txt = MD.read_text(encoding='utf-8')
    for old_head, (new, _) in zip(OLD_HEADS, NEW):
        i = txt.index(old_head)
        j = txt.index('\n', i)
        txt = txt[:i] + new + txt[j:]
    MD.write_text(txt, encoding='utf-8')
    print('md ok')


def patch_docx():
    data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
    path = data['data']['document']['content']
    doc = Document(path)
    ps = doc.paragraphs
    for old_head, (new, new_head) in zip(OLD_HEADS, NEW):
        hits = [p for p in ps if p.text.startswith(old_head)]
        assert len(hits) == 1, (old_head, len(hits))
        p = hits[0]
        assert p.runs
        p.runs[0].text = new
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
    doc.save(path)
    doc = Document(path)
    ps = doc.paragraphs
    i5 = next(i for i, p in enumerate(ps) if p.style.name.startswith('Heading') and p.text.strip().startswith('5. 结论'))
    import re
    for i in range(i5 + 1, i5 + 5):
        p = ps[i]
        if not p.text.strip():
            continue
        print(f'--- {len(re.findall(chr(91)+chr(92)+"u4e00-"+chr(92)+"u9fff"+chr(93), p.text))} 字')
        print(p.text)


if sys.argv[1] == 'md':
    patch_md()
else:
    patch_docx()
