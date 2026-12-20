# -*- coding: utf-8 -*-
"""按 Frontiers 350 词上限压缩摘要（中文稿压到约 620 字，对应英文约 360 词）。"""
from pathlib import Path
from docx import Document

T = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
doc = Document(str(T))

TEXT = {
"背景：": " 免疫检查点抑制剂（ICI）仅使不足 25% 的晚期尿路上皮癌患者获益。bulk 转录组耐药程序被广泛用作应答标志物，但其样本间变异由哪类细胞承载尚未被定量；若主要由细胞组成决定，以其为输入的样本级预测在机制上就不应期望产生稳健的判别力增量。",
"方法：": " 以 IMvigor210（n=298，应答率 22.8%）为训练队列，用临床、生物标志物与 11 项通路程序共 39 维特征构建 LightGBM 模型并做患者级嵌套交叉验证，以配对 bootstrap 与 BH 校正检验通路增量；对 8 条谱系评分做方差分解并检验组成校正残差；在 GSE176307 与 GSE328930 上用缺失模拟拆分 0 填充、缺失本身与队列差异。",
"结果：": " 通路程序未带来可检出的判别力增量：full 模型折外 AUC 0.755（95% CI 0.686–0.817），与 28 维临床+生物标志物模型的 0.764 相当（DeLong p=0.880）；仅通路程序 0.509，而单用 4 个检测标志物即 0.743。8 条谱系评分可解释 fibroblast_caf 程序分变异的 71.7%、内皮 51.3%、耐药程序分 57.2%，上皮单变量 ≤8.7%、髓系仅 18.7%；组成校正后残差增量 ΔAUC=−0.039（90% CI −0.080~0.003）。fibroblast_caf 在 31,886 个肿瘤上皮细胞中完全不富集（fold=0.033，p=1.000）。外部队列缺失 26/39 个特征：置 0 为 0.654、中位数填充 0.672，0 填充本身只值 0.02；共有特征模型外部 0.741，但训练集内 5 折交叉验证仅 0.504，提示签名不可跨队列迁移。",
"结论：": " 膀胱癌 ICI 耐药程序的样本间变异主要由基质成纤维细胞与内皮细胞含量决定，组成校正后的残差几乎不携带应答信息。程序分因此是细胞组成的读数而非肿瘤细胞状态的读数，这解释了它为何不带来判别力增量，也界定了 bulk 耐药标志物的解读边界。",
}

for label, body in TEXT.items():
    hits = [p for p in doc.paragraphs if p.text.startswith(label)]
    assert len(hits) == 1, label
    p = hits[0]
    p.runs[1].text = body
    for r in p.runs[2:]:
        r._element.getparent().remove(r._element)

doc.save(str(T))
n = sum(len(x.text) for x in doc.paragraphs if x.text.startswith(tuple(TEXT)))
print("abstract chars:", n)
