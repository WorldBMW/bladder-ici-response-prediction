# -*- coding: utf-8 -*-
"""3.4 正文与图注去重：数字交由图注与表 5 承担，正文只留结论。"""
import sys
from pathlib import Path

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
F = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
doc = Document(str(F))


def sub_in(old, new, label=""):
    for p in doc.paragraphs:
        if old not in p.text:
            continue
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                print("OK-run ", label)
                return
        full = p.text.replace(old, new)
        for r in list(p.runs)[1:]:
            r._element.getparent().remove(r._element)
        p.runs[0].text = full
        print("OK-para", label)
        return
    print("MISS", label)


# 1 与图 3 图注重叠的百分比叙述 → 只留结论
sub_in("按 mean(|SHAP|) 加权，外部队列可得的 12 个特征仍承担模型总重要性的 63.4%，零填充的 26 个特征占 36.6%，其中 prior_bcg_Y（0.836）、metastasis_sites_LN Only（0.709）与 metastasis_sites_Liver（0.526）分别位列全模型第 3、6、10 位，这 3 个特征的重要性合计占总量的 18.6%。",
       "按 mean(|SHAP|) 加权，零填充的 26 个特征仍占模型总重要性的 36.6%，且 prior_bcg_Y、metastasis_sites_LN Only 与 metastasis_sites_Liver "
       "分别位列全模型第 3、6、10 位、合计占 18.6%——缺失的并非无足轻重的特征，这正是 0 填充会系统性扭曲外部 AUC 的原因（逐项数值与分组见图 3）。",
       "3.4 图3去重")

# 2 与表 5 重叠的数字 → 只讲差异来源
sub_in("在 GSE176307 中，该模型 AUC 为 0.741（95% CI 0.612–0.857），AUPRC 0.349；其与 0 填充条件下 0.462 的差异，主要反映是否把 26 个无信息特征塞进模型，而非模型信号本身的强弱（表 5）。采用 pyComBat 批次校正后，full_model AUC 提升至 0.622（CI 0.474–0.760），common-feature+ComBat 同样为 0.741，提示批次校正可部分缓解但无法根本消除 0 填充带来的信息损失。",
       "该模型在 GSE176307 的 AUC 升至 0.741（95% CI 0.612–0.857），四种策略的完整数值见表 5。0.462 与 0.741 之间的差距，反映的是是否把 26 个无信息特征塞进模型，而非模型信号本身的强弱；经 pyComBat 批次校正后 full_model 升至 0.622、common-feature+ComBat 仍为 0.741，提示批次校正可部分缓解、但无法根本消除 0 填充造成的信息损失。",
       "3.4 表5去重")

doc.save(str(F))
print("saved")
