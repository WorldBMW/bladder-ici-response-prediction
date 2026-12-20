# -*- coding: utf-8 -*-
"""在主稿方法章首插入图 1 引导段、替换图 1 为新版流程图、改写图 1 题注。"""
import sys, copy, shutil, os
from docx import Document
from docx.shared import Mm
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")

DOC = r"papers\manuscript_zh.docx"
IMG = r"results\figures\workflow_overview_v2.png"

shutil.copy2(DOC, DOC + ".bak_pre_fig1v2")
doc = Document(DOC)
els = list(doc.element.body)

LEAD = (
    "本研究的技术路线由五个环节构成（图 1）：（a）汇集 11 个公开数据集，按用途分为 ICI 应答建模与外部验证、"
    "生存终点、H&E 形态学以及单细胞与空间转录组四组；（b）以 ssGSEA 计算 9 个基础通路程序，并合成耐药程序分与"
    "应答程序分，构成 11 个通路特征；（c）在 IMvigor210 中按患者级嵌套 5×5 交叉验证训练多模态模型，"
    "评估判别力、概率校准与特征贡献；（d）在两个同癌种外部队列与一个跨癌种队列上验证，并把泛化偏差拆解为"
    "字段缺失与信号不迁移两类来源；（e）在单细胞与空间分辨率上定位耐药程序的细胞与结构来源，并以肿瘤上皮作阴性对照。"
    "各环节的具体参数见 2.1–2.10。"
)

# 1) 定位方法章标题与图 1 图片段
head_idx = None
for i, el in enumerate(els):
    if el.tag.split("}")[-1] != "p":
        continue
    p = Paragraph(el, doc)
    if p.style.name.startswith("Heading") and p.text.strip() == "2. 材料与方法":
        head_idx = i
        break
print("方法章标题位置", head_idx)

# 2) 插入引导段（模板取 2.1 第一节的正文段，排除图题）
tpl = None
for el in els[head_idx + 1:]:
    if el.tag.split("}")[-1] == "p":
        pp = Paragraph(el, doc)
        t = pp.text.strip()
        if pp.style.name == "Normal" and t and not t.startswith("图 "):
            tpl = el
            break
new_el = copy.deepcopy(tpl)
np_ = Paragraph(new_el, doc)
if np_.runs:
    for r in np_.runs[1:]:
        r._element.getparent().remove(r._element)
    np_.runs[0].text = LEAD
else:
    np_.add_run(LEAD)
els[head_idx].addnext(new_el)
print("已插入引导段，长度", len(LEAD))

# 3) 替换图 1 图片
pic_par = None
for el in doc.element.body:
    if el.tag.split("}")[-1] != "p":
        continue
    if el.findall(".//" + qn("a:blip")):
        pic_par = el
        break
if pic_par is not None:
    p = Paragraph(pic_par, doc)
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    p.add_run().add_picture(IMG, width=Mm(168))
    print("已替换图 1，宽 168 mm")

# 4) 改写题注
CAP = (
    "图 1. 研究设计与多模态分析流程。（a）数据队列：11 个公开数据集按用途分为 ICI 应答建模与验证、生存终点、"
    "H&E 形态学以及单细胞/空间四组，标注样本量。（b）通路程序打分：在 log2(CPM+1) 表达矩阵上用 ssGSEA 计算 9 个"
    "基础程序，并合成耐药程序分（髓系、CAF、内皮与免疫排斥程序的均值减去效应与抗原呈递程序的均值）与应答程序分，"
    "共得 11 个通路特征。（c）建模与内部验证：临床 21、生物标志物 7 与通路 11 共 39 维特征输入 LightGBM，"
    "在患者级嵌套 5×5 交叉验证下仅用折外预测评估判别力、校准与决策曲线，并作特征消融与 SHAP 归因。"
    "（d）外部验证与偏差归因：在两个膀胱癌 ICI 队列与一个黑色素瘤队列上比较四种策略（0 填充、共有特征、"
    "pyComBat 校正及其组合），量化字段缺失与信号不迁移的相对贡献。（e）机制定位：在单细胞与空间转录组上定位"
    "耐药程序的细胞类型与空间格局，以三个单细胞数据集的一致性复现及肿瘤上皮阴性对照支撑结论。"
)
done = False
for p in doc.paragraphs:
    if p.text.strip().startswith("图 1.") and p.runs:
        p.runs[0].text = CAP
        for r in p.runs[1:]:
            r.text = ""
        done = True
        print("题注已改写")
        break
print("题注命中", done)

doc.save(DOC)
print("saved", DOC)
