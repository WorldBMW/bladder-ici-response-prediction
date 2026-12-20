# -*- coding: utf-8 -*-
"""替换图 5/6/7 三张主图为新绘版本（英文、180 mm），并同步题注措辞。"""
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.shared import Mm
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
F = ROOT / "papers" / "manuscript_zh.docx"
FIG = ROOT / "results" / "figures"
shutil.copyfile(F, str(F) + ".bak_fig567")

NEW = {
    5: FIG / "fig5_scrna_programs.png",
    6: FIG / "fig6_bulk_lineage.png",
    7: FIG / "fig7_spatial.png",
}

doc = Document(str(F))
els = list(doc.element.body)
pic_ps = [el for el in els if el.tag.split("}")[-1] == "p"
          and el.findall(".//" + qn("a:blip"))]
print("图片段数:", len(pic_ps))

for k, path in NEW.items():
    el = pic_ps[k - 1]
    p = Paragraph(el, doc)
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    p.add_run().add_picture(str(path), width=Mm(180))
    print("替换图", k, path.name)

# 题注微调
CAP7_OLD = "B：barrier-high 与 barrier-low spots 的程序分对比；C：各程序在 spots 上的相关性热图"
CAP7_NEW = ("B：不参与屏障分组定义的三个免疫程序（immune effector、T cell-inflamed、apm）"
            "在 barrier-high（上四分位）与 barrier-low spots 之间的比较（p 值来自 1,000 次"
            "标签置换），右侧为屏障复合分与免疫复合分的 spot 级散点；C：9 个程序在 4,086 个 "
            "spots 上的 Spearman 相关矩阵")
for p in doc.paragraphs:
    if CAP7_OLD in p.text:
        hit = False
        for r in p.runs:
            if CAP7_OLD in r.text:
                r.text = r.text.replace(CAP7_OLD, CAP7_NEW)
                hit = True
        if not hit:
            t = p.text.replace(CAP7_OLD, CAP7_NEW)
            for r in list(p.runs)[1:]:
                r._element.getparent().remove(r._element)
            p.runs[0].text = t
        print("已更新图 7 题注")

doc.save(str(F))
print("saved")
