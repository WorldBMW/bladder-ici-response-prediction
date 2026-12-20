# -*- coding: utf-8 -*-
"""清理主稿文末重复的补充材料章：删补图清单（题注已在正文）、去掉条目内文件名与本地路径。"""
import sys
from docx import Document
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8")

path = sys.argv[1]
doc = Document(path)
els = list(doc.element.body)


def set_text(el, text):
    p = Paragraph(el, doc)
    if not p.runs:
        p.add_run(text)
        return
    p.runs[0].text = text
    for r in p.runs[1:]:
        r.text = ""


def ptext(el):
    return Paragraph(el, doc).text.strip()


# 定位：声明节那一句、文末章标题
decl_idx = None
chap_idx = None
for i, el in enumerate(els):
    if el.tag.split("}")[-1] != "p":
        continue
    t = ptext(el)
    if t.startswith("补充材料（Supplementary Material）："):
        decl_idx = i
    if t == "补充材料（Supplementary Material）":
        chap_idx = i

print("decl_idx", decl_idx, "chap_idx", chap_idx)

# 1) 声明语句规范化
if decl_idx is not None:
    set_text(
        els[decl_idx],
        "补充材料（Supplementary Material）： 本文的补充材料（Supplementary Figures S1–S5、"
        "Supplementary Tables S1–S12）随稿件一并提交。",
    )

# 2) 文末章改造
if chap_idx is not None:
    set_text(els[chap_idx], "补充表清单（Supplementary Tables S1–S12）")

    # 从章标题往后处理，直到 sectPr
    i = chap_idx + 1
    to_delete = []
    while i < len(els):
        el = els[i]
        if el.tag.split("}")[-1] == "sectPr":
            break
        t = ptext(el) if el.tag.split("}")[-1] == "p" else ""
        if el.tag.split("}")[-1] == "p":
            style = Paragraph(el, doc).style.name
            if style.startswith("Heading"):
                break
            if t.startswith("以下图表因主文篇幅限制"):
                set_text(
                    el,
                    "补充表 S1–S12 的完整表格见随稿补充文件（Supplementary Tables），此处仅列各表标题。",
                )
            elif t in ("补充图", "补充表"):
                to_delete.append(el)
            elif style == "List Bullet" and t.startswith("S") and "png" in t:
                to_delete.append(el)  # 补充图条目：正文已有题注
            elif style == "List Bullet":
                # 去掉括号里的 csv 文件名
                import re

                new = re.sub(r"[（(][^（）()]*\.csv[^（）()]*[）)]", "", t)
                new = new.replace("（）", "").strip()
                new = re.sub(r"（；", "（", new)
                # 特殊：S7/S11/S12 需要保留说明
                new = new.replace(
                    "S7 各模型在训练集的 OOF 校准指标",
                    "S7 各模型在训练集的 OOF 校准指标（十箱分箱，口径见表注）",
                )
                new = new.replace(
                    "S11 谱系 marker 富集评分的基因清单",
                    "S11 谱系 marker 富集评分的基因清单（含相关与偏相关结果）",
                )
                new = new.replace(
                    "S5 单细胞样本×细胞类型计数（）",
                    "S5 单细胞样本×细胞类型计数（由 adata.obs 直接统计）",
                )
                new = new.replace("（；", "（").replace("；）", "）")
                if new != t:
                    set_text(el, new)
                    print("清洗:", t, "->", new)
            elif t.startswith("补充图 S1–S5 已置于正文相应位置"):
                set_text(
                    el, "补充表 S1–S12 的完整表格见随稿补充文件（Supplementary Tables）。"
                )
                print("末段已改写")
        i += 1

    for el in to_delete:
        if el.getparent() is not None:
            print("删除:", ptext(el)[:60])
            el.getparent().remove(el)

doc.save(path)
print("saved", path)
