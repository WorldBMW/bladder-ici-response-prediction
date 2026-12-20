# -*- coding: utf-8 -*-
"""表 5 精简为 GSE176307（DUTRENEO 行移入补充表 S14）。"""
import shutil
import sys
from pathlib import Path

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
F = ROOT / "papers" / "manuscript_zh.docx"
shutil.copyfile(F, str(F) + ".bak_t5trim")

doc = Document(str(F))
t = doc.tables[4]
print("表 5 原行数:", len(t.rows))
drop = []
for i, row in enumerate(t.rows):
    if i == 0:
        continue
    if "GSE328930" in row.cells[0].text:
        drop.append(i)
print("待删行:", drop)
for i in reversed(drop):
    tr = t.rows[i]._tr
    tr.getparent().remove(tr)
print("表 5 现行数:", len(t.rows))

# 题注
for p in doc.paragraphs:
    if p.text.strip().startswith("表 5. 外部验证与归因分析"):
        for r in p.runs:
            if "表 5. 外部验证与归因分析（AUC 及 95% CI" in r.text:
                r.text = r.text.replace("表 5. 外部验证与归因分析（AUC 及 95% CI",
                                        "表 5. 外部验证与归因分析（GSE176307；AUC 及 95% CI")
                print("题注已改")
    # 表注里的 GSE328930 星号句
    if p.text.strip().startswith("\\* GSE328930") or p.text.strip().startswith("* GSE328930"):
        print("待删表注:", p.text[:60])
        p._p.getparent().remove(p._p)
        print("已删表注")

doc.save(str(F))
print("saved")
d2 = Document(str(F))
for r in d2.tables[4].rows:
    print("  ", [c.text.strip()[:22] for c in r.cells])
