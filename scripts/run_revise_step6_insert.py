# -*- coding: utf-8 -*-
"""改稿第二轮：插入 2.11 方法、3.11 结果与表 7（方差分解），沿用原稿样式。"""
from __future__ import annotations
import copy
from pathlib import Path

from docx import Document
from docx.shared import Cm, Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

TARGET = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
doc = Document(str(TARGET))
P = doc.paragraphs


def one(prefix):
    hits = [p for p in P if p.text.startswith(prefix)]
    assert len(hits) == 1, f"{prefix!r} hits={len(hits)}"
    return hits[0]


def clone_para_before(anchor, text, src_para):
    """在 anchor 前插入一段，pPr 与首个 run 的 rPr 均取自 src_para。"""
    p = doc.add_paragraph()
    new_p = p._p
    if src_para._p.pPr is not None:
        new_p.insert(0, copy.deepcopy(src_para._p.pPr))
    run = p.add_run(text)
    if src_para.runs and src_para.runs[0]._element.rPr is not None:
        run._element.append(copy.deepcopy(src_para.runs[0]._element.rPr))
    anchor._p.addprevious(new_p)
    return p


head_src = one("3.10 特征可解释性")          # Heading 3 模板
body_src = one("本节不检验")                  # 正文模板
cap_src = one("表 6. SHAP")                   # 表题模板
note_src = one("注：队列来源与数据构成")        # 表注模板

anchor_results = one("3. 结果")               # 2.11 插在其前
anchor_disc = one("4. 讨论")                  # 3.11 插在其前

# ---------- 2.11 方法 ----------
clone_para_before(anchor_results, "2.11 组成归因的定量分析", head_src)
clone_para_before(anchor_results,
    "谱系方差分解。 把每个程序分（9 个基础程序与 resistance_score、response_score 两个合成项）作为因变量，以 2.7 的 8 条谱系 marker 评分（上皮、CAF、内皮、髓系、T 细胞、B/浆细胞、SPP1+ 巨噬细胞、中性粒）为自变量做线性回归，报告 R² 与 1,000 次 bootstrap 的 90% 置信区间；另做只含上皮评分的单变量回归，给出“仅上皮”可解释的比例。同一分析在 IMvigor210（RNA-seq，n=348）、TCGA-BLCA（RNA-seq，n=408）与 GSE32894（芯片，n=308）三个队列上重复，用以判断该分解是否依赖平台。程序分与谱系评分在同一队列内按 2.2 的口径重算，不跨队列合并，也不做跨平台数值比较。",
    body_src)
clone_para_before(anchor_results,
    "组成校正残差。 以 8 条谱系评分对每个程序分回归，取残差作为“去掉细胞组成后”的程序分，再检验残差与 ICI 应答的关联：单变量逻辑回归给出每升高 1 SD 的 OR 与 p 值，并按 BH 校正；把 11 个残差作为一组特征加入 28 维临床+生物标志物模型，用与 2.3 相同的患者级嵌套交叉验证评估增量，增量区间由 2,000 次配对 bootstrap 给出；另以 11 个残差单独建模，并在 GSE176307 上评估（不填充、只用共有程序）。",
    body_src)

# ---------- 3.11 结果 ----------
clone_para_before(anchor_disc, "3.11 耐药程序分的组成归因：方差分解与残差检验", head_src)
clone_para_before(anchor_disc,
    "把 11 个程序分分别对 8 条谱系评分做回归（表 7），可解释比例在 IMvigor210 中呈明显梯度：fibroblast_caf R²=0.717（90% CI 0.677–0.765）、immune_effector 0.630、resistance_score 0.572（0.503–0.657）、response_score 0.529、endothelial 0.513、tcell_inflamed 0.449，而 proliferation 0.366、checkpoint 0.345、immune_exclusion 0.316、apm 0.233、myeloid 0.187。只含上皮评分的单变量回归对全部程序的 R² 均 ≤0.087（resistance_score 0.053、fibroblast_caf 0.005）。TCGA-BLCA 重复出同一格局（CAF 0.792、内皮 0.429、耐药程序分 0.425、髓系 0.376、增殖 0.165），提示该分解是组织构成的属性，不依赖 ICI 治疗背景；GSE32894（芯片）全部程序仅 0.030–0.177，说明这一映射依赖定量平台，R² 不宜跨平台直接比较。",
    body_src)
