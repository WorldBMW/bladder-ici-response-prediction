# -*- coding: utf-8 -*-
"""重写 3.2 与已发表方法对比段：去提示词、重组为两段。"""
import sys
from copy import deepcopy
from docx import Document
from docx.text.paragraph import Paragraph

path = sys.argv[1]
doc = Document(path)

HEAD = '与已发表 ICI 应答预测方法的同队列对比。'

P1 = ('在同一批 IMvigor210 可评估样本与相同应答标签上，把本模型与已发表的 ICI 应答预测指标并列比较（表 4）。'
      '四个基于转录组的方法（full_model、TIDE-exclusion、IMPRES、Teff）在全部 298 例上计算，样本完全对齐；'
      '两个单标志物受原始字段缺失限制，TMB 覆盖 234 例、PD-L1 IC 覆盖 297 例。'
      'full_model 的 OOF AUC 为 0.755（95% CI 0.686–0.817），数值上略高于其余方法，'
      '但与最强的单指标 TMB（AUC 0.728，0.651–0.803）仅差 0.027，置信区间大幅重叠，因此本研究不声称在统计上优于这些方法。'
      '单标志物中 TMB 最强，PD-L1 IC 为 0.618（0.544–0.688）；转录组层面，'
      'TIDE 发表的免疫排斥签名（TIDE-exclusion，ssGSEA）[32]为 0.530（0.451–0.603），'
      'IMvigor210 衍生的 T-effector（Teff）签名[3]为 0.495（0.437–0.548），'
      'IMPRES 的 15 基因对签名[33]为 0.501（0.419–0.577）。')

P2 = ('四点说明：① 四个转录组方法在相同 298 例与相同标签上计算，单标志物在各自可用样本内与同一标签对齐，不涉及样本选择差异；'
      '② IMPRES 按已发表的 15 基因对规则（基因表达比值的均值）在 log2 标准化表达空间计算，'
      '以消除基因长度与文库大小差异对排序的影响，表 4 另给出线性原始表达空间中的结果（AUC 0.434、AP 0.211）作为预处理敏感性对照；'
      '③ 应答率 22.8% 的不平衡条件下，平均精度（AP）比 AUC 更具信息量，TMB 的 AP=0.526 略高于 full_model 的 0.509，'
      '提示 TMB 是本队列中区分应答最强的单一指标，本模型的优势主要在综合判别力（AUC）而非 AP；'
      '④ 本模型为训练队列上的 OOF 估计，对比方法为未在该队列训练的固定签名或单指标，二者并非完全对等，'
      '更严格的对比需要具备完整临床特征的外部队列，受公开队列特征缺失限制（见 3.4），目前只能在 IMvigor210 内部完成。'
      '结合表 3，临床+生物标志物块（AUC 0.764）是训练集内判别力最强的组合，'
      '加入通路程序（full_model，0.755）未显著提升判别力（DeLong p=0.880），'
      '通路程序因此被定位为可解释性与机制刻画模块（3.10 SHAP 中 checkpoint、immune_exclusion 进入特征重要性前列），'
      '而不是性能驱动因素；性能提升主要来自临床与生物标志物的整合。')

target = None
for p in doc.paragraphs:
    if p.text.startswith(HEAD):
        target = p
        break
assert target is not None, 'paragraph not found'

runs = [r for r in target.runs if r.text]
assert runs
runs[-1].text = P1
for r in runs[:-1]:
    r.text = ''

new_el = deepcopy(target._p)
target._p.addnext(new_el)
p2 = Paragraph(new_el, target._parent)
r2 = [r for r in p2.runs if r.text]
assert r2
r2[-1].text = P2
for r in r2[:-1]:
    r.text = ''

doc.save(path)
print('ok, split into 2 paragraphs')
print('P1 chars', len(P1), 'P2 chars', len(P2))
