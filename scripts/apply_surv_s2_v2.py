# -*- coding: utf-8 -*-
"""3.6：替换补充图 S2 为 C-index/HR 双面板、改题注、补 TCGA 的 HR 与 p、修正 n。"""
import sys, shutil, hashlib
from docx import Document
from docx.shared import Mm
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
F = r"papers\manuscript_zh.docx"
IMG = r"results\figures\survival_cindex_hr_v2.png"
shutil.copyfile(F, F + ".bak_survfig")

doc = Document(F)

# 1) 换第 4 张图（3.6 的箱线图）
pics = [el for el in doc.element.body
        if el.tag.split("}")[-1] == "p" and el.findall(".//" + qn("a:blip"))]
print("图数", len(pics))
p = Paragraph(pics[3], doc)
for r in list(p.runs):
    r._element.getparent().remove(r._element)
p.add_run().add_picture(IMG, width=Mm(165))
p.alignment = 1

# 2) 题注
CAP = ("补充图 S2. 耐药程序分在三个膀胱癌生存队列中的预后表现。A：连续 score 代入 Cox 模型的 C-index"
       "（红色虚线为 0.50 随机水平）；B：每升高 1 个 score 单位的风险比（hazard ratio，对数轴，点估计；"
       "红色虚线为 HR = 1），点上方标注 HR 与 log-rank p。UC_GENOME（n=153，ICI 队列）与 GSE32894（n=224）"
       "的 HR 均小于 1，TCGA-BLCA（n=406，非 ICI 队列）的 HR 为 4.17，三者均未达统计学显著（p = 0.35–0.59），"
       "方向不一致。")
cap = next(x for x in doc.paragraphs if x.text.startswith("补充图 S2."))
print("旧题注:", cap.text)
if cap.runs:
    cap.runs[0].text = CAP
    for r in cap.runs[1:]:
        r._element.getparent().remove(r._element)
else:
    cap.add_run(CAP)

# 3) 三个队列段与结论段
FIX = [
    ("TCGA-BLCA（n=408，非 ICI 队列）：C-index = 0.554；",
     "TCGA-BLCA（n=406，非 ICI 队列）：C-index = 0.554，连续 score 每 +1 单位 HR = 4.17，log-rank p = 0.345；"),
    ("GSE32894（n=224）：C-index = 0.551，连续 score 每 +1 单位 HR = 0.618。",
     "GSE32894（n=224）：C-index = 0.551，连续 score 每 +1 单位 HR = 0.618，log-rank p = 0.586。"),
    ("但所有关联均未达到统计学显著（p > 0.05）",
     "但所有关联均未达到统计学显著（p = 0.35–0.59）"),
]
for old, new in FIX:
    hit = False
    for par in doc.paragraphs:
        if old not in par.text:
            continue
        for r in par.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                hit = True
                break
        if not hit and par.runs:
            par.runs[0].text = par.text.replace(old, new)
            for r in par.runs[1:]:
                r._element.getparent().remove(r._element)
            hit = True
    print(("OK  " if hit else "MISS"), old[:34])

doc.save(F)
d2 = Document(F)
emb = {hashlib.md5(r.target_part.blob).hexdigest() for r in d2.part.rels.values() if "image" in r.reltype}
print("新图已嵌入:", hashlib.md5(open(IMG, "rb").read()).hexdigest() in emb)
for i in (94, 95, 96, 97):
    print(i, "|", d2.paragraphs[i].text[:150])
