# -*- coding: utf-8 -*-
import sys
from pathlib import Path

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
doc = Document(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
for p in doc.paragraphs:
    t = p.text
    if "互补信息有限" in t:
        i = t.find("这些结果说明")
        print("A>>", repr(t[i:]))
        print("runs:", [(r.text[:20], r.bold) for r in p.runs][:6])
    if t.strip().startswith("SHAP 分析显示 checkpoint"):
        print("B>>", repr(t))
