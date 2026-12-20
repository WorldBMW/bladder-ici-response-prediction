# -*- coding: utf-8 -*-
"""统一论调—论点—论据—结论：修正证据强度与论断强度不匹配的段落。"""
import sys
from pathlib import Path

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
SRC = Path(r"C:\Users\_bmw\AppData\Local\Doubao\User Data\Profile 1\DoubaoStorage\Aida\doubao-office\ai-edit\yTiCOOTIHFCbQ1LWI5j0TA7oXQW-1797688990026-z8degnac0ta.docx")
DST = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")

doc = Document(str(SRC))
paras = doc.paragraphs


def rewrite(startswith, old, new, note=""):
    """在指定段落内把 old 换成 new；优先 run 内替换，否则重建段落。"""
    cands = [p for p in paras if p.text.strip().startswith(startswith)]
    if not cands:
        print("MISS(锚点)", note or startswith[:20])
        return
    for p in cands:
        if old not in p.text:
            continue
        # run 内替换
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                print("OK-run ", note or startswith[:16])
                return
        # 跨 run：重建，保留首个 run 的格式作为前缀
        full = p.text.replace(old, new)
        first = p.runs[0].text if p.runs else ""
        keep_bold = first and full.startswith(first) and len(first) <= 8
        for r in list(p.runs)[1:]:
            r._element.getparent().remove(r._element)
        if keep_bold:
            p.runs[0].text = first
            p.add_run(full[len(first):])
        else:
            if p.runs:
                p.runs[0].text = full
            else:
                p.add_run(full)
        print("OK-para", note or startswith[:16])
        return
    print("MISS(原文)", note or startswith[:16])


# 1 摘要·方法：把“检验外部迁移”改为“评估可评估性”
rewrite("方法：", "在 GSE176307、GSE328930 与黑色素瘤队列 GSE78220 上检验外部迁移，并把外部偏差拆解为字段缺失与信号不迁移两类来源",
        "在 GSE176307、GSE328930 与黑色素瘤队列 GSE78220 上评估外部的可评估性——即字段缺失在多大程度上决定了外部 AUC，并把这一伪影与真实的信号不迁移区分开",
        "摘要-方法")

# 2 摘要·结果：区分阴性对照（稳健）与阳性定位（方向性）
rewrite("结果：", "信号来源上，myeloid 程序在巨噬细胞富集（fold=13.5，p=0.006），fibroblast_caf 在 31,886 个肿瘤上皮细胞中不富集（fold=0.033，p=1.000），5 条判据在 3 个单细胞队列方向一致",
        "信号来源上，稳健的一端是否定证据：fibroblast_caf 在 31,886 个肿瘤上皮细胞中完全不富集（fold=0.033，p=1.000），另两条屏障/免疫程序在肿瘤上皮亦不富集，3 个单细胞队列方向一致；阳性一端为 myeloid 程序在巨噬细胞中富集（fold=13.5，p=0.006），但该基因集本身由髓系标志基因构成，高 fold 部分属构造性结果，只作方向性证据",
        "摘要-结果")

# 3 摘要·结论：把“承载”改为可被证据支持的表述
rewrite("结论：", "膀胱癌 ICI 耐药程序的信号主要由髓系与基质细胞承载，肿瘤上皮几乎不承载；样本间程序分差异更多反映细胞组成而非肿瘤细胞状态。这解释了通路程序为何不带来样本级判别力增量",
        "膀胱癌 ICI 耐药程序在 bulk 转录组上的信号不来自肿瘤上皮，并随髓系与基质细胞含量升高；样本间程序分差异更多反映细胞组成而非肿瘤细胞状态。这解释了通路程序为何不带来可检出的样本级判别力增量（训练集内不能排除 ΔAUC≤0.02 的小幅增益）",
        "摘要-结论")

# 4 3.2 末句：删去“外部共有特征验证”这一与 3.4 冲突的价值定位
rewrite("这些结果说明，转录组通路程序在本队列内提供的互补信息有限",
        "其价值更多体现在机制可解释性与外部共有特征验证（见 3.4），而非训练集内的增量性能",
        "其作用限于机制层面的刻画：既不构成训练集内的增量性能，也不构成可用的外部验证手段（见 3.4）",
        "3.2-末句")

