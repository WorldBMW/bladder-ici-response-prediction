# -*- coding: utf-8 -*-
"""补充结果：把 r3_variance_decomposition 的校正 R² 与各队列 bootstrap 区间写进 3.11，并把表 7 扩为 6 列。"""
from __future__ import annotations
import copy
from pathlib import Path

from docx import Document
from docx.shared import Cm
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

T = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
doc = Document(str(T))


def one(prefix):
    hits = [p for p in doc.paragraphs if p.text.startswith(prefix)]
    assert len(hits) == 1, f"{prefix!r} -> {len(hits)}"
    return hits[0]


def set_text(p, text):
    if not p.runs:
        p.add_run(text)
        return
    p.runs[0].text = text
    for r in p.runs[1:]:
        r._element.getparent().remove(r._element)


def append_text(p, text):
    p.runs[-1].text = p.runs[-1].text + text


# ---------- 1. 结果正文补一段（校正 R² 与队列区间） ----------
p1 = one("把 11 个程序分分别对 8 条谱系评分做回归")
new_p = copy.deepcopy(p1._p)
p1._p.addnext(new_p)
np = Paragraph(new_p, p1._parent)
set_text(np,
    "补充报告校正 R² 与各队列的区间，以确认上述排序不是自由度造成的。IMvigor210 的校正 R² 依次为 fibroblast_caf 0.711、immune_effector 0.621、resistance_score 0.562、response_score 0.518、endothelial 0.501、tcell_inflamed 0.436、proliferation 0.351、checkpoint 0.330、immune_exclusion 0.300、apm 0.215、myeloid 0.168，排序与未校正完全一致。TCGA-BLCA 的 90% 区间在多数程序上不与 0 重叠（CAF 0.762–0.826、内皮 0.365–0.507、耐药程序分 0.363–0.509、髓系 0.301–0.468），而 GSE32894 的区间普遍贴近 0（CAF 0.027–0.126、髓系 0.017–0.105、内皮 0.040–0.152），其校正 R² 相应降至 0.022、0.004 与 0.044——即“程序分≈组成读数”这一关系在芯片平台上基本不成立。这既是平台依赖的证据，也限定了本结论的外推范围：该分解在 RNA-seq 队列中稳健，不能直接套用于芯片或低深度测序数据。")

# ---------- 2. 表 7 题注与表注 ----------
set_text(one("表 7. 通路程序分的谱系方差分解"),
    "表 7. 通路程序分的谱系方差分解（8 条谱系 marker 评分为自变量；IMvigor210 列括号内为 1,000 次 bootstrap 的 90% CI，并附校正 R²；对应 outputs/metrics/r3_variance_decomposition.csv）")
append_text(one("注：R² 为 8 条谱系评分"),
    "“校正 R²”已扣除 8 个自变量的自由度（n=348，IMvigor210）。")

# ---------- 3. 重建表 7 为 6 列 ----------
rows = [
    ("immune_effector", "0.630（0.579–0.695）", "0.621", "0.559", "0.110", "0.011"),
    ("apm", "0.233（0.177–0.329）", "0.215", "0.526", "0.166", "0.002"),
    ("checkpoint", "0.345（0.288–0.444）", "0.330", "0.404", "0.144", "0.011"),
    ("myeloid", "0.187（0.140–0.282）", "0.168", "0.376", "0.030", "0.009"),
    ("fibroblast_caf", "0.717（0.677–0.765）", "0.711", "0.792", "0.047", "0.005"),
    ("endothelial", "0.513（0.443–0.593）", "0.501", "0.429", "0.069", "0.087"),
    ("immune_exclusion", "0.316（0.250–0.404）", "0.300", "0.481", "0.044", "0.043"),
    ("tcell_inflamed", "0.449（0.385–0.534）", "0.436", "0.395", "0.142", "0.001"),
    ("proliferation", "0.366（0.307–0.453）", "0.351", "0.165", "0.061", "0.050"),
    ("resistance_score", "0.572（0.503–0.657）", "0.562", "0.425", "0.144", "0.053"),
    ("response_score", "0.529（0.467–0.605）", "0.518", "0.244", "0.177", "0.005"),
]
header = ("程序", "IMvigor210 R²（90% CI）", "IMvigor210 校正 R²", "TCGA-BLCA R²", "GSE32894 R²", "仅上皮 R²（IMvigor210）")

old = doc.tables[6]
assert old.rows[0].cells[0].text.strip() == "程序"
hdr_p = old.rows[0].cells[0].paragraphs[0]
dat_p = old.rows[1].cells[0].paragraphs[0]

tbl = doc.add_table(rows=1 + len(rows), cols=6)
tbl.style = old.style
widths = [Cm(3.0), Cm(3.4), Cm(2.6), Cm(2.2), Cm(2.2), Cm(2.6)]

for ri, values in enumerate([header] + rows):
    src_p = hdr_p if ri == 0 else dat_p
    for ci, val in enumerate(values):
        cell = tbl.cell(ri, ci)
        cell.width = widths[ci]
        para = cell.paragraphs[0]
        para._p.getparent().remove(para._p)
        cell._tc.append(copy.deepcopy(src_p._p))
        pp = Paragraph(cell._tc[-1], cell)
        if pp.runs:
            pp.runs[0].text = val
            for extra in pp.runs[1:]:
                extra._element.getparent().remove(extra._element)
        else:
            pp.add_run(val)

for ri, row in enumerate(tbl.rows):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))
    if ri == 0:
        trPr.append(OxmlElement("w:tblHeader"))

old._tbl.addnext(tbl._tbl)
old._tbl.getparent().remove(old._tbl)

doc.save(str(T))
print("ok")
