# -*- coding: utf-8 -*-
"""用当前 docx 的图注重建 Figure_Legends.md（旧版仍是 8 图 + SF1–SF9 的历史编号）。"""
import sys, re
from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
DOC = r"papers\manuscript_zh.docx"
OUT = r"papers\Frontiers_in_Oncology\Figure_Legends.md"

doc = Document(DOC)
main, supp = [], []
for p in doc.paragraphs:
    t = p.text.strip()
    if re.match(r"^图 \d+\.", t):
        main.append(t)
    elif re.match(r"^补充图 S\d+\.", t):
        supp.append(t)

lines = ["# Figure Legends（Frontiers in Oncology 独立提交版）", "",
         f"> 与正文 `manuscript_zh.docx` 一致：共 {len(main)} 幅图（图 1–图 {len(main)}），全部置于正文，无独立补充图。"
         "正式投稿时本文件单独上传，或粘贴至稿件末尾的 Figure Legends 章节。", "",
         "---", "", "## 图注", ""]
for t in main:
    n, rest = t.split(".", 1)
    lines += [f"**{n}.**{rest}", ""]
if supp:
    lines += ["---", "", "## 补充图", ""]
    for t in supp:
        n, rest = t.split(".", 1)
        lines += [f"**{n}.**{rest}", ""]

open(OUT, "w", encoding="utf-8").write("\n".join(lines))
print("写入", OUT)
for t in main + supp:
    print(" -", t[:70])
