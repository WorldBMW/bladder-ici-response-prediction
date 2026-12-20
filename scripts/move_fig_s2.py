# -*- coding: utf-8 -*-
"""把补充图 S2（覆盖度缺口）从 3.4 末段之后前移到表 5 脚注之后，使其靠近正文引用处。"""
import sys, shutil
from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
DOC = r"papers\manuscript_zh.docx"
shutil.copy2(DOC, DOC + ".bak_s2pos")

doc = Document(DOC)
els = list(doc.element.body)

# 找图段（含 blip 且无文本）与紧随的 S2 题注
fig_el = cap_el = None
for i, el in enumerate(els):
    if el.tag.split("}")[-1] != "p":
        continue
    if el.findall(".//" + qn("a:blip")):
        nxt = els[i + 1] if i + 1 < len(els) else None
        if nxt is not None and Paragraph(nxt, doc).text.strip().startswith("补充图 S2"):
            fig_el, cap_el = el, nxt
            break

# 找表 5 的脚注段（以 "* GSE328930 经 pyComBat" 开头）
anchor = None
for el in els:
    if el.tag.split("}")[-1] != "p":
        continue
    t = Paragraph(el, doc).text.strip()
    if t.startswith("* GSE328930 经 pyComBat") or t.startswith("\\* GSE328930 经 pyComBat"):
        anchor = el
        break

print("图段", fig_el is not None, "题注", cap_el is not None, "锚点", anchor is not None)
if fig_el is not None and cap_el is not None and anchor is not None:
    fig_el.getparent().remove(fig_el)
    cap_el.getparent().remove(cap_el)
    anchor.addnext(cap_el)
    anchor.addnext(fig_el)
    doc.save(DOC)
    print("已前移到表 5 脚注之后")
else:
    print("未移动")
