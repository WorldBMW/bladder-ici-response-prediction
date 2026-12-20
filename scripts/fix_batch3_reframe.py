# -*- coding: utf-8 -*-
"""批 3：摘要与引言重构（负结果+机制定位主线）、2.4 换框架、3.4 压缩 DUTRENEO。"""
import shutil
import sys
from pathlib import Path

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
F = ROOT / "papers" / "manuscript_zh.docx"
shutil.copyfile(F, str(F) + ".bak_reframe")

doc = Document(str(F))
ps = doc.paragraphs


def set_labeled(label, body):
    """定位加粗标签段（如「背景：」），只替换其正文 run。"""
    for p in doc.paragraphs:
        if p.runs and p.text.strip().startswith(label):
            for r in list(p.runs)[1:]:
                r._element.getparent().remove(r._element)
            p.runs[0].text = label
            p.add_run(body)
            print("OK", label)
            return
    print("MISS", label)


def set_whole(anchor, prefix, body=None):
    """整段替换：anchor 定位；若 prefix 非空则保留加粗前缀 run。"""
    for p in doc.paragraphs:
        if p.text.strip().startswith(anchor):
            if body is None:
                body, prefix = prefix, ""
            for r in list(p.runs):
                r._element.getparent().remove(r._element)
            if prefix:
                from docx.shared import Pt
                rb = p.add_run(prefix)
                rb.bold = True
            p.add_run(body)
            print("OK", anchor[:18])
            return
    print("MISS", anchor[:18])


# ---------------- 摘要 ----------------
set_labeled("背景：",
            " 免疫检查点抑制剂（ICI）仅使不足 25% 的晚期尿路上皮癌患者获益。bulk 转录组导出的免疫与耐药通路程序"
            "被广泛用作应答预测标志物，但这些程序由哪类细胞表达、其样本间变异是否只反映细胞组成，尚未被直接检验。"
            "若信号主要不由肿瘤细胞承载，则以其为输入的样本级预测在机制上就不应期望产生稳健的判别力增量——"
            "这一判断决定了 bulk 耐药标志物能被解读到什么边界。")
set_labeled("方法：",
            " 以 IMvigor210（n=298，应答率 22.8%）为训练队列，整合临床、生物标志物与 11 项通路程序共 39 维特征"
            "构建 LightGBM 模型，患者级嵌套交叉验证，并用配对 DeLong、NRI 与 IDI 判定通路程序是否带来增量；"
            "在 GSE176307、GSE328930 与黑色素瘤队列 GSE78220 上检验外部迁移，并把外部偏差拆解为字段缺失与"
            "信号不迁移两类来源；随后以 GSE135337 单细胞定位信号来源并在 GSE169379、GSE222315 重复，"
            "辅以 GSE171351 空间转录组与 bulk 谱系 marker 评分。")
set_labeled("结果：",
            " 通路程序未带来可检出的判别力增量：full 模型折外 AUC 0.755（95% CI 0.686–0.817），与 28 维"
            "临床+生物标志物模型的 0.764 相当（DeLong p=0.880），而后者校准更好（Hosmer–Lemeshow p=0.192 vs "
            "0.040）；仅用通路程序建模 OOF AUC 0.509。信号来源上，myeloid 程序在巨噬细胞富集（fold=13.5，p=0.006），"
            "fibroblast_caf 在 31,886 个肿瘤上皮细胞中不富集（fold=0.033，p=1.000），5 条判据在 3 个单细胞队列"
            "方向一致；bulk 层面耐药程序分与 CAF、髓系评分正相关（ρ=0.69、0.48），与上皮负相关（ρ=−0.23），"
            "控制上皮评分后仍成立，TCGA-BLCA 同向。外部队列缺失 26/39 个特征，full 模型 0.462 系 0 填充产物"
            "而非性能估计；形态学嵌入在非 ICI 队列 TCGA-BLCA 的探索性增量为 C-index 0.658→0.736。")
set_labeled("结论：",
            " 膀胱癌 ICI 耐药程序的信号主要由髓系与基质细胞承载，肿瘤上皮几乎不承载；样本间程序分差异更多反映"
            "细胞组成而非肿瘤细胞状态。这解释了通路程序为何不带来样本级判别力增量，也界定了 bulk 耐药标志物的"
            "解读边界：以其为输入的模型不应被期望提供超出临床与 TMB 的信息，机制解释须回到承载信号的细胞隔室。")

