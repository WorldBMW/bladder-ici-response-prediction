# -*- coding: utf-8 -*-
"""2.3 节润色：四块之间加承接、压缩重复辩解、去破折号与多余空格。docx|md。"""
import sys
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph

BLOCKS = {
    '训练队列。': ' 建模只使用 IMvigor210 一个队列（atezolizumab 治疗的晚期 UC II 期试验，n=348，298 例可评估，'
              '应答率 22.8%）。表达矩阵取自 IMvigor210CoreBiologies R 数据包的计数矩阵，TMB、PD-L1 IC/TC、'
              '新抗原负荷等生物标志物与临床变量取自配套临床表（Rosenberg et al., 2016; Mariathasan et al., 2018）。'
              '它是全部数据中唯一同时具备临床、生物标志物与转录组三类字段的数据集，因此建模与内部验证都在这一队列内完成。',
    '特征与模型。': ' 在同一队列内按模态构造四类模型并做特征消融：(1) clinical_only（21 特征：年龄、性别、ECOG、'
                '吸烟史、既往 BCG、既往铂类、转移部位、免疫表型等）；(2) biomarkers_only（7 特征：TMB、PD-L1 IC、'
                'PD-L1 TC、新抗原负荷等）；(3) pathway_only（11 特征：ssGSEA 通路程序分）；(4) full_model'
                '（39 特征：三模态拼接）；另设 clinical+biomarkers（28 特征）作为简约对照。full_model 与双模态组合'
                '用 LightGBM 拟合（Ke et al., 2017），单模态用逻辑回归作为可解释基线，两者均基于 scikit-learn 实现'
                '（Pedregosa et al., 2011），并以 class_weight=balanced 处理 22.8% 的类别不平衡。',
    '验证与校准。': ' 性能评估采用患者级嵌套 5×5 交叉验证（外层 5 折评估、内层 5 折调参），同一患者的多个样本不会'
               '落入不同折，输出为折外（OOF）预测概率。AUC 与 AP 的 95% 置信区间由 Bootstrap 1000 次重采样给出；'
               '概率校准采用 Platt/isotonic 校准，并报告 Brier 评分、Brier skill score、校准斜率、'
               '期望校准误差（ECE）与 Hosmer–Lemeshow 检验。',
    '主模型定位。': ' 主模型按三条准则选定：覆盖全部可评估模态，能在两个同癌种外部队列上完成验证与偏差归因，'
               '便于与通路程序的机制及可解释性分析对接。据此以 full_model（39 特征）为主模型。特征消融显示，'
               '更简的 clinical+biomarkers 判别力数值略高（AUC 0.764 vs 0.755）、校准更优（补充表 S7），'
               '但二者差异不显著（DeLong p=0.880）。仍以 full_model 为主模型，是因为全部外部验证与偏差归因都在'
               '这套特征口径与共有通路特征口径上完成；外部队列可获得的字段只支持这两种检验，改以最简模型为主模型'
               '会使主模型失去外部验证。本文并列报告两者的判别力与校准，不主张 full_model 性能更优；若以简约性为先，'
               'clinical+biomarkers 可替代为主模型（见 4.5 第 1 条）。该模型的可靠性也受样本量约束：训练集 68 个事件'
               '对应 39 个特征，EPV≈1.7，过拟合风险不容忽视；校准斜率 0.633、HL p=0.040 进一步提示概率过度自信，'
               '部署前须在外部数据上重新校准。',
}

if sys.argv[1] == 'md':
    p = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
    lines = p.read_text(encoding='utf-8').split('\n')
    hit = 0
    for i, line in enumerate(lines):
        for tag, new in BLOCKS.items():
            if line.startswith('**' + tag + '**'):
                lines[i] = '**' + tag + '**' + new
                hit += 1
    p.write_text('\n'.join(lines), encoding='utf-8')
    print('md blocks', hit)
    raise SystemExit

doc = Document(sys.argv[1])
paras = [Paragraph(c, doc) for c in doc.element.body.iterchildren() if c.tag.endswith('}p')]
hit = 0
for tag, new in BLOCKS.items():
    hits = [p for p in paras if p.text.strip().startswith(tag)]
    assert len(hits) == 1, (tag, len(hits))
    p = hits[0]
    assert p.runs and p.runs[0].bold, ('首 run 应为粗体标签', tag)
    assert p.runs[0].text.strip().startswith(tag[:3]), (tag, p.runs[0].text[:12])
    p.runs[1].text = new
    for r in p.runs[2:]:
        r.text = ''
    hit += 1
    print('ok', tag, 'runs', len(p.runs))
doc.save(sys.argv[1])
print('docx blocks', hit)
