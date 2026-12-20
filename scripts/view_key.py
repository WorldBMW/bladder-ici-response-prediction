# -*- coding: utf-8 -*-
import sys

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
doc = Document(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
keys = ["背景：", "方法：", "结果：", "结论：", "本研究的核心判断",
        "在 bulk 转录组层面，膀胱癌 ICI 耐药程序", "为检验膀胱癌模型在跨癌种",
        "SHAP 分析显示，full_model", "SHAP 分析显示 checkpoint",
        "本研究对领域的方法学提示", "三个队列的 C-index", "3.7 耐药程序"]
for p in doc.paragraphs:
    t = p.text.strip()
    if any(t.startswith(k) for k in keys):
        print("—" * 8)
        print(t)
