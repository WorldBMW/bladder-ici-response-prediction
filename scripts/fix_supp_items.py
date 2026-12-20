# -*- coding: utf-8 -*-
"""修复清理时被过度截断的三条补充表条目。"""
import sys
from docx import Document
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8")
path = sys.argv[1]
doc = Document(path)

fix = {
    "S5 单细胞样本×细胞类型计数": "S5 单细胞样本×细胞类型计数（由 adata.obs 直接统计）",
    "S6 单细胞每样本质控": "S6 单细胞每样本质控（细胞数、n_genes 中位数、total counts 中位数、线粒体占比中位数；全数据集 Scrublet 双细胞去除率 5.0%）",
    "S12 ssGSEA 通路程序与单细胞注释 marker 的基因集清单": "S12 ssGSEA 通路程序与单细胞注释 marker 的基因集清单（基因数 4–15）",
}

n = 0
for p in doc.paragraphs:
    t = p.text.strip()
    if t in fix and p.runs:
        p.runs[0].text = fix[t]
        for r in p.runs[1:]:
            r.text = ""
        n += 1
        print("修复:", k if False else t, "->", fix[t])

doc.save(path)
print("fixed", n, path)
