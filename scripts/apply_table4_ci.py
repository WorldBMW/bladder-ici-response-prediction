# -*- coding: utf-8 -*-
"""表 4 加 n 列与 AUC 95% CI，并同步正文/表题/表注。"""
import sys, copy, shutil
from docx import Document
from docx.shared import Inches
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
DOC = r"papers\manuscript_zh.docx"
shutil.copy2(DOC, DOC + ".bak_t4ci")

doc = Document(DOC)
tbl = doc.tables[3]

ROWS = [
    ("方法", "类型", "n", "AUC（95% CI）", "AP"),
    ("本研究 full_model（OOF）", "多模态（39 特征，LightGBM）", "298", "0.755（0.686–0.817）", "0.509"),
    ("TMB", "单生物标志物", "234", "0.728（0.651–0.803）", "0.526"),
    ("PD-L1 IC", "单生物标志物", "297", "0.618（0.544–0.688）", "0.296"),
    ("TIDE-exclusion 签名（ssGSEA）", "转录组签名 [32]", "298", "0.530（0.451–0.603）", "0.242"),
    ("IMPRES（15 基因对，log 空间）", "转录组签名 [33]", "298", "0.501（0.419–0.577）", "0.263"),
    ("IMPRES（15 基因对，线性空间，稳健性对照）", "转录组签名 [33]", "298", "0.434（0.362–0.512）", "0.211"),
    ("Teff（T-effector）签名（ssGSEA）", "转录组签名 [33]", "298", "0.495（0.437–0.548）", "0.226"),
]
assert len(tbl.rows) == len(ROWS), (len(tbl.rows), len(ROWS))


def set_cell(cell, text, template_run=None):
    ps = cell.paragraphs
    p = ps[0]
    for extra in ps[1:]:
        extra._element.getparent().remove(extra._element)
    runs = p.runs
    if runs:
        runs[0].text = text
        for r in runs[1:]:
            r._element.getparent().remove(r._element)
    else:
        nr = p.add_run(text)
        if template_run is not None and template_run._element.rPr is not None:
            nr._element.insert(0, copy.deepcopy(template_run._element.rPr))


# 1) 增加第 5 列并移到「类型」之后
tbl.add_column(Inches(0.6))
for row in tbl.rows:
    tcs = row._tr.tc_lst
    last = tcs[-1]
    row._tr.remove(last)
    tcs[1].addnext(last)   # tcs[1] 为「类型」列

# 2) 写内容
for i, vals in enumerate(ROWS):
    row = tbl.rows[i]
    cells = row.cells
    tpl = None
    p0 = cells[1].paragraphs[0]
    if p0.runs:
        tpl = p0.runs[0]
    for j, v in enumerate(vals):
        set_cell(cells[j], v, template_run=tpl)
    # 数字列居中
    for j in (2, 3, 4):
        cells[j].paragraphs[0].alignment = 1

doc.save(DOC)
print("表 4 已重建为 5 列 x %d 行" % len(ROWS))
for r in tbl.rows:
    print(" | ".join(c.text.strip() for c in r.cells))