# 5 3.4 末：GSE328930 不作佐证
rewrite("需特别指出两点。", "GSE328930 上的接近随机表现（见下文）亦支持这一保守解读",
        "GSE328930 上的表现因终点不可比（见下文），不作佐证",
        "3.4-末")

# 6 3.5 整段：0.481 同为 0 填充产物
rewrite("为检验膀胱癌模型在跨癌种中的迁移能力",
        "为检验膀胱癌模型在跨癌种中的迁移能力，将 full_model 应用于黑色素瘤 anti-PD-1 队列 GSE78220（n=27），AUC = 0.481（95% CI 0.264–0.717），接近随机水平。这一结果如实提示：基于膀胱癌训练的模型跨癌种泛化能力较弱，符合预期——不同癌种的免疫微环境与耐药机制存在本质差异，模型不应直接跨癌种套用。该阴性结果同时强调了未来针对泛癌种 ICI 应答预测需进行癌种特异性训练或域自适应迁移的必要性。",
        "为检验膀胱癌模型在跨癌种中的表现，将 full_model 应用于黑色素瘤 anti-PD-1 队列 GSE78220（n=27），AUC = 0.481（95% CI 0.264–0.717）。该队列同样只提供表达数据，39 个特征中 26 个临床与生物标志物特征仍以 0 填充，故这一数值与 3.4 的 0.462 属同一性质：它是输入不完整条件下的产物，既不能读作跨癌种迁移能力的估计，也不能反过来证明膀胱癌训练的模型在黑色素瘤中无效。本节只如实报告数值以保持结果完整，不作方向性结论；跨癌种迁移能力须在具备完整临床与生物标志物字段的黑色素瘤 ICI 队列中判定。",
        "3.5")

# 7 3.6：C-index 0.53–0.55 不构成判别能力
rewrite("三个队列的 C-index",
        "三个队列的 C-index 均略高于 0.50（0.53–0.55），提示耐药程序分对总生存具有微弱的判别能力，但所有关联均未达到统计学显著",
        "三个队列的 C-index 仅高出随机水平 0.03–0.05（0.53–0.55），且所有关联均未达到统计学显著",
        "3.6")

# 8 3.10 SHAP：去除“发挥重要作用”的过度解读
rewrite("SHAP 分析显示，full_model 中最重要的 5 个特征",
        "immune_exclusion 进入 TOP5，且 endothelial、myeloid、apm 等耐药/免疫相关通路程序亦占据重要位置，说明微环境免疫排除与耐药信号在模型决策中发挥了重要作用，从可解释性层面呼应了单细胞与空间机制发现。",
        "immune_exclusion 进入 TOP5，endothelial、myeloid、apm 等程序亦居前列。须说明这与 3.2 的消融结果并不矛盾：这些程序与免疫及基质相关特征高度共线（见 4.5 第 3 条），其 mean(|SHAP|) 更可能反映与其他特征共享的信息，而非独立判别贡献——若为独立贡献，加入它们应提高判别力，而 3.2 显示并未如此。SHAP 结果因此用于说明模型决策依赖哪些信息维度，不作程序具备独立预测价值的证据。",
        "3.10")

# 9 4.3：SHAP 只解释输入，不构成因果
rewrite("SHAP 分析显示 checkpoint 与 immune_exclusion",
        "SHAP 分析显示 checkpoint 与 immune_exclusion 通路程序进入特征重要性 TOP5，结合单细胞细胞定位结果，提示模型的预测信号与“免疫检查点激活 + 髓系/基质屏障”的微环境表型相关",
        "SHAP 分析显示 checkpoint 与 immune_exclusion 通路程序进入特征重要性 TOP5。结合细胞定位结果，这可读作模型决策所依赖的信息维度与该微环境表型重叠；但这是对模型输入的解释，不构成该表型对 ICI 应答具因果作用的证据，也不改变 3.2 中通路程序未带来判别力增量的结论",
        "4.3")

# 10 4.4：0.741 不能作为“真实性能”
rewrite("本研究对领域的方法学提示是",
        "本研究通过对比 full_model（0 填充）与 common-feature 模型（无 0 填充）在 GSE176307 中的表现（0.462 vs 0.741），演示了这一偏差；",
        "本研究通过对比 full_model（0 填充）与 common-feature 模型（无 0 填充）在 GSE176307 中的表现（0.462 vs 0.741），演示了这一偏差的方向与量级；但须同时指出，0.741 本身同样不能读作真实外部性能（见 3.4），故这一对比能确认的只是“0 填充会压低 AUC”，并不能确认“去掉 0 填充即可获得有效的外部性能”；",
        "4.4")

