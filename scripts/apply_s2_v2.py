# -*- coding: utf-8 -*-
"""用新版图替换主稿中的补充图 S2（第 3 个含图段落）。"""
import sys, shutil, hashlib
from docx import Document
from docx.shared import Mm
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
DOC = r"papers\manuscript_zh.docx"
IMG = r"results\figures\external_feature_coverage_v2.png"
shutil.copy2(DOC, DOC + ".bak_s2v2")

doc = Document(DOC)
pics = []
for el in doc.element.body:
    if el.tag.split("}")[-1] == "p" and el.findall(".//" + qn("a:blip")):
        pics.append(el)
print("含图段落数", len(pics))
target = pics[2]
p = Paragraph(target, doc)
for r in list(p.runs):
    r._element.getparent().remove(r._element)
p.add_run().add_picture(IMG, width=Mm(168))
p.alignment = 1
doc.save(DOC)
print("已替换第 3 个图（S2）")

# 校验
doc2 = Document(DOC)
emb = {hashlib.md5(r.target_part.blob).hexdigest() for r in doc2.part.rels.values() if "image" in r.reltype}
h = hashlib.md5(open(IMG, "rb").read()).hexdigest()
print("新图已嵌入:", h in emb, "| 图数", len(pics))
