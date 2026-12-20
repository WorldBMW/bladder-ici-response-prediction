# -*- coding: utf-8 -*-
"""删除文末“补充表清单”整章，补充材料只在声明节写一句。"""
import sys
from docx import Document
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8")
path = sys.argv[1]
doc = Document(path)
els = list(doc.element.body)

# 定位章标题
start = None
for i, el in enumerate(els):
    if el.tag.split("}")[-1] != "p":
        continue
    p = Paragraph(el, doc)
    if p.style.name.startswith("Heading") and p.text.strip().startswith("补充表清单"):
        start = i
        break
print("章标题位置", start)

if start is not None:
    to_del = []
    for el in els[start:]:
        tag = el.tag.split("}")[-1]
        if tag == "sectPr":
            break
        to_del.append(el)
    print("待删元素", len(to_del))
    for el in to_del:
        t = Paragraph(el, doc).text.strip()[:40] if el.tag.split("}")[-1] == "p" else "[tbl]"
        print("  -", t)
        if el.getparent() is not None:
            el.getparent().remove(el)

# 声明句补一句指向补充文件
for p in doc.paragraphs:
    if p.text.strip().startswith("补充材料（Supplementary Material）"):
        new = (
            "补充材料（Supplementary Material）： 本文的补充材料（Supplementary Figures S1–S5、"
            "Supplementary Tables S1–S12）随稿件一并提交，各补充图与补充表的题注分别见正文相应位置"
            "及补充文件（Supplementary Tables）。"
        )
        p.runs[0].text = new
        for r in p.runs[1:]:
            r.text = ""
        break

doc.save(path)
print("saved")
