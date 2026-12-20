# -*- coding: utf-8 -*-
"""重写 2.10 的「统计方法补充说明」段：换成与「软件与可复现性。」并列的小标题，拆成两段，TRIPOD 句独立。"""
import sys, shutil
from copy import deepcopy
from docx import Document
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8")
F = r"papers\manuscript_zh.docx"
shutil.copyfile(F, F + ".bak_stat2")

doc = Document(F)
idx = next(i for i, p in enumerate(doc.paragraphs) if p.text.startswith("统计方法补充说明"))
print("目标段", idx)
p = doc.paragraphs[idx]
rpr = p.runs[0]._element.rPr
rpr_copy = deepcopy(rpr) if rpr is not None else None

A_HEAD = "统计假设与实现细节。"
A_BODY = ("① Bootstrap 95% CI 基于 OOF 预测概率向量有放回重采样 1000 次；OOF 预测本身来自嵌套交叉验证，"
          "但重采样是在给定折划分下对“患者”重抽样，反映的是患者抽样不确定性，未单独计入折划分本身带来的变异"
          "（本研究未重复嵌套 CV 以估计该成分），故 CI 可能略窄，正文据此对组间差异幅度保持保守解读，"
          "不以下限是否排除 0.5 作为唯一判据；② DeLong 检验假设观测相互独立，在交叉验证的配对 OOF 预测下仅近似成立，"
          "其 p 值用于模型间相对比较，可能略偏乐观，解读时结合效应量（ΔAUC）与置信区间；"
          "③ 连续 NRI 在小样本 OOF 下已知易膨胀，仅作参考，增量判据以 DeLong 与 IDI 为主。")
B_BODY = ("④ 所有多重比较族（程序×细胞类型富集、程序-应答关联、跨模态相关、空间屏障特异性）统一采用 BH-FDR 校正；"
          "⑤ 决策曲线分析采用净获益框架，鉴于 OOF 概率存在过度自信（校准斜率 <1），除基于原始概率的 DCA 外，"
          "另以交叉拟合 Platt 校准（5 折，校准器仅在训练折拟合、在留出折预测）后的概率重算净获益，"
          "作为校准敏感性对照（3.3、补充表 S8）；⑥ 亚组分析仅报告各亚组 OOF AUC 及其 Bootstrap 95% CI，"
          "未作亚组间两两假设检验，故不作多重比较校正，亦不作推断性结论。"
          "预测模型的开发与报告遵循 TRIPOD+AI 声明(27)，条目对照见补充表 S9。")


def remake(par, parts):
    for r in list(par.runs):
        r._element.getparent().remove(r._element)
    for text, bold in parts:
        r = par.add_run(text)
        if rpr_copy is not None:
            r._element.insert(0, deepcopy(rpr_copy))
        r.bold = bold


remake(p, [(A_HEAD, True), (A_BODY, False)])

new_el = deepcopy(p._element)
p._element.addnext(new_el)
p2 = Paragraph(new_el, p._parent)
remake(p2, [(B_BODY, False)])

doc.save(F)
print("已拆为两段")
for i, x in enumerate(Document(F).paragraphs[idx:idx + 3], start=idx):
    print(i, "|", len(x.text), "|", x.text[:60])
