# -*- coding: utf-8 -*-
"""最后三处润色与投稿包副本同步。"""
import shutil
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


sub_in("，且方向在不同队列间并不完全一致", "，方向在不同队列间也不完全一致", "3.6 双且")
sub_in("以其为输入的模型不应被期望提供超出临床与 TMB 的信息",
       "以其为输入的模型不应被期望提供超出临床与生物标志物的信息", "摘要-TMB口径")
sub_in('（"免疫检查点激活 + 髓系/基质屏障"）', "（“免疫检查点激活 + 髓系/基质屏障”）", "4.3 引号")

doc.save(str(F))
print("saved")
shutil.copyfile(F, r"G:\predict\bladder-ici-response-prediction\papers\Frontiers_in_Oncology\manuscript_zh.docx")
print("投稿包副本已同步")
