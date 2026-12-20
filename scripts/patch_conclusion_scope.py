# -*- coding: utf-8 -*-
"""修正结论的证据域：内部增量结论与外部分析缺失解耦，并补检验效能边界"""
import json
import sys
from pathlib import Path

from docx import Document

DOCX = Path(sys.argv[1])
doc = Document(DOCX)

ABS_BODY = (
    "在字段完整的训练队列内，膀胱癌 ICI 应答的可判别性主要由临床字段与 TMB 承载，加入转录组通路程序未带来可检出的判别力增量；"
    "外部队列因 26/39 个特征缺失而不具可评估性，该缺失只影响泛化判断，不改变训练集内的增量结论。"
    "本文提供的是一套可复现、可审计的评估与偏差归因流程，而非新的临床预测器。"
)

P1_OLD = "在 IMvigor210 的患者级交叉验证中，膀胱癌 ICI 应答的可判别性主要由临床字段与 TMB 承载：28 维的 clinical+biomarkers 模型（AUC 0.764、HL p=0.192）在判别力与校准上均不劣于 39 维全模型（AUC 0.755、HL p=0.040）。多模态拼接在本数据中因此不构成性能优势，转录组通路程序提供的是可解释性与机制信息，而非判别力增量。"
P1_NEW = "在 IMvigor210 的患者级交叉验证中（39 维特征完整、无 0 填充），膀胱癌 ICI 应答的可判别性主要由临床字段与 TMB 承载：28 维的 clinical+biomarkers 模型（AUC 0.764、HL p=0.192）在判别力与校准上均不劣于 39 维全模型（AUC 0.755、HL p=0.040）。多模态拼接在本数据中因此不构成性能优势，转录组通路程序提供的是可解释性与机制信息，而非判别力增量。该结论的证据只来自训练队列内部的配对比较，与外部队列的字段缺失无关；在 298 例、68 个事件的样本量下，检验效能仅足以排除较大的增量，不能排除 ΔAUC 约 0.02 及以下的小幅增益。"

P2_OLD = "full 模型的外部性能在本研究条件下不具可评估性。公开队列缺失 26/39 个临床与生物标志物特征，该模型在这些队列上偏低的 AUC 出自 0 填充，而非模型性能；仅用共有转录组特征得到的较高数值，又伴随训练集内近乎无判别力（OOF AUC 0.509）、样本量小与批次结构混杂，同样不能读作迁移成功。本文因此不对真实外部性能作方向性判断，而把“字段缺失使 AUC 不可解读”这一归因过程本身作为方法学产出。"
P2_NEW = "full 模型的外部性能在本研究条件下不具可评估性，这一判断只涉及泛化能力，不改变上一段的内部增量结论。公开队列缺失 26/39 个临床与生物标志物特征，该模型在这些队列上偏低的 AUC 出自 0 填充，而非模型性能；仅用共有转录组特征得到的较高数值，又伴随训练集内近乎无判别力（OOF AUC 0.509）、样本量小与批次结构混杂，同样不能读作迁移成功。即便外部队列字段完整，外部 AUC 也不能替代同队列内的配对消融来判断多模态是否有增量；本文因此不对真实外部性能作方向性判断，而把“字段缺失使 AUC 不可解读”这一归因过程本身作为方法学产出。"

done = {"abs": 0, "p1": 0, "p2": 0}

for p in doc.paragraphs:
    t = p.text.strip()
    if t.startswith("结论：") and "可判别性主要来自临床字段与 TMB" in t:
        assert len(p.runs) >= 2, len(p.runs)
        p.runs[0].text = "结论："
        p.runs[1].text = " " + ABS_BODY
        for r in p.runs[2:]:
            r.text = ""
        done["abs"] += 1
    elif P1_OLD in p.text:
        assert len(p.runs) == 1, len(p.runs)
        p.runs[0].text = P1_NEW
        done["p1"] += 1
    elif P2_OLD in p.text:
        assert len(p.runs) == 1, len(p.runs)
        p.runs[0].text = P2_NEW
        done["p2"] += 1

assert all(v == 1 for v in done.values()), done
doc.save(DOCX)

chk = Document(DOCX)
print(json.dumps({
    "done": done,
    "abs_len": len([p for p in chk.paragraphs if p.text.startswith("结论：")][0].text),
    "p1_has_power": any("检验效能仅足以排除较大的增量" in p.text for p in chk.paragraphs),
    "p2_has_decouple": any("不改变上一段的内部增量结论" in p.text for p in chk.paragraphs),
}, ensure_ascii=False, indent=1))
