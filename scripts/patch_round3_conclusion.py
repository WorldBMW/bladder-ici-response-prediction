# -*- coding: utf-8 -*-
"""Round-3 patch: separate Results (evidence) from Conclusions (judgement).

1) 摘要"结论"段改为判断式、去数字
2) 摘要"结果"段删除两句结论性判断
3) 正文第 5 节由 6 段复述式改写为 4 段判断式
对 md 与 docx 同时生效（docx 就地改段落，不重建文件）。
"""
import sys
from docx import Document

MD = r"G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md"
DOCX = r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx"

# ---------- 新文本 ----------
ABS_CONC_NEW = (
    "在 IMvigor210 的患者级交叉验证中，膀胱癌 ICI 应答的可判别性主要来自临床字段与 TMB，"
    "加入转录组通路程序未带来可检出的增量，因此本文将多模态定位为可解释性与机制信息的扩展，而非性能提升手段。"
    "外部队列因关键临床与生物标志物字段缺失，模型性能不具可评估性，其真实泛化能力仍待数据完整的大队列表验证；"
    "髓系相关的耐药信号提供了方向性机制线索，尚不足以支持因果或治疗靶点结论。"
    "本文的可复用贡献是这套可审计的评估与偏差归因流程，而非一个新的临床预测器。"
)

ABS_RES_OLD_1 = "，故本文不主张多模态拼接带来性能增益。"
ABS_RES_NEW_1 = "。"

ABS_RES_OLD_2 = "（DeLong p=0.880），提示通路程序主要提供可解释性与机制信息而非性能增量。"
ABS_RES_NEW_2 = "（DeLong p=0.880）。"

C1 = (
    "本研究能给出的结论有三条，边界同样明确。第一，在 IMvigor210 的患者级交叉验证中，"
    "膀胱癌 ICI 应答的可判别性主要由临床字段与 TMB 承载：按简约性原则并列报告的 clinical+biomarkers"
    "（AUC 0.764、HL p=0.192）在判别力与校准上均不劣于 39 维全模型（AUC 0.755、HL p=0.040），"
    "因此多模态拼接在本数据中不构成性能优势，转录组通路程序的作用是可解释性与机制信息，而非判别力增量。"
)
C2 = (
    "第二，外部泛化在本研究条件下不可评估。公开队列缺失 26/39 个临床与生物标志物特征，"
    "full 模型在这些队列上得到的偏低 AUC 是 0 填充伪影而不是性能估计；仅用共有转录组特征得到的较高数值，"
    "又伴随训练集内近乎无判别力（OOF AUC 0.509）以及小样本与批次结构混杂，同样不能读作迁移成功。"
    "因此本文不对模型的真实外部性能作任何方向性判断，只把“字段缺失导致 AUC 不可解读”这一归因过程本身作为方法学产出。"
)
C3 = (
    "第三，机制与形态学分支只提供方向性线索。耐药程序的髓系信号在巨噬细胞中稳定富集、并可在肿瘤上皮中被排除，"
    "但 SPP1+ 巨噬细胞与平滑肌的富集主要来自单个配对癌旁样本，Visium 分辨率下亦未确证空间排斥；"
    "形态学嵌入在非 ICI 治疗的 TCGA-BLCA 生存终点上显示增量，但其主成分系同队列数据驱动筛选且缺乏独立验证。"
    "两者均不足以支持“耐药程序”或“形态学表型”具备因果地位或临床效用。"
)
C4 = (
    "综上，本文的实际贡献是一个可复现、可审计的评估与归因流程：它把“多模态是否更好”“外部为何失灵”"
    "变成可以用代码、随机种子与指标文件复核的问题，而不是提出一个新的临床预测器。"
    "要回答模型是否真正可用，仍需具备完整临床与测序字段、终点定义统一的前瞻性大队列；"
    "在此之前，任何关于性能增益或靶点价值的表述都应停留在本文划定的边界之内。"
)
NEW_SECTION = [C1, C2, C3, C4]

