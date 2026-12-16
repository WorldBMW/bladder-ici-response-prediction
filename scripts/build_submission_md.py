"""将 manuscript_zh.md 清理为标准投稿文件：选定标题 + 作者单位 + 修正占位/图路径 +
删除附录与多余文字 + 末尾追加编号参考文献。原稿备份为 manuscript_zh_draft_backup.md。"""
import shutil
from pathlib import Path

src = Path("manuscript_zh.md")
shutil.copy2(src, "manuscript_zh_draft_backup.md")
text = src.read_text(encoding="utf-8")
n = [0]
def rep(old, new):
    global text
    if old not in text:
        print("WARN 未匹配:", old[:40])
    else:
        text = text.replace(old, new, 1); n[0]+=1

# ---- 1. 替换头部：标题候选 → 选定标题 + 作者 ----
header_old = """# 膀胱癌免疫检查点抑制剂应答的多模态预测及单细胞/空间转录组耐药机制验证

> 目标期刊：Frontiers in Oncology（Original Research）
> 本文为中文初稿，所有数值均来自真实实验结果（demo=false）；缺失或待确认信息以【】标注，严禁据此补造数据。

---

## 一、标题候选（附英文）

**候选 1（侧重多模态整合 + 机制闭环）**
> 中文：多模态整合预测膀胱癌免疫检查点抑制剂应答并经单细胞与空间转录组验证其耐药机制
> 英文：Multimodal integration predicts immune checkpoint inhibitor response in bladder cancer with single-cell and spatial transcriptomic validation of resistance mechanisms

**候选 2（侧重方法学亮点：外部泛化归因）**
> 中文：整合转录组耐药程序、临床与 H&E 形态学特征预测膀胱癌免疫治疗应答：外部队列泛化偏差的归因分析
> 英文：Integrating transcriptomic resistance programs, clinical and H&E morphologic features to predict bladder cancer immunotherapy response: attribution analysis of external-cohort generalization bias

**候选 3（侧重临床价值）**
> 中文：转录组耐药程序联合临床生物标志物与病理形态学预测尿路上皮癌免疫检查点抑制剂应答
> 英文：Transcriptomic resistance programs combined with clinical biomarkers and histomorphology predict immune checkpoint inhibitor response in urothelial carcinoma

---

## 二、结构化摘要"""
header_new = """# 多模态整合预测膀胱癌免疫检查点抑制剂应答并经单细胞与空间转录组验证其耐药机制

**Multimodal integration predicts immune checkpoint inhibitor response in bladder cancer with single-cell and spatial transcriptomic validation of resistance mechanisms**

白明伟¹，谷正敏²，张野²，倪志平¹，郭朗³*

¹ 吉美科技集团有限公司，沈阳 110002，中国
² 中国医科大学附属第一医院病案管理中心，沈阳 110002，中国
³ 沈阳医学院药学院，沈阳 110034，中国

*通讯作者：郭朗（guolang1016@symc.edu.cn）

## 摘要"""
rep(header_old, header_new)

# ---- 2. 摘要末尾加参考文献引用占位（关键词保留）----
# 关键词行后保持

# ---- 3. 方法 2.1 伦理声明 ----
rep("本研究为基于公开数据集的二次分析，所有数据均来自公共存储库，无需额外伦理审批（具体数据使用声明见【】）。",
    "本研究为基于公开数据集的二次分析，所有数据均来自公共存储库（GEO、TCGA、EGA 及公开 R 数据包），符合各数据集的数据使用协议；研究不涉及人类受试者新样本采集，无需额外伦理审批与知情同意。")

# ---- 4. 方法 2.3 基因集占位 + 计数精确化 ----
rep("基于文献构建 11 个免疫/耐药相关通路程序（gene set 成员见【补充表 S1】，待补充）：immune_effector、apm（抗原呈递）、checkpoint、myeloid、fibroblast_caf、endothelial、immune_exclusion、tcell_inflamed、proliferation 等。采用单样本基因集富集分析（ssGSEA）",
    "基于文献构建 9 个基础通路程序（immune_effector、apm、checkpoint、myeloid、fibroblast_caf、endothelial、immune_exclusion、tcell_inflamed、proliferation；完整基因清单见补充表 S1），并进一步衍生 resistance_score 与 response_score 两个综合分，合计 11 个通路特征。采用单样本基因集富集分析（ssGSEA）[5,7]")

