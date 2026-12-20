# -*- coding: utf-8 -*-
"""把 S2 换成棒棒糖图 + 重写题注 + 正文补 63.4/36.6。"""
import sys, shutil, hashlib
from docx import Document
from docx.shared import Mm
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
SRC = sys.argv[1]
IMG = r"results\figures\s2_candidate_shap_lollipop.png"
LOCAL = r"papers\manuscript_zh.docx"

doc = Document(SRC)

# 1) 定位含"补充图 S2"的段落
hits = [(i, el) for i, el in enumerate(doc.element.body)
        if el.tag.split("}")[-1] == "p" and "补充图 S2" in "".join(el.itertext())]
for i, el in hits:
    print(i, repr("".join(el.itertext())[:160]))

# 2) 找 3.4 首段（长段、含"补充图 S2"、不是题注）
body_par = None
for i, el in hits:
    t = "".join(el.itertext())
    if len(t) > 120 and not t.strip().startswith("补充图 S2"):
        body_par = (i, el, t)
print("\n正文段:", body_par[0], body_par[2][:300])

# 3) 替换第 3 个含图段落
pics = [el for el in doc.element.body
        if el.tag.split("}")[-1] == "p" and el.findall(".//" + qn("a:blip"))]
print("含图段落数", len(pics))
p = Paragraph(pics[2], doc)
for r in list(p.runs):
    r._element.getparent().remove(r._element)
p.add_run().add_picture(IMG, width=Mm(168))
p.alignment = 1

# 4) 重写题注（保留首个 run 的格式）
CAP = ("补充图 S2. 入模特征在外部队列中的可得性与重要性分布。全部 38 个入模特征按 full model"
       "（IMvigor210 训练集）的 mean(|SHAP|) 降序排列，横轴为该特征的 SHAP 重要性，数值标注于点右侧；"
       "蓝色表示在 GSE176307 中可直接计算的 12 个特征，橙色表示因该队列缺失而以 0 填充的 26 个特征。"
       "两组特征交错排列而非分组，以显示高重要性特征与可得性之间不存在对应关系："
       "可得特征合计占总重要性的 63.4%，零填充特征仍占 36.6%。")
cap_par = None
for i, el in hits:
    t = "".join(el.itertext()).strip()
    if t.startswith("补充图 S2"):
        cap_par = Paragraph(el, doc)
print("\n原题注:", repr(cap_par.text[:200]))
if cap_par.runs:
    cap_par.runs[0].text = CAP
    for r in cap_par.runs[1:]:
        r._element.getparent().remove(r._element)
else:
    cap_par.add_run(CAP)

# 5) 正文句补充
old = "覆盖度缺口见补充图 S2"
new = ("覆盖度缺口见补充图 S2；按 mean(|SHAP|) 加权，外部队列可得的 12 个特征仍承担模型总重要性的 63.4%，"
       "零填充的 26 个特征占 36.6%，其中 prior_bcg_Y（0.836）、metastasis_sites_LN Only（0.709）与 "
       "metastasis_sites_Liver（0.526）分别位列全模型第 3、6、10 位，这 3 个特征的重要性合计占总量的 18.6%")
pb = Paragraph(body_par[1], doc)
done = False
for r in pb.runs:
    if old in r.text:
        r.text = r.text.replace(old, new)
        done = True
print("正文替换成功:", done)

shutil.copyfile(SRC, LOCAL + ".bak_s2lollipop")
doc.save(SRC)
shutil.copyfile(SRC, LOCAL)
print("已保存")

# 6) 顺带报告"39"口径
d2 = Document(LOCAL)
for i, p in enumerate(d2.paragraphs):
    if "39" in p.text and ("特征" in p.text or "维" in p.text):
        print("[39]", i, p.text[:150])
