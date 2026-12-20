# -*- coding: utf-8 -*-
"""同步表 4 的正文、表题与表注（加 CI 与样本量口径）。"""
import sys
from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
DOC = r"papers\manuscript_zh.docx"
doc = Document(DOC)

BODY = (
    "与已发表 ICI 应答预测方法的同队列对比。 在同一批 IMvigor210 可评估样本与相同应答标签上，"
    "将本模型与已发表的 ICI 应答预测指标做对比（表 4）。四个基于转录组的方法（full_model、TIDE-exclusion、"
    "IMPRES、Teff）在全部 298 例上计算、样本完全对齐；两个单标志物受原始字段缺失限制，TMB 覆盖 234 例、"
    "PD-L1 IC 覆盖 297 例。full_model 的 OOF AUC 为 0.755（95% CI 0.686–0.817），数值上略高于其余对比方法，"
    "但与最强单指标 TMB（AUC 0.728，95% CI 0.651–0.803）的差距仅 0.027，两者的置信区间大幅重叠，"
    "故本研究不声称在统计显著性上优于这些方法：单生物标志物中 TMB 最强，PD-L1 IC 为 0.618（0.544–0.688）；"
    "转录组层面，TIDE 发表的免疫排斥签名（TIDE-exclusion，ssGSEA；(32)）AUC=0.530（0.451–0.603），"
    "IMvigor210 衍生的 T-effector（Teff）签名(3)为 0.495（0.437–0.548），IMPRES 15 基因对签名(33)为 0.501"
    "（0.419–0.577）。需说明四点：① 四个转录组方法在相同 298 例与相同标签上计算，单标志物在各自可用样本内"
    "与同一应答标签对齐，均不涉及样本选择差异；② IMPRES 按已发表的 15 基因对规则（基因表达比值的均值）在 log2 "
    "标准化表达空间计算，以消除基因长度与文库大小差异对排序的影响；表 4 另给出了在线性原始表达空间计算的 IMPRES"
    "（AUC 0.434、AP 0.211）作为预处理敏感性的稳健性对照；③ 在 22.8% 的不平衡应答率下，平均精度（AP）比 AUC "
    "更具信息量，而 TMB 的 AP=0.526 略高于 full_model 的 AP=0.509——提示 TMB 是本队列中区分应答最强的单一指标，"
    "本模型的优势主要体现在 AUC（综合判别力）而非 AP；④ 本研究模型为训练队列上的 OOF 估计，而对比方法为未在该"
    "队列训练的固定签名/单指标，二者并非完全对等——更严格的对比应在具备完整临床特征的外部队列进行，但受限于"
    "公开外部队列的特征缺失（见 3.4），目前仅能在 IMvigor210 内部完成此对比。结合表 3：临床+生物标志物块"
    "（AUC 0.764）是训练集内判别力最强的组合，加入通路程序（full_model，AUC 0.755）并未显著提升判别力"
    "（DeLong p=0.880），故本文将通路程序定位为可解释性与机制刻画模块（见 3.12 SHAP：checkpoint、"
    "immune_exclusion 进入特征重要性前列），而非性能驱动因素；性能提升主要由临床与生物标志物整合驱动。"
)

CAPTION = "表 4. 本模型与已发表 ICI 应答预测方法的同队列对比（IMvigor210；AUC/AP 均在相同应答标签上计算）"

NOTE = (
    "注：TIDE 官方总分需经其在线工具计算，此处对比的是其已发表的免疫排斥签名组分（CAF/M2/MDSC 基因集）；"
    "IMPRES 在 log2 标准化表达空间按基因表达比值的均值计算，另在原始线性表达空间计算 IMPRES"
    "（AUC 0.434、AP 0.211）作为预处理敏感性的稳健性对照。95% CI 由 1000 次病人级 bootstrap 重采样给出；"
    "full_model 的区间取自嵌套交叉验证框架（表 2）。TMB（n=234）与 PD-L1 IC（n=297）的样本量小于 298 "
    "系原始字段缺失所致，其 AUC 在各自可用样本上计算，未作填补。"
)


def replace_para(p, text):
    if not p.runs:
        p.add_run(text)
        return
    p.runs[0].text = text
    for r in p.runs[1:]:
        r._element.getparent().remove(r._element)


n = 0
for p in doc.paragraphs:
    t = p.text.strip()
    if t.startswith("与已发表 ICI 应答预测方法的同队列对比"):
        replace_para(p, BODY); n += 1; print("正文已更新")
    elif t.startswith("表 4."):
        replace_para(p, CAPTION); n += 1; print("表题已更新")
    elif t.startswith("注：TIDE 官方总分"):
        replace_para(p, NOTE); n += 1; print("表注已更新")

doc.save(DOC)
print("共修改", n, "段")