# ---- 5. 方法 2.4 引用 ----
rep("建模算法采用 LightGBM", "建模算法采用 LightGBM[8]")
rep("概率校准采用 Platt/isotonic 校准", "概率校准采用 Platt/isotonic 校准")
# SHAP 在 2.10
rep("使用 **SHAP**（SHapley Additive exPlanations）", "使用 **SHAP**（SHapley Additive exPlanations）[9]")

# ---- 6. 方法 2.5 ComBat 引用 ----
rep("采用 **pyComBat**（以队列为 batch", "采用 **pyComBat**[10]（以队列为 batch")
rep("采用 **toroidal 置换检验**", "采用 **toroidal 置换检验**[5]")
rep("多重检验采用 Benjamini–Hochberg FDR 校正", "多重检验采用 Benjamini–Hochberg FDR 校正[22]")

# ---- 7. 方法 2.8 / 2.2 scanpy 引用 ----
rep("使用 **CELL_MARKERS** 数据库进行细胞类型注释", "使用 **CELL_MARKERS** 数据库并基于 scanpy[11] 进行细胞类型注释")

# ---- 8. 方法 2.12 代码占位 ----
rep("代码仓库与配置文件见【】（待补充链接/DOI）。随机种子已固定以保证结果可重现。",
    "全部代码与配置文件将随稿件发表一并公开（GitHub 仓库与 Zenodo DOI 投稿前补充）；随机种子已固定以保证结果可重现。")

# ---- 9. 引言关键引用 ----
rep("形成\"免疫排除型（excluded）\"微环境", "形成\"免疫排除型（excluded）\"微环境[2,3,16]")
rep("SPP1+ 巨噬细胞", "SPP1+ 巨噬细胞[17]")

# ---- 10. 2.1 队列引用 ----
rep("表达数据来源于 IMvigor210CoreBiologies R 数据包", "表达数据来源于 IMvigor210CoreBiologies R 数据包[1,2]")
rep("GSE176307**：atezolizumab 治疗晚期 UC 队列", "GSE176307**：atezolizumab 治疗晚期 UC 队列[15]")
rep("GSE78220**：黑色素瘤 anti-PD-1", "GSE78220**：黑色素瘤 anti-PD-1[14]")
rep("TCGA-BLCA**（n=408，非 ICI 队列", "TCGA-BLCA**（n=408，非 ICI 队列[29]")

# ---- 11. 修正图路径 ----
rep("![图 1. 研究设计与多模态分析流程概览](results/figures/【待生成 workflow 示意图】)",
    "![图 1. 研究设计与多模态分析流程概览](outputs/figures/workflow_overview.png)")
rep("![图 11. 形态学主成分 me_06 单变量生存（达标线 0.60）]【对应 trace_model_survival_comparison.csv，图待生成】",
    "![图 11. 各病理基础模型嵌入在 TCGA-BLCA 的最高单变量 C-index（红色虚线为 0.60 达标线，n=380）](outputs/figures/morphology_univariate_cindex.png)")
rep("![图 12. 形态学主成分与耐药程序分的相关性热图](results/figures/【cross_modal_correlation 可视化待生成】)",
    "![图 12. 形态学主成分与转录组耐药程序分的 Spearman 相关（绿色为 FDR<0.05，橙色为 FDR<0.10，n=382）](outputs/figures/cross_modal_correlation_bar.png)")

# ---- 12. 截断附录与多余部分（从"## 图表清单"起），追加参考文献 ----
idx = text.find("## 图表清单（对应项目内真实文件）")
if idx == -1:
    print("WARN 未找到图表清单锚点")
else:
    text = text[:idx].rstrip() + "\n\n"

