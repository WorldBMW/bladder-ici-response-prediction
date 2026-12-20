# -*- coding: utf-8 -*-
"""收尾：补充表编号 S1–S14、4.3 与 4.5 的形态学表述对齐补充表 S13。"""
import sys
from pathlib import Path

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
F = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
d = Document(str(F))


def repl(anchor, old, new):
    for p in d.paragraphs:
        if anchor in p.text and old in p.text:
            ok = False
            for r in p.runs:
                if old in r.text:
                    r.text = r.text.replace(old, new)
                    ok = True
            if not ok:
                t = p.text.replace(old, new)
                for r in list(p.runs)[1:]:
                    r._element.getparent().remove(r._element)
                p.runs[0].text = t
            print("OK", anchor[:14])
            return
    print("MISS", anchor[:14])


repl("补充材料（Supplementary Material）", "Supplementary Tables S1–S12",
     "Supplementary Tables S1–S14")

repl("形态学模态的增量（C-index 从 0.658",
     "同队列数据驱动筛选后的探索性估计）提示，病理基础模型从常规 H&E 切片中提取的形态学主成分编码了与转录组耐药程序一致的信息（me_01 与耐药分 rho=0.248）",
     "同队列数据驱动筛选后的探索性估计；补充表 S13）提示，病理基础模型从常规 H&E 切片中提取的形态学"
     "主成分与转录组耐药程序存在部分重叠（me_01 rho=0.248；25 个主成分中 2 个达显著）")

repl("2. 形态学模态只在非 ICI 终点上受检验", "在起作用。",
     "在起作用。相关表与选择偏倚说明见补充表 S13。")

d.save(str(F))
print("saved")
