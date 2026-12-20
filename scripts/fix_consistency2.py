# -*- coding: utf-8 -*-
"""补两处未命中：3.2 末句（段内定位）与 4.3（英文直引号）。"""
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


sub_in("其价值更多体现在机制可解释性与外部共有特征验证（见 3.4），而非训练集内的增量性能。",
       "其作用限于机制层面的刻画：既不构成训练集内的增量性能，也不构成可用的外部验证手段（见 3.4）。",
       "3.2-末句")

sub_in('提示模型的预测信号与"免疫检查点激活 + 髓系/基质屏障"的微环境表型相关（',
       '这可读作模型决策所依赖的信息维度与该微环境表型重叠（"免疫检查点激活 + 髓系/基质屏障"）；但这是对模型输入的解释，'
       '不构成该表型对 ICI 应答具因果作用的证据，也不改变 3.2 中通路程序未带来判别力增量的结论（',
       "4.3")

doc.save(str(F))
print("saved")
