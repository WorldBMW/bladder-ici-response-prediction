# -*- coding: utf-8 -*-
"""把原补充图 S2 提升为正文图 2，其后主图顺延，补充图 S3–S5 前移为 S2–S4。"""
import sys, shutil, re
from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
F = r"papers\manuscript_zh.docx"
shutil.copyfile(F, F + ".bak_figrenumber")

STAGE = [("补充图 S5", "§S4§"), ("补充图 S4", "§S3§"), ("补充图 S3", "§S2§"),
         ("补充图 S2", "§F2§"),
         ("图 2", "§F3§"), ("图 3", "§F4§"), ("图 4", "§F5§")]
FINAL = [("§S4§", "补充图 S4"), ("§S3§", "补充图 S3"), ("§S2§", "补充图 S2"),
         ("§F2§", "图 2"), ("§F3§", "图 3"), ("§F4§", "图 4"), ("§F5§", "图 5")]


def edit_par(p):
    old = p.text
    if not old.strip():
        return False
    cur = old
    for a, b in STAGE:
        cur = cur.replace(a, b)
    for a, b in FINAL:
        cur = cur.replace(a, b)
    if cur == old:
        return False
    # 逐 run 尝试（保持格式）
    ok = True
    for a, b in STAGE + FINAL:
        pass
    # 直接整体重写：保留首个 run 的格式，清空其余
    if p.runs:
        p.runs[0].text = cur
        for r in p.runs[1:]:
            r._element.getparent().remove(r._element)
    else:
        p.add_run(cur)
    return True


doc = Document(F)
n = 0
for p in doc.paragraphs:
    if edit_par(p):
        n += 1
print("段落改动", n)

for tb in doc.tables:
    for row in tb.rows:
        for c in row.cells:
            for p in c.paragraphs:
                if edit_par(p):
                    n += 1
                    print("表格内改动:", p.text[:60])

# 英文声明里的 S1–S5
for p in doc.paragraphs:
    if "S1–S5" in p.text:
        for r in p.runs:
            if "S1–S5" in r.text:
                r.text = r.text.replace("S1–S5", "S1–S4")
                print("声明已改:", p.text[:80])
        else:
            if "S1–S5" in p.text and all("S1–S5" not in r.text for r in p.runs):
                p.runs[0].text = p.text.replace("S1–S5", "S1–S4")

doc.save(F)
print("saved")

# 复核
d2 = Document(F)
pat = re.compile(r"(补充图 S[1-5]|图 [1-5])\s*[.．]")
for i, p in enumerate(d2.paragraphs):
    m = pat.match(p.text.strip())
    if m:
        print("  ", m.group(1), "|", p.text.strip()[:60])