# 旧第 5 节 6 段（md 原文）
OLD_SECTION_HEAD = [
    "本研究整合临床、生物标志物、转录组耐药程序与 H&E 形态学特征",
    "模型在训练队列内显示判别力（OOF AUC 0.755）",
    "外部评估方面，full 模型在 GSE176307 与 GSE328930",
    "病理形态学模态在非 ICI 治疗的 TCGA-BLCA 生存终点上",
    "单细胞证据表明，耐药程序的髓系信号在巨噬细胞中呈表达富集",
    "综上，本研究为膀胱癌 ICI 应答的多模态建模与外部偏差归因",
]


def patch_md():
    with open(MD, "r", encoding="utf-8") as f:
        text = f.read()

    # 摘要结论段
    lines = text.split("\n")
    hit = None
    for i, ln in enumerate(lines):
        if ln.startswith("**结论：** 本研究构建了一个可复现的膀胱癌 ICI 应答多模态建模框架"):
            hit = i
            break
    assert hit is not None, "摘要结论段未命中"
    lines[hit] = "**结论：** " + ABS_CONC_NEW
    text = "\n".join(lines)

    # 摘要结果段两处
    assert ABS_RES_OLD_1 in text, "结果段判断句 1 未命中"
    assert ABS_RES_OLD_2 in text, "结果段判断句 2 未命中"
    text = text.replace(ABS_RES_OLD_1, ABS_RES_NEW_1).replace(ABS_RES_OLD_2, ABS_RES_NEW_2)

    # 第 5 节：定位 6 段
    lines = text.split("\n")
    idx = [i for i, ln in enumerate(lines) if any(ln.startswith(h) for h in OLD_SECTION_HEAD)]
    # 过滤：摘要里可能也有相似句，只取 "## 5. 结论" 之后的
    start5 = next(i for i, ln in enumerate(lines) if ln.strip() == "## 5. 结论")
    idx = [i for i in idx if i > start5]
    assert len(idx) == 6, f"第5节段落命中数异常: {len(idx)}"

    # 保证是连续段落（中间只有空行）
    keep_first = idx[0]
    new_lines = []
    for k, ln in enumerate(lines):
        if k < keep_first:
            new_lines.append(ln)
        elif k == keep_first:
            new_lines.extend([NEW_SECTION[0], "", NEW_SECTION[1], "", NEW_SECTION[2], "", NEW_SECTION[3]])
        elif k in idx[1:]:
            continue
        elif k > idx[-1]:
            new_lines.append(ln)
    # 去掉因删除段落产生的多余空行
    text = "\n".join(new_lines)
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")

    with open(MD, "w", encoding="utf-8") as f:
        f.write(text)
    print("MD patched")


def _set_para(par, new, keep_bold_prefix=False):
    if not par.runs:
        par.add_run(new)
        return
    if keep_bold_prefix and par.runs[0].bold:
        par.runs[0].text = par.runs[0].text  # 保留“结论：”
        if len(par.runs) > 1:
            par.runs[1].text = " " + new
            for r in par.runs[2:]:
                r.text = ""
        else:
            par.add_run(" " + new)
        return
    par.runs[0].text = new
    for r in par.runs[1:]:
        r.text = ""


def patch_docx():
    d = Document(DOCX)
    paras = d.paragraphs

    # 1) 摘要结论段
    n = 0
    for par in paras:
        if par.text.startswith("结论：") and "本研究构建了一个可复现的膀胱癌" in par.text:
            _set_para(par, ABS_CONC_NEW, keep_bold_prefix=True)
            n += 1
    assert n == 1, f"摘要结论段命中 {n}"

    # 2) 摘要结果段
    n = 0
    for par in paras:
        if par.text.startswith("结果：") and "全模型在训练集 OOF AUC 为 0.755" in par.text:
            t = par.text.replace(ABS_RES_OLD_1, ABS_RES_NEW_1).replace(ABS_RES_OLD_2, ABS_RES_NEW_2)
            _set_para(par, t)
            n += 1
    assert n == 1, f"摘要结果段命中 {n}"

    # 3) 第 5 节
    targets = []
    for par in paras:
        if any(par.text.startswith(h) for h in OLD_SECTION_HEAD):
            targets.append(par)
    assert len(targets) == 6, f"第5节段落命中 {len(targets)}"

    for par, new in zip(targets[:4], NEW_SECTION):
        _set_para(par, new)
    for par in targets[4:]:
        par._element.getparent().remove(par._element)

    d.save(DOCX)
    print("DOCX patched")


if __name__ == "__main__":
    patch_md()
    patch_docx()