# 11 2.7：判据编号化，避免“5 条”与后文六项混用
rewrite("外部复现。", "判据设为 5 条：fibroblast_caf、endothelial 与 immune_exclusion 在肿瘤上皮不富集（阴性），myeloid 在巨噬细胞与 SPP1+ 巨噬细胞富集（阳性）；主结论要求上述方向在 3 个数据集中一致。",
        "判据设为 5 条：① fibroblast_caf、② endothelial、③ immune_exclusion 在肿瘤上皮不富集（阴性对照），④ myeloid 在巨噬细胞、⑤ myeloid 在 SPP1+ 巨噬细胞富集（阳性）；主结论要求这 5 条方向在 3 个数据集中一致。",
        "2.7-判据")

# 12 3.7：Monocyte 不属 5 条判据
rewrite("跨数据集复现（GSE169379、GSE222315）。",
        "Monocyte 在三个数据集中均未独立成簇，myeloid@Monocyte 这一条判据无法检验",
        "此外，单核细胞在三个数据集中均未独立成簇，myeloid 程序在单核细胞上的表现无法单独检验，故不纳入上述 5 条判据",
        "3.7-判据")

# 13 4.1 第一条：把阴性证据前置，阳性定位降为方向性
rewrite("本研究的核心判断是信号来源与判别力来源的分离",
        "第一，膀胱癌 ICI 耐药程序在 bulk 转录组上的信号主要由髓系与基质细胞承载：myeloid 程序在巨噬细胞中富集（fold=13.5，p=0.006），而 fibroblast_caf 在 31,886 个肿瘤上皮细胞中不富集（fold=0.033，p=1.000）。这一格局在另两个独立单细胞队列（GSE169379 的 37,531 个肿瘤上皮细胞、GSE222315 的 29,598 个）中方向一致，5 条可检验判据 3/3 通过。这意味着样本层面的通路程序分首先是一个细胞组成的读数，而非肿瘤细胞状态的读数（见 3.7）。",
        "第一，可以稳健确立的是信号不来自肿瘤上皮：fibroblast_caf 在 31,886 个肿瘤上皮细胞中完全不富集（fold=0.033，p=1.000），endothelial 与 immune_exclusion 在肿瘤上皮同样不富集，这一阴性格局在另两个独立单细胞队列（GSE169379 的 37,531 个肿瘤上皮细胞、GSE222315 的 29,598 个）中同向。阳性一端，myeloid 程序在巨噬细胞中富集（fold=13.5，p=0.006），但该基因集本身即由 SPP1/CD163/MSR1/CD68/CSF1R 等髓系标志基因构成，高 fold 在很大程度上是构造性结果，故只作方向性证据；bulk 层面耐药程序分与髓系、CAF 评分同升（ρ=0.48、0.69）且在控制上皮评分后仍成立，为这一方向提供了独立于单细胞的旁证。合起来，样本层面的通路程序分首先是一个细胞组成的读数，而非肿瘤细胞状态的读数（见 3.7）。",
        "4.1-第一")

# 14 结论首句 + 判据表述
rewrite("在 bulk 转录组层面，膀胱癌 ICI 耐药程序的信号主要由髓系与基质细胞承载",
        "在 bulk 转录组层面，膀胱癌 ICI 耐药程序的信号主要由髓系与基质细胞承载，肿瘤上皮几乎不承载：myeloid 程序富集于巨噬细胞（fold=13.5，p=0.006），而 fibroblast_caf 在 31,886 个肿瘤上皮细胞中不富集（fold=0.033，p=1.000）；该格局在另两个独立单细胞队列中方向一致，5 条可检验判据在三个数据集中 3/3 同向。",
        "在 bulk 转录组层面，膀胱癌 ICI 耐药程序的信号不来自肿瘤上皮：fibroblast_caf 等屏障程序在 31,886 个肿瘤上皮细胞中完全不富集（fold=0.033，p=1.000），该阴性对照在三个单细胞队列中同向；信号随髓系与基质细胞含量升高（myeloid 在巨噬细胞 fold=13.5，p=0.006；bulk 层面 ρ=0.48），后者受基因集构造与单个癌旁样本限制，属方向性证据。",
        "结论-首句")

doc.save(str(DST))
print("saved", DST)
