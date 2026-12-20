# -*- coding: utf-8 -*-
"""批 1：形态学两节（3.7 + 3.8 + 表 6）移入补充表 S13；表 7→表 6；表数 7→6；
图 3 题注 38→39；TRIPOD 措辞收紧。"""
import copy
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
F = ROOT / "papers" / "manuscript_zh.docx"
shutil.copyfile(F, str(F) + ".bak_morph2supp")

doc = Document(str(F))
body = doc.element.body
els = list(body)


def text_of(el):
    if el.tag.split("}")[-1] != "p":
        return ""
    return Paragraph(el, doc).text.strip()


# ---------- 1) 定位 3.7 起点到 3.8 正文终点 ----------
i_start = None
i_end = None
for i, el in enumerate(els):
    t = text_of(el)
    if t.startswith("3.7 病理形态学特征对临床模型的预后增量价值"):
        i_start = i
    if t.startswith("3.8 形态学与转录组的跨模态关联"):
        # 3.8 标题后一个是正文段
        j = i + 1
        while j < len(els) and not text_of(els[j]):
            j += 1
        i_end = j
print("删除区间:", i_start, "->", i_end)
assert i_start is not None and i_end is not None and i_end > i_start

# 保留一个正文模板段（用于插入新句）
template = None
for el in els:
    t = text_of(el)
    if t.startswith("三个队列的 C-index 均略高于 0.50"):
        template = el
        break
assert template is not None

# ---------- 2) 删除该区间内所有元素 ----------
removed = 0
for el in els[i_start:i_end + 1]:
    if el.getparent() is not None:
        body.remove(el)
        removed += 1
print("删除元素数:", removed, "（含表 6 表格与题注）")

# ---------- 3) 插入一句指向补充表 ----------
new = copy.deepcopy(template)
for r in new.findall(qn("w:r")):
    new.remove(r)
p = Paragraph(new, doc)
p.add_run(
    "病理基础模型形态学嵌入的增量分析（TCGA-BLCA，n=380；临床基线 C-index 0.658 → 集成 0.736，"
    "LRT p<0.001）及其与耐药程序分的跨模态关联（me_01 rho=0.248，FDR=2.3×10⁻⁵；me_06 rho=−0.157，"
    "FDR=0.027）见补充表 S13。该分析在同一队列内按 ΔC-index 与 LRT 挑选最优主成分后又在同队列报告 p 值，"
    "属数据驱动的探索性证据，不构成形态学优于转录组、或可用于 ICI 获益预测的论断。"
)
els[i_start - 1].addnext(new)
print("已插入指向补充表 S13 的一句")

# ---------- 4) 表 7 → 表 6 ----------
changed = 0
for p in doc.paragraphs:
    if "表 7" in p.text:
        for r in p.runs:
            if "表 7" in r.text:
                r.text = r.text.replace("表 7", "表 6")
                changed += 1
print("表 7→表 6 替换 run 数:", changed)

# ---------- 5) 表数 7→6 ----------
for p in doc.paragraphs:
    if p.text.strip().startswith("字数与图表"):
        for r in p.runs:
            if "表 7 张" in r.text:
                r.text = r.text.replace("表 7 张", "表 6 张")

# ---------- 6) 图 3 题注 38→39 ----------
for p in doc.paragraphs:
    if p.text.strip().startswith("图 3. 入模特征在外部队列中的可得性"):
        for r in p.runs:
            if "全部 38 个入模特征" in r.text:
                r.text = r.text.replace(
                    "全部 38 个入模特征",
                    "全部 39 个入模特征（response_score 为程序合成项、未参与 SHAP 归因，故图中为 38 行）")
                print("图 3 题注已改 39")

# ---------- 7) TRIPOD 措辞 ----------
for p in doc.paragraphs:
    if "TRIPOD+AI" in p.text and "补充表 S9" in p.text:
        for r in p.runs:
            if "遵循 TRIPOD+AI 声明" in r.text:
                r.text = r.text.replace(
                    "预测模型的开发与报告遵循 TRIPOD+AI 声明",
                    "预测模型的开发与报告参照 TRIPOD+AI 声明")
            if "条目对照见补充表 S9" in r.text:
                r.text = r.text.replace(
                    "条目对照见补充表 S9",
                    "关键条目对照见补充表 S9（覆盖建模、验证、校准与报告的主要项，未逐条填满全部 27 项）")
        print("TRIPOD 措辞已更新")

doc.save(str(F))
print("saved")
d2 = Document(str(F))
print("段落数:", len(d2.paragraphs), "表格数:", len(d2.tables))
for p in d2.paragraphs:
    if p.text.strip().startswith("表 ") or p.text.strip().startswith("3."):
        print("  ", p.text.strip()[:60])
