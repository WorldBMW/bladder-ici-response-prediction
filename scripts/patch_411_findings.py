# -*- coding: utf-8 -*-
"""4.1 主要发现：由“全文结果综述”改为三条判断 + 指向结果节。"""
import copy
import os
from docx import Document
from docx.text.paragraph import Paragraph

MD = r"G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md"
DOCX = r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx"

F1 = (
    "本研究的核心发现可以归为三条判断。第一，在 IMvigor210 的患者级交叉验证中，"
    "膀胱癌 ICI 应答的可判别性主要由临床字段与 TMB 承载：临床+生物标志物组合的判别力与 39 维全模型相当而校准更好，"
    "在此基础上加入转录组通路程序既未提高判别力、也未改善校准。因此本文将多模态定位为可解释性与机制信息的扩展，"
    "而非性能提升手段（具体数值与检验见 3.2、3.3）。"
)
F2 = (
    "第二，本文遇到的“外部验证失败”主要是数据条件问题，而不是模型信号问题。公开队列缺失关键的临床与生物标志物字段，"
    "full 模型在外部队列上的数值由 0 填充产生；仅使用跨队列共有转录组特征的模型虽然给出较高的点估计，"
    "但其在训练集内近乎没有判别力，且受小样本与批次结构影响。因此本研究的产出不是“外部队列 AUC 是多少”，"
    "而是把“不可评估”与“迁移失败”区分开来的评估方法（分析与数值见 3.4）。"
)
F3 = (
    "第三，机制与形态学层面的结果都只到方向性证据：耐药程序的信号可定位到髓系细胞、并可在肿瘤上皮中被排除，"
    "但 SPP1+ 巨噬细胞与平滑肌的富集受限于单个癌旁样本，空间分辨率也不足以确证排斥；"
    "形态学嵌入在非 ICI 队列的生存终点上显示增量，但其主成分系同队列数据驱动筛选。"
    "两者支持“值得在独立数据中进一步验证”，尚不支持“已确立的耐药机制或形态学表型”（见 3.7–3.10 与 4.5）。"
)
NEW = [F1, F2, F3]

OLD_HEAD = "本研究构建了一个整合临床、生物标志物、转录组耐药程序与 H&E 全切片形态学的多模态框架"
OLD_TAIL = "其临床效用仍属训练队列内的探索性推断（见 3.3）。"


def patch_md():
    with open(MD, "r", encoding="utf-8") as f:
        lines = f.read().split("\n")
    hit = [i for i, ln in enumerate(lines) if ln.startswith(OLD_HEAD)]
    assert len(hit) == 1, f"md 命中 {len(hit)}"
    i = hit[0]
    assert lines[i].endswith(OLD_TAIL), "md 段尾不匹配"
    lines[i:i + 1] = [NEW[0], "", NEW[1], "", NEW[2]]
    with open(MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("MD patched")


def _set(par, text):
    if not par.runs:
        par.add_run(text)
        return
    par.runs[0].text = text
    for r in par.runs[1:]:
        r.text = ""


def patch_docx():
    d = Document(DOCX)
    target = None
    for par in d.paragraphs:
        if par.text.startswith(OLD_HEAD):
            target = par
            break
    assert target is not None, "docx 未命中 4.1 段"
    _set(target, NEW[0])

    el = target._element
    els = []
    for _ in range(2):
        new_el = copy.deepcopy(el)
        el.addnext(new_el)
        els.append(new_el)
    # addnext 逆序插入：els[0] 紧跟 el，els[1] 紧跟 els[0]
    _set(Paragraph(els[0], target._parent), NEW[1])
    _set(Paragraph(els[1], target._parent), NEW[2])

    d.save(DOCX)
    print("DOCX patched")


def dump_canvas():
    out = os.path.join(os.environ["TEMP"], "canvas_patch")
    os.makedirs(out, exist_ok=True)
    for i, t in enumerate(NEW, 1):
        p = os.path.join(out, "d41_p%d.txt" % i)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(t)
        print("wrote", p, len(t))


if __name__ == "__main__":
    patch_md()
    patch_docx()
    dump_canvas()
