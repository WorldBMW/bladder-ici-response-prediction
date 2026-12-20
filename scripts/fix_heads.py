# -*- coding: utf-8 -*-
"""小标题与正文定位对齐：外部验证 → 可评估性。"""
import sys
from pathlib import Path

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
F = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
doc = Document(str(F))


def sub_in(old, new, label=""):
    for p in doc.paragraphs:
        if old not in p.text:
            continue
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                print("OK-run ", label)
                return
        full = p.text.replace(old, new)
        for r in list(p.runs)[1:]:
            r._element.getparent().remove(r._element)
        p.runs[0].text = full
        print("OK-para", label)
        return
    print("MISS", label)


sub_in("2.4 外部验证与泛化偏差归因", "2.4 外部队列的可评估性与泛化偏差归因", "2.4 标题")
sub_in("3.4 外部验证与外部泛化偏差的归因分析", "3.4 外部队列的可评估性与外部泛化偏差归因", "3.4 标题")
sub_in("3.5 跨癌种泛化评估", "3.5 跨癌种队列的结果与可评估性", "3.5 标题")

# 检查是否还有旧标题式表述
for p in doc.paragraphs:
    if "由髓系与基质细胞承载" in p.text:
        j = p.text.find("由髓系与基质细胞承载")
        print("RESIDUAL>>", p.text[max(0, j - 50):j + 60])

doc.save(str(F))
print("saved")