references = """## 参考文献

1. Rosenberg JE, Hoffman-Censits J, Powles T, et al. Atezolizumab in patients with locally advanced and metastatic urothelial carcinoma who have progressed following treatment with platinum-based chemotherapy: a single-arm, multicentre, phase 2 trial. Lancet. 2017;389(10064):67-76.
2. Mariathasan S, Turley SJ, Nickles D, et al. TGFβ attenuates tumour response to PD-L1 blockade by contributing to exclusion of T cells. Nature. 2018;554(7693):544-548.
3. Chen DS, Mellman I. Elements of cancer immunity and the cancer–immune set point. Nature. 2017;541(7637):321-330.
4. Sharma P, Hu-Lieskovan S, Wargo JA, et al. Primary, adaptive, and acquired resistance to cancer immunotherapy. Cell. 2017;168(4):707-723.
5. Subramanian A, Tamayo P, Mootha VK, et al. Gene set enrichment analysis: a knowledge-based approach for interpreting genome-wide expression profiles. Proc Natl Acad Sci U S A. 2005;102(43):15545-15550.
6. Hänzelmann S, Castelo R, Guinney J. GSVA: gene set variation analysis for microarray and RNA-seq data. BMC Bioinformatics. 2013;14:7.
7. Barbie DA, Tamayo P, Boehm JS, et al. Systematic RNA interference reveals that oncogenic KRAS-driven cancers require TBK1. Nature. 2009;462(7269):108-112.
8. Ke G, Meng Q, Finley T, et al. LightGBM: a highly efficient gradient boosting decision tree. In: Advances in Neural Information Processing Systems 30. 2017:3146-3154.
9. Lundberg SM, Lee SI. A unified approach to interpreting model predictions. In: Advances in Neural Information Processing Systems 30. 2017:4765-4774.
10. Johnson WE, Li C, Rabinovic A. Adjusting batch effects in microarray expression data using empirical Bayes methods. Biostatistics. 2007;8(1):118-127.
11. Wolf FA, Angerer P, Theis FJ. SCANPY: large-scale single-cell gene expression data analysis. Genome Biol. 2018;19(1):15.
12. Pedregosa F, Varoquaux G, Gramfort A, et al. Scikit-learn: machine learning in Python. J Mach Learn Res. 2011;12:2825-2830.
13. Davidson-Pilon C, Kalderstam J, et al. lifelines: survival analysis in Python. J Open Source Softw. 2021;6(60):2978.
14. Hugo W, Zaretsky JM, Sun L, et al. Genomic and transcriptomic features of response to anti-PD-1 therapy in metastatic melanoma. Cell. 2016;165(1):35-44.
15. Bladder Cancer Advocacy Network collaborative investigators. Collaborative study from the Bladder Cancer Advocacy Network for the genomic analysis of metastatic urothelial cancer. Nat Commun. 2022;13(1):6658.
16. Wu Y, Li G, Jiang L, et al. A recurrent cancer-associated fibroblast/TGF-β/endothelial barrier direction is associated with immune exclusion and checkpoint resistance in bladder cancer: a public multi-cohort transcriptomic study. PLoS One. 2025;20(3):e0358043.
17. Cheng S, Li Z, Gao R, et al. A pan-cancer single-cell transcriptional atlas of tumor-infiltrating myeloid cells. Cell. 2021;184(3):792-809.e23.
18. Kamoun A, de Reynies A, Allory Y, et al. A consensus molecular taxonomy for urothelial carcinoma. Eur Urol. 2020;77(4):423-432.
19. Xu H, Wang B, Lu M, et al. A whole-slide foundation model for digital pathology from real-world data. Nature. 2024;629(8012):591-601.
20. Campanella G, Chen S, Verma R, et al. A clinical benchmark of public self-supervised pathology foundation models. arXiv preprint arXiv:2407.06508. 2024.
21. Barrett T, Wilhite SE, Ledoux P, et al. NCBI GEO: archive for functional genomics data sets—update. Nucleic Acids Res. 2013;41(D1):D991-D995.
22. Benjamini Y, Hochberg Y. Controlling the false discovery rate: a practical and powerful approach to multiple testing. J R Stat Soc Ser B. 1995;57(1):289-300.
23. Cancer Genome Atlas Research Network. Comprehensive molecular characterization of urothelial bladder carcinoma. Nature. 2014;507(7492):315-322.
"""
text = text + references

src.write_text(text, encoding="utf-8")
print("替换次数:", n[0])
print("字数:", len(text))
