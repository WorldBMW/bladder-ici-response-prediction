# -*- coding: utf-8 -*-
"""精简至 8 幅：删除图 5（形态学主成分相关），其后图号顺延。"""
import sys, shutil
from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
F = r"papers\manuscript_zh.docx"
shutil.copyfile(F, F + ".bak_dropfig5")

doc = Document(F)

# 1) 先去掉正文里的（图 5）引用
for p in doc.paragraphs:
    if "模态互补提供了生物学依据" in p.text:
        for r in p.runs:
            if "（图 5）" in r.text:
                r.text = r.text.replace("（图 5）", "")
                print("已删引用:", r.text[-40:])

# 2) 删除第 5 个图段与其题注段
els = list(doc.element.body)
pics = [el for el in els if el.tag.split("}")[-1] == "p" and el.findall(".//" + qn("a:blip"))]
img_el = pics[4]
cap_el = None
nxt = img_el.getnext()
while nxt is not None:
    if nxt.tag.split("}")[-1] == "p" and Paragraph(nxt, doc).text.strip().startswith("图 5."):
        cap_el = nxt
        break
    nxt = nxt.getnext()
print("图段/题注找到:", img_el is not None, cap_el is not None)
img_el.getparent().remove(img_el)
if cap_el is not None:
    cap_el.getparent().remove(cap_el)

# 3) 重编号 6→5、7→6、8→7、9→8
S1 = [("图 9", "@I@"), ("图 8", "@J@"), ("图 7", "@K@"), ("图 6", "@L@")]
S2 = [("@I@", "图 8"), ("@J@", "图 7"), ("@K@", "图 6"), ("@L@", "图 5")]


def conv(t):
    for a, b in S1:
        t = t.replace(a, b)
    for a, b in S2:
        t = t.replace(a, b)
    return t


changed = 0
for p in doc.paragraphs:
    if not p.text.strip():
        continue
    tgt = conv(p.text)
    if tgt == p.text:
        continue
    if "".join(conv(r.text) for r in p.runs) != tgt:
        print("跨run跳过:", p.text[:40])
        continue
    for r in p.runs:
        r.text = conv(r.text)
    changed += 1
print("重编号段落", changed)

# 4) 摘要图数
for p in doc.paragraphs:
    if p.text.strip().startswith("字数与图表"):
        for r in p.runs:
            if "图 9 幅" in r.text:
                r.text = r.text.replace("图 9 幅", "图 8 幅")

doc.save(F)
print("saved")
d2 = Document(F)
for p in d2.paragraphs:
    t = p.text.strip()
    if t.startswith("图 ") and "." in t[:6]:
        print("  ", t[:46])
print(d2.paragraphs[3].text)