clone_para_before(anchor_disc,
    "残差检验给出同一结论的另一面。以谱系评分校正后，残差与应答的关联只剩三项名义显著：resistance_score 残差 OR=0.67/SD（p=0.008）、proliferation 1.42（p=0.014）、immune_effector 1.41（p=0.015）；BH 校正后三者 q 均为 0.056，未过 0.05。把 11 个残差加入 28 维模型，AUC 由 0.7636 降至 0.7247（ΔAUC = −0.0391，90% CI −0.0802~0.0030，95% CI −0.0891~0.0097，p=0.12）；仅用残差建模 AUC 0.520；在 GSE176307 上残差模型 0.508（0.348–0.667）、原始程序分 0.592（0.453–0.732）。也就是说，程序分中与应答有关的那部分信息几乎全部包含在细胞组成里，去掉组成后的残差不再提供可用判别力。",
    body_src)

# ---------- 表 7 ----------
rows = [
    ("immune_effector", "0.630（0.579–0.695）", "0.559", "0.110", "0.011"),
    ("apm", "0.233（0.177–0.329）", "0.526", "0.166", "0.002"),
    ("checkpoint", "0.345（0.288–0.444）", "0.404", "0.144", "0.011"),
    ("myeloid", "0.187（0.140–0.282）", "0.376", "0.030", "0.009"),
    ("fibroblast_caf", "0.717（0.677–0.765）", "0.792", "0.047", "0.005"),
    ("endothelial", "0.513（0.443–0.593）", "0.429", "0.069", "0.087"),
    ("immune_exclusion", "0.316（0.250–0.404）", "0.481", "0.044", "0.043"),
    ("tcell_inflamed", "0.449（0.385–0.534）", "0.395", "0.142", "0.001"),
    ("proliferation", "0.366（0.307–0.453）", "0.165", "0.061", "0.050"),
    ("resistance_score", "0.572（0.503–0.657）", "0.425", "0.144", "0.053"),
    ("response_score", "0.529（0.467–0.605）", "0.244", "0.177", "0.005"),
]
header = ("程序", "IMvigor210 R²（90% CI）", "TCGA-BLCA R²", "GSE32894 R²", "仅上皮 R²（IMvigor210）")

cap = clone_para_before(anchor_disc,
    "表 7. 通路程序分的谱系方差分解（8 条谱系 marker 评分为自变量；IMvigor210 列括号内为 1,000 次 bootstrap 的 90% CI；对应 outputs/metrics/r3_variance_decomposition.csv）",
    cap_src)

src_tbl = doc.tables[5]                       # 表 6 作为样式来源
hdr_p = src_tbl.rows[0].cells[0].paragraphs[0]
dat_p = src_tbl.rows[1].cells[0].paragraphs[0]

tbl = doc.add_table(rows=1 + len(rows), cols=5)
tbl.style = doc.tables[1].style
tbl.autofit = True
widths = [Cm(3.2), Cm(4.2), Cm(2.6), Cm(2.6), Cm(3.2)]

for ri, values in enumerate([header] + rows):
    src_p = hdr_p if ri == 0 else dat_p
    for ci, val in enumerate(values):
        cell = tbl.cell(ri, ci)
        cell.width = widths[ci]
        para = cell.paragraphs[0]
        para._p.getparent().remove(para._p)
        newp = copy.deepcopy(src_p._p)
        cell._tc.append(newp)
        from docx.text.paragraph import Paragraph
        pp = Paragraph(newp, cell)
        if pp.runs:
            pp.runs[0].text = val
            for extra in pp.runs[1:]:
                extra._element.getparent().remove(extra._element)
        else:
            pp.add_run(val)

for ri, row in enumerate(tbl.rows):
    trPr = row._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit"); trPr.append(cant)
    if ri == 0:
        th = OxmlElement("w:tblHeader"); trPr.append(th)

cap._p.addnext(tbl._tbl)

clone_para_before(anchor_disc,
    "注：R² 为 8 条谱系评分（上皮、CAF、内皮、髓系、T 细胞、B/浆细胞、SPP1+ 巨噬细胞、中性粒）联合解释的程序分变异比例；“仅上皮”为只含上皮评分的单变量回归。TCGA-BLCA（n=408）与 GSE32894（n=308）未给区间。GSE32894 为芯片平台，数值不宜与两个 RNA-seq 队列直接比较。",
    note_src)

doc.save(str(TARGET))
print("inserted 2.11 / 3.11 / 表 7; saved")
