# -*- coding: utf-8 -*-
"""补丁：补充材料声明中的编号范围（单 run 段落）。"""
from pathlib import Path
from docx import Document

T = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
doc = Document(str(T))
hits = [p for p in doc.paragraphs if p.text.startswith("补充材料（Supplementary Material）")]
assert len(hits) == 1
p = hits[0]
p.runs[0].text = "补充材料（Supplementary Material）： 本文的补充材料（Supplementary Tables S1–S16）随稿件一并提交，各补充表的题注见补充文件（Supplementary Tables）。"
doc.save(str(T))
print("ok")
