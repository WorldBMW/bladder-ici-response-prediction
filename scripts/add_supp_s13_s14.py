# -*- coding: utf-8 -*-
"""向补充材料追加 S13（形态学增量与跨模态关联，含原表 6）与 S14（DUTRENEO 结果）。"""
import copy
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
SUPP = ROOT / "papers" / "Supplementary_Tables_zh.docx"
BAK = ROOT / "papers" / "manuscript_zh.docx.bak_morph2supp"
shutil.copyfile(SUPP, str(SUPP) + ".bak_s1314")

src = Document(str(BAK))
# src 表：tbl5 = 形态学增量（5×6）；tbl4 = 外部验证（9×6，含两队列）
tbl_morph = None
tbl_ext = None
for t in src.tables:
    hdr = [c.text.strip() for c in t.rows[0].cells]
    if "最高单变量 C-index" in hdr:
        tbl_morph = t
    if hdr[:2] == ["队列", "策略"]:
        tbl_ext = t
assert tbl_morph is not None and tbl_ext is not None

doc = Document(str(SUPP))
body = doc.element.body
last = doc.paragraphs[-1]


def add_p(text, style_from=None):
    tmpl = style_from._p if style_from is not None else last._p
    new = copy.deepcopy(tmpl)
    for r in new.findall(qn("w:r")):
        new.remove(r)
    p = Paragraph(new, doc)
    p.add_run(text)
    body.append(new)
    return p


def add_tbl(tbl_el):
    body.append(copy.deepcopy(tbl_el))


# ---------------- S13 ----------------
add_p("补充表 S13. 病理基础模型形态学嵌入的预后增量与跨模态关联（TCGA-BLCA；"
      "对应 results/metrics/trace_model_survival_comparison.csv、tcga_clinical_increment.json、"
      "cross_modal_correlation.csv）")
add_p("在 TCGA-BLCA（n=380）中，集成 GigaPath + CHIEF + TiTAN 三个病理基础模型的 slide-level 嵌入，"
      "经患者级聚合与 PCA 取 25 个主成分（me_01–me_25）。三模型集成（ensemble_3model）的最高单变量 "
      "C-index = 0.611（me_06）。分析脚本中设有 0.60 的单变量参考线，其作用仅是决定哪些主成分写入展示，"
      "不是预设的统计显著性判据，也不是多模态集成的入选条件——单模型中 TiTAN 的增量最显著"
      "（C-index 0.659→0.751，Δ=+0.093，LRT p=0.0005），但其最高单变量 C-index 仅 0.588、并未越过该线。"
      "在临床基线模型（C-index = 0.658）基础上加入 25 个形态学主成分后，集成模型 C-index 提升至 0.736"
      "（Δ=+0.078），似然比检验 LRT 统计量=147.5（df=25），p<0.001（下表）。")
add_tbl(tbl_morph._tbl)
add_p("† 集成模型一次性加入全部 25 个形态学主成分时的联合似然比检验 p<0.001（df=25）；表中 LRT p 为加入"
      "最优单个主成分的检验。0.60 单变量参考线仅为探索性筛选阈值，不作显著性判据。")
add_p("须同时披露本分析的选择偏倚：25 个主成分、3 个基础模型及其各种组合中的最优者，都是先在同一队列"
      "（TCGA-BLCA，n=380）内按 ΔC-index 与 LRT 挑选、随后又在同一队列内报告 p 值，属数据驱动的同队列评估，"
      "p 值必然偏乐观；本研究未设独立验证队列。因此 Δ=+0.078 应解读为形态学嵌入与非 ICI 生存终点存在关联的"
      "探索性证据，其幅度与显著性须在独立队列中复现后方可定论（见正文 4.5 第 2、4 条）。")
add_p("跨模态关联。为检验形态学特征是否捕获了与耐药程序相关的组织学信息，计算 25 个形态学主成分与转录组"
      "耐药程序分的 Spearman 相关（TCGA-BLCA，n=382）。me_01 与耐药程序分显著正相关（rho=0.248，"
      "FDR=2.3×10⁻⁵），且 me_01 在耐药高分/低分组间存在显著差异（高分组中位 0.741 vs 低分组 −0.016，"
      "FDR=0.0002）；me_06 呈显著负相关（rho=−0.157，FDR=0.027）。这一关联提示病理基础模型提取的形态学"
      "主成分编码了与转录组耐药程序部分一致的微环境表型信息，但共 25 个主成分中仅 2 个达到显著，"
      "不足以支撑“形态学可替代或补充转录组耐药评估”的结论。")

# ---------------- S14 ----------------
add_p("补充表 S14. GSE328930（DUTRENEO）外部队列结果（对应 "
      "results/metrics/external_validation_combat_comparison.csv）")
ext = copy.deepcopy(tbl_ext._tbl)
# 删除 GSE176307 行，只留表头 + GSE328930
t = None
for el in [ext]:
    pass
from docx.table import Table
tmp_doc_el = ext
rows = ext.findall(qn("w:tr"))
for tr in rows[1:]:
    cells = tr.findall(qn("w:tc"))
    txt = "".join(n.text or "" for n in cells[0].iter(qn("w:t")))
    if "GSE328930" not in txt:
        ext.remove(tr)
add_tbl(ext)
add_p("注：该队列的应答终点为新辅助治疗后的 pCR，与训练集 RECIST 1.1 的 CR/PR 不可直接比较，"
      "应答率（52.4%，33/63）亦远高于训练集（22.8%），故其 AUC 仅作探索性跨终点参照，"
      "既不足以支持、也不足以否定模型的应答预测能力。\\* pyComBat 校正后 full_model AUC 仍低于随机水平。")

doc.save(str(SUPP))
print("saved", SUPP)

# 更新两处 S1–S12 的表述
for p in doc.paragraphs:
    if "S1–S12" in p.text:
        for r in p.runs:
            if "S1–S12" in r.text:
                r.text = r.text.replace("S1–S12", "S1–S14")
doc.save(str(SUPP))

d2 = Document(str(SUPP))
print("段落数", len(d2.paragraphs), "表数", len(d2.tables))
for p in d2.paragraphs:
    if p.text.strip().startswith("补充表 S1") or p.text.strip().startswith("补充材料"):
        print("  ", p.text.strip()[:70])
print("S14 表行数:", len(d2.tables[-1].rows))
for r in d2.tables[-1].rows:
    print("   ", [c.text.strip()[:20] for c in r.cells])