# ---------------- 引言末段 ----------------
set_whole("本研究构建一个整合临床、生物标志物、转录组耐药程序",
          "本研究因此不是再报告一个 ICI 应答模型，而是回答一个更基础的问题：bulk 转录组耐药程序为什么不能被当作"
          "肿瘤细胞状态的读数。做法分两步。第一步是证伪——以 IMvigor210 为训练队列，在患者级嵌套交叉验证下用"
          "配对 DeLong、NRI 与 IDI 判定 11 项通路程序是否在临床与生物标志物之外带来判别力增量；第二步是解释——"
          "若确无增量，则以 GSE135337 与 GSE171351 为载体，用非循环检验（程序分—应答直接关联、单细胞基质细胞定位、"
          "肿瘤上皮阴性对照）确定该信号由哪类细胞承载。两步之间还插入一个方法学环节：以 GSE176307 与 GSE328930 为例，"
          "量化公开 ICI 队列的字段缺失如何系统性地制造外部 AUC 假象，使“外部验证失败”这一常见报告不被误读为"
          "模型信号失效。病理基础模型形态学嵌入的增量分析作为探索性补充，列于补充表 S13。")

# ---------------- 2.4 ----------------
set_whole("外部队列。 ",
          "外部队列与本节的设计意图。 ",
          "内部验证完成后，在两个同癌种外部队列上考察迁移，并以一个跨癌种队列作对照，构成与数据来源见表 1 及其表注："
          "GSE176307（atezolizumab；n=87，16 例应答）与 GSE328930（DUTRENEO，新辅助 durvalumab + tremelimumab；"
          "n=63，33 例应答）为膀胱癌 ICI 队列；GSE78220（pembrolizumab；n=27）为黑色素瘤队列，仅用于考察模型"
          "跨癌种套用的可行性。PCD4989g 与 IMmotion150 的原始数据处于 EGA 受控访问、本研究未获授权，故未纳入"
          "（见 4.5 第 1 条）。须先明确本节的定位：它不是报告 full 模型外部性能的高低，而是量化一个独立于本模型的问题——"
          "公开 ICI 队列的临床与生物标志物字段普遍不完整，含这些字段的模型一旦直接套用，缺失值的机械填充就会制造出"
          "与真实性能无关的外部 AUC。本节因此读出的是字段完整度如何塑造外部评估结果，而非模型能否泛化。")

for p in doc.paragraphs:
    if p.text.strip().startswith("批次校正与归因设计。"):
        for r in p.runs:
            if r.text.endswith("四者的 AUC 差异即给出两种偏差来源的相对贡献。"):
                r.text = r.text.replace(
                    "四者的 AUC 差异即给出两种偏差来源的相对贡献。",
                    "四者的 AUC 差异即给出两种偏差来源的相对贡献。需要强调，0 填充条件下的 AUC 在本节"
                    "只作伪影参照，不作性能估计，也不作为泛化能力的下界。")
        print("OK 2.4 归因句")

# ---------------- 3.4 ----------------
set_whole("在外部应答验证队列中，full_model 的 AUC 明显低于训练集",
          "在外部应答验证队列中，full_model 的直接套用 AUC 低于训练集：GSE176307 AUC = 0.462"
          "（95% CI 0.300–0.632，CI 跨越 0.5）。须先明确这一数值的性质：它不是 full_model 外部性能的估计，"
          "而是把含临床/生物标志物的模型直接套用于字段不完整队列这一操作本身的产物。在 GSE176307 中，"
          "39 个特征里有 26 个因该队列未以机器可读形式报告而被以 0 填充；0 对 prior_BCG、ECOG、PD-L1 IC/TC 等"
          "变量并非中性取值，而是具有明确语义的类别或数值（无或零），故该条件下的 AUC 不具备可解释的性能含义。"
          "我们据此将 0.462 定位为不可评估条件下的伪影参考值，既不作性能下界，也不作泛化能力的证据。"
          "39 个特征在外部队列的覆盖度缺口见图 3。按 mean(|SHAP|) 加权，外部队列可得的 12 个特征仍承担"
          "模型总重要性的 63.4%，零填充的 26 个特征占 36.6%，其中 prior_bcg_Y（0.836）、"
          "metastasis_sites_LN Only（0.709）与 metastasis_sites_Liver（0.526）分别位列全模型第 3、6、10 位，"
          "这 3 个特征的重要性合计占总量的 18.6%。")

set_whole("在 GSE328930（DUTRENEO）中",
          "GSE328930（DUTRENEO）的应答终点为 pCR、与训练集 RECIST 1.1 的 CR/PR 不可直接比较，"
          "应答率（52.4%）亦远高于训练集（22.8%），其四种策略下的 AUC 仅作探索性参照，全部数值列于"
          "补充表 S14，表 5 不再列出该队列。")

doc.save(str(F))
print("saved")
d2 = Document(str(F))
for i in range(9, 14):
    print(i, "|", d2.paragraphs[i].text[:80])
