# -*- coding: utf-8 -*-
"""全部图并入正文：补充图 S1–S4 转为正文图，全稿重编号为 图 1–图 9（只转一次，逐 run 完成）。"""
import sys, shutil
from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
F = r"papers\manuscript_zh.docx"
shutil.copyfile(F, F + ".bak_fig9b")

S1 = [("补充图 S1", "@A@"), ("补充图 S2", "@B@"), ("补充图 S3", "@C@"), ("补充图 S4", "@D@"),
      ("图 5", "@E@"), ("图 4", "@F@"), ("图 3", "@G@"), ("图 2", "@H@")]
S2 = [("@A@", "图 2"), ("@B@", "图 4"), ("@C@", "图 5"), ("@D@", "图 9"),
      ("@E@", "图 8"), ("@F@", "图 7"), ("@G@", "图 6"), ("@H@", "图 3")]


def conv(t):
    for a, b in S1:
        t = t.replace(a, b)
    for a, b in S2:
        t = t.replace(a, b)
    return t


doc = Document(F)
changed, bad = 0, []
for p in doc.paragraphs:
    if not p.text.strip():
        continue
    tgt = conv(p.text)
    if tgt == p.text:
        continue
    per = "".join(conv(r.text) for r in p.runs)
    if per != tgt:
        bad.append(p.text[:50])
        continue
    for r in p.runs:
        nt = conv(r.text)
        if nt != r.text:
            r.text = nt
    changed += 1

for tb in doc.tables:
    for row in tb.rows:
        for c in row.cells:
            for p in c.paragraphs:
                tgt = conv(p.text)
                if tgt != p.text and "".join(conv(r.text) for r in p.runs) == tgt:
                    for r in p.runs:
                        r.text = conv(r.text)
                    changed += 1

print("段落变更", changed, "| 跨run未处理", bad)

DECL = ("补充材料（Supplementary Material）： 本文的补充材料（Supplementary Tables S1–S12）随稿件一并提交，"
        "各补充表的题注见补充文件（Supplementary Tables）。")
for p in doc.paragraphs:
    t = p.text.strip()
    if t.startswith("补充材料"):
        p.runs[0].text = DECL
        for r in p.runs[1:]:
            r._element.getparent().remove(r._element)
    if t.startswith("字数与图表"):
        for r in p.runs:
            if "图 5 幅" in r.text:
                r.text = r.text.replace("图 5 幅", "图 9 幅")

doc.save(F)
print("saved")
d2 = Document(F)
for p in d2.paragraphs:
    t = p.text.strip()
    if t.startswith("图 ") and "." in t[:6]:
        print("  ", t[:50])
print(d2.paragraphs[3].text)
