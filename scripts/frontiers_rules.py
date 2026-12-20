# -*- coding: utf-8 -*-
"""Frontiers in Oncology 格式化的共享规则（md 与 docx 两侧共用）"""
import re

# ---------- 1. 摘要（背景 / 方法 / 结果 / 结论）----------
NEW_ABSTRACT = {
    "背景": "免疫检查点抑制剂（ICI）仅使不足 25% 的晚期尿路上皮癌患者获益，单一生物标志物预测效能有限，且缺乏跨队列可复现的多模态评估。",
    "方法": "以 IMvigor210（n=298，应答率 22.8%）为训练队列，整合 21 项临床、7 项生物标志物与 11 项通路程序共 39 维特征构建 LightGBM 模型，采用患者级嵌套交叉验证与 1000 次 Bootstrap 估计不确定性；在 GSE176307、GSE328930 与 GSE78220 上做外部验证并归因泛化偏差，再以 TCGA-BLCA 形态学嵌入、GSE135337 单细胞与 GSE171351 空间转录组刻画机制。",
    "结果": "训练集折外 AUC 0.755（95% CI 0.686–0.817）。临床+生物标志物（28 维）判别力相当（0.764）而校准更好（Hosmer–Lemeshow p=0.192 vs 0.040），加入通路程序未提升判别力（DeLong p=0.880）；生物标志物相对临床单模态的增量为 ΔAUC +0.135（p=0.048）。外部队列缺失 26/39 个特征，full 模型所得 0.462 为 0 填充产物；仅用共有通路特征的 0.741 伴随训练集内 0.509 的判别力，故外部性能不具可评估性。形态学嵌入使 TCGA-BLCA 临床模型 C-index 由 0.658 升至 0.736（Δ+0.078，p<0.001）。单细胞显示髓系程序在巨噬细胞富集（fold=13.5），而 fibroblast_caf 在肿瘤上皮不富集（fold=0.033，p=1.000）；空间邻域检验未检出显著隔离。",
    "结论": "膀胱癌 ICI 应答的可判别性主要来自临床字段与 TMB，多模态拼接未带来可检出增益；公开队列的字段缺失使外部性能不具可评估性。本文提供的是一套可复现、可审计的评估与偏差归因流程，而非新的临床预测器。",
}

NEW_KEYWORDS = "膀胱癌，免疫检查点抑制剂，应答预测，外部验证，肿瘤微环境，病理形态学"

# 首页字数与图表声明（正文 14,493 汉字 × 0.6 ≈ 8,696 词）
WORDCOUNT_LINE = "**字数与图表：** 正文约 8,700 英文词（按 1 汉字≈0.6 英文词折算）；图 6 幅；表 7 张"

# ---------- 2. 参考文献：Frontiers（Harvard, author–year）----------
# 键为原编号，值为转换后的条目（不含编号）。
REF_ENTRIES = {
    1: "Rosenberg JE, Hoffman-Censits J, Powles T, et al. (2016) Atezolizumab in patients with locally advanced and metastatic urothelial carcinoma who have progressed following treatment with platinum-based chemotherapy: a single-arm, multicentre, phase 2 trial. Lancet 387:1909–1920. doi: 10.1016/S0140-6736(16)00561-4",
    2: "Mariathasan S, Turley SJ, Nickles D, et al. (2018) TGFβ attenuates tumour response to PD-L1 blockade by contributing to exclusion of T cells. Nature 554:544–548. doi: 10.1038/nature25501",
    3: "Chen DS and Mellman I (2017) Elements of cancer immunity and the cancer–immune set point. Nature 541:321–330. doi: 10.1038/nature21349",
    4: "Sharma P, Hu-Lieskovan S, Wargo JA, et al. (2017) Primary, adaptive, and acquired resistance to cancer immunotherapy. Cell 168:707–723. doi: 10.1016/j.cell.2017.01.017",
    5: "Subramanian A, Tamayo P, Mootha VK, et al. (2005) Gene set enrichment analysis: a knowledge-based approach for interpreting genome-wide expression profiles. Proc Natl Acad Sci U S A 102:15545–15550. doi: 10.1073/pnas.0506580102",
    6: "Hänzelmann S, Castelo R and Guinney J (2013) GSVA: gene set variation analysis for microarray and RNA-seq data. BMC Bioinformatics 14:7. doi: 10.1186/1471-2105-14-7",
    7: "Barbie DA, Tamayo P, Boehm JS, et al. (2009) Systematic RNA interference reveals that oncogenic KRAS-driven cancers require TBK1. Nature 462:108–112. doi: 10.1038/nature08460",
    8: "Ke G, Meng Q, Finley T, et al. (2017) LightGBM: a highly efficient gradient boosting decision tree. In: Advances in Neural Information Processing Systems 30. p. 3146–3154.",
    9: "Lundberg SM and Lee SI (2017) A unified approach to interpreting model predictions. In: Advances in Neural Information Processing Systems 30. p. 4765–4774.",
    10: "Johnson WE, Li C and Rabinovic A (2007) Adjusting batch effects in microarray expression data using empirical Bayes methods. Biostatistics 8:118–127. doi: 10.1093/biostatistics/kxj037",
    11: "Wolf FA, Angerer P and Theis FJ (2018) SCANPY: large-scale single-cell gene expression data analysis. Genome Biol 19:15. doi: 10.1186/s13059-017-1382-0",
    12: "Pedregosa F, Varoquaux G, Gramfort A, et al. (2011) Scikit-learn: machine learning in Python. J Mach Learn Res 12:2825–2830.",
    13: "Davidson-Pilon C, Kalderstam J, et al. (2021) lifelines: survival analysis in Python. J Open Source Softw 6:2978. doi: 10.21105/joss.02978",
    14: "Hugo W, Zaretsky JM, Sun L, et al. (2016) Genomic and transcriptomic features of response to anti-PD-1 therapy in metastatic melanoma. Cell 165:35–44. doi: 10.1016/j.cell.2016.02.065",
    15: "Damrauer JS, Beckabir W, Klomp J, et al. (2022) Collaborative study from the Bladder Cancer Advocacy Network for the genomic analysis of metastatic urothelial cancer. Nat Commun 13:6658. doi: 10.1038/s41467-022-33980-9",
    16: "Wu Y, Li G, Jiang L, et al. (2026) A recurrent cancer-associated fibroblast/TGF-β/endothelial barrier direction is associated with immune exclusion and checkpoint resistance in bladder cancer: a public multi-cohort transcriptomic study. PLoS One 21:e0358043. doi: 10.1371/journal.pone.0358043",
    17: "Cheng S, Li Z, Gao R, et al. (2021) A pan-cancer single-cell transcriptional atlas of tumor-infiltrating myeloid cells. Cell 184:792–809.e23. doi: 10.1016/j.cell.2021.01.010",
    18: "Kamoun A, de Reynies A, Allory Y, et al. (2020) A consensus molecular classification of muscle-invasive bladder cancer. Eur Urol 77:420–433. doi: 10.1016/j.eururo.2019.09.006",
    19: "Xu H, Usuyama N, Bagga J, et al. (2024) A whole-slide foundation model for digital pathology from real-world data. Nature 630:181–188. doi: 10.1038/s41586-024-07441-w",
    20: "Campanella G, Chen S, Singh M, et al. (2025) A clinical benchmark of public self-supervised pathology foundation models. Nat Commun 16:3640. doi: 10.1038/s41467-025-58796-1",
    21: "Barrett T, Wilhite SE, Ledoux P, et al. (2013) NCBI GEO: archive for functional genomics data sets—update. Nucleic Acids Res 41(D1):D991–D995. doi: 10.1093/nar/gks1193",
    22: "Benjamini Y and Hochberg Y (1995) Controlling the false discovery rate: a practical and powerful approach to multiple testing. J R Stat Soc Ser B 57:289–300. doi: 10.1111/j.2517-6161.1995.tb02031.x",
    23: "Cancer Genome Atlas Research Network (2014) Comprehensive molecular characterization of urothelial bladder carcinoma. Nature 507:315–322. doi: 10.1038/nature12965",
    24: "Auslander N, Zhang G, Lee J, et al. (2018) Robust prediction of response to immune checkpoint blockade therapy in metastatic melanoma. Nat Med 24:1545–1549. doi: 10.1038/s41591-018-0157-9",
    25: "Jiang P, Gu S, Pan D, et al. (2018) Signatures of T cell dysfunction and exclusion predict cancer immunotherapy response. Nat Med 24:1550–1558. doi: 10.1038/s41591-018-0136-1",
    26: "DeLong ER, DeLong DM and Clarke-Pearson DL (1988) Comparing the areas under two or more correlated receiver operating characteristic curves: a nonparametric approach. Biometrics 44:837–845. doi: 10.2307/2531595",
    27: "Pencina MJ, D'Agostino RB Sr, D'Agostino RB Jr and Vasan RS (2008) Evaluating the added predictive ability of a new marker: from area under the ROC curve to reclassification and beyond. Stat Med 27:157–172. doi: 10.1002/sim.2929",
    28: "Lai H, Cheng X, Liu Q, et al. (2021) Single-cell RNA sequencing reveals the epithelial cell heterogeneity and invasive subpopulation in human bladder cancer. Int J Cancer 149:2099–2115. doi: 10.1002/ijc.33794",
    29: "Gouin KH, Ing N, Plummer JT, et al. (2021) An N-Cadherin 2 expressing epithelial cell subpopulation predicts response to surgery, chemotherapy and immunotherapy in bladder cancer. Nat Commun 12:4906. doi: 10.1038/s41467-021-25103-7",
    30: "Sjödahl G, Lauss M, Lövgren K, et al. (2012) A molecular taxonomy for urothelial carcinoma. Clin Cancer Res 18:3377–3386. doi: 10.1158/1078-0432.CCR-12-0077-T",
    31: "Grande E, Sibai M, Grases D, et al. (2026) Spatial architecture contributes to failure of bulk biomarker-guided neoadjuvant immunotherapy selection in bladder cancer: the DUTRENEO study. Cell Rep Med 7:102878. doi: 10.1016/j.xcrm.2026.102878",
    32: "Ding T, Wagner SJ, Song AH, et al. (2025) A multimodal whole-slide foundation model for pathology. Nat Med 31:3749–3761. doi: 10.1038/s41591-025-03982-3",
    33: "Wang X, Zhao J, Marostica E, et al. (2024) A pathology foundation model for cancer diagnosis and prognosis prediction. Nature 634:970–978. doi: 10.1038/s41586-024-07894-z",
    34: "Thakur S, Kachole S and Bakas S (2026) TRACE: tissue and report atlas of computational embeddings. Mach Learn Biomed Imaging 2026:792–812. doi: 10.59275/j.melba.2026-c671",
    35: "Collins GS, Moons KGM, Dhiman P, et al. (2024) TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. BMJ 385:e078378. doi: 10.1136/bmj-2023-078378",
}

# 按第一作者姓氏字母序排列的旧编号序列
REF_ORDER = [24, 7, 21, 22, 20, 23, 3, 17, 35, 15, 13, 26, 32, 29, 31, 6, 14, 25, 10, 18, 8, 28, 9, 2, 12, 27, 1, 4, 30, 5, 34, 33, 11, 16, 19]

# 正文短引（author–year）
CITE_MAP = {
    1: "Rosenberg et al., 2016",
    2: "Mariathasan et al., 2018",
    3: "Chen and Mellman, 2017",
    4: "Sharma et al., 2017",
    5: "Subramanian et al., 2005",
    6: "Hänzelmann et al., 2013",
    7: "Barbie et al., 2009",
    8: "Ke et al., 2017",
    9: "Lundberg and Lee, 2017",
    10: "Johnson et al., 2007",
    11: "Wolf et al., 2018",
    12: "Pedregosa et al., 2011",
    13: "Davidson-Pilon et al., 2021",
    14: "Hugo et al., 2016",
    15: "Damrauer et al., 2022",
    16: "Wu et al., 2026",
    17: "Cheng et al., 2021",
    18: "Kamoun et al., 2020",
    19: "Xu et al., 2024",
    20: "Campanella et al., 2025",
    21: "Barrett et al., 2013",
    22: "Benjamini and Hochberg, 1995",
    23: "Cancer Genome Atlas Research Network, 2014",
    24: "Auslander et al., 2018",
    25: "Jiang et al., 2018",
    26: "DeLong et al., 1988",
    27: "Pencina et al., 2008",
    28: "Lai et al., 2021",
    29: "Gouin et al., 2021",
    30: "Sjödahl et al., 2012",
    31: "Grande et al., 2026",
    32: "Ding et al., 2025",
    33: "Wang et al., 2024",
    34: "Thakur et al., 2026",
    35: "Collins et al., 2024",
}

CITE_PAT = re.compile(r"\[(\d+(?:\s*[,，\-–]\s*\d+)*)\]")


def cite_sub(text):
    """把 [2,3,16] / [5-7] 形式的数字引用替换为 author–year。非文献编号（如 [200,6000]）原样保留。"""

    def repl(m):
        raw = m.group(1)
        nums = []
        for part in re.split(r"\s*[,，]\s*", raw):
            rng = re.split(r"\s*[\-–]\s*", part)
            if len(rng) == 2 and rng[0].isdigit() and rng[1].isdigit():
                a, b = int(rng[0]), int(rng[1])
                nums.extend(range(a, b + 1))
            elif part.strip().isdigit():
                nums.append(int(part.strip()))
            else:
                return m.group(0)
        if not nums or any(n < 1 or n > 35 for n in nums):
            return m.group(0)
        return "（" + "; ".join(CITE_MAP[n] for n in nums) + "）"

    return CITE_PAT.sub(repl, text)


# ---------- 3. 补充材料编号：SF#→S#、ST#→S# ----------
def sft_sub(text):
    text = re.sub(r"SF(\d)", r"S\1", text)
    text = re.sub(r"ST(\d)", r"S\1", text)
    return text


# ---------- 4. 逐条文本替换（顺序敏感）----------
TEXT_SUBS = [
    # 表题内的内部文件路径
    ("**表 1. 研究队列一览**（对应 results/metrics/cohort_manifest.csv、cohort_summary.csv）", "**表 1. 研究队列一览**"),
    ("**表 2. 特征消融在 IMvigor210 训练集的 OOF 性能**（对应 results/metrics/feature_ablation_oof.csv）", "**表 2. 特征消融在 IMvigor210 训练集的 OOF 性能**"),
    ("（对应 results/metrics/model_comparison_stats.csv；n=298 配对样本，应答率 22.8%；NRI 阈值取患病率 0.228）", "（n=298 配对样本，应答率 22.8%；NRI 阈值取患病率 0.228）"),
    ("**表 5. 外部验证与归因分析（AUC 及 95% CI）**（对应 results/metrics/external_validation_combat_comparison.csv）", "**表 5. 外部验证与归因分析（AUC 及 95% CI）**"),
    ("**表 6. 病理基础模型嵌入对临床模型的预后增量（TCGA-BLCA，n=380）**（对应 results/metrics/trace_model_survival_comparison.csv、tcga_clinical_increment.json）", "**表 6. 病理基础模型嵌入对临床模型的预后增量（TCGA-BLCA，n=380）**"),
    ("**表 7. SHAP TOP 特征重要性**（对应 results/metrics/feature_importance_shap.csv）", "**表 7. SHAP 特征重要性排序**"),
    ("**补充表 S1. 形态学主成分与耐药程序分的跨模态关联（前 5 项）**（对应 results/metrics/cross_modal_correlation.csv、cross_modal_group_diff.csv）", "**补充表 S1. 形态学主成分与耐药程序分的跨模态关联（前 5 项）**"),
    ("**补充表 S2. 单细胞程序的细胞类型定位（fold enrichment，500 次置换；对应 results/metrics/scrna_enrichment_nulltest.csv）**", "**补充表 S2. 单细胞程序的细胞类型定位（fold enrichment，500 次置换）**"),
    ("**补充表 S3. 空间程序在 barrier-high vs barrier-low 的差异（描述性；对应 results/metrics/spatial_barrier_specificity_nulltest.csv、spatial_barrier_immune_summary.json）**", "**补充表 S3. 空间程序在 barrier-high vs barrier-low 的差异（描述性）**"),
    ("**补充表 S4. 训练集 OOF 亚组分析**（对应 results/metrics/subgroup_all_extended.csv、subgroup_auc_bootstrap_ci.csv）", "**补充表 S4. 训练集 OOF 亚组分析**"),
    ("**补充表 S7. 各模型在 IMvigor210 训练集（n=298，68 事件）的 OOF 校准指标**（对应 results/metrics/calibration_by_model.csv；校准斜率/ECE/HL 的实现与 3.3、`scripts/run_deep_dive.py` 一致）", "**补充表 S7. 各模型在 IMvigor210 训练集（n=298，68 事件）的 OOF 校准指标**（校准斜率、ECE 与 HL 检验的实现与 3.3 一致）"),
    ("**补充表 S8. 交叉拟合 Platt 校准前后的决策曲线净获益**（对应 results/metrics/dca_calibrated.csv）", "**补充表 S8. 交叉拟合 Platt 校准前后的决策曲线净获益**"),
    # 正文中的内部文件路径
    ("各簇 marker 表达详见 results/metrics/scrna_cluster_marker_expression.csv。", "各簇 marker 表达随代码仓库一并提供。"),
    ("（完整数值见 results/metrics/mechanism_program_vs_response.csv）", "（完整数值随代码仓库一并提供）"),
    ("数值见 results/metrics/mechanism_spatial_neighborhood.csv，阴性结论记入局限性第 8 条", "数值随代码仓库一并提供，阴性结论记入局限性第 4 条"),
    ("（external_validation_combat_no_response.csv）", "（不含该协变量的敏感性分析结果随代码仓库一并提供）"),
    # SF/ST 前缀缺失处（在全局 S# 替换之后执行）
    ("（见 S6）", "（见补充表 S6）"),
    # 补充材料清单的范围修正
    ("Supplementary Figures S1–S7 与 Supplementary Tables S1–S6", "Supplementary Figures S1–S7 与 Supplementary Tables S1–S9"),
]

# ---------- 6. author–year 替换后的括号清理 ----------
BRACKET_PAIRS = [
    ("（ssGSEA）（Subramanian et al., 2005; Hänzelmann et al., 2013; Barbie et al., 2009）",
     "（ssGSEA；Subramanian et al., 2005; Hänzelmann et al., 2013; Barbie et al., 2009）"),
    ("pyComBat（Johnson et al., 2007）（以队列为 batch", "pyComBat（Johnson et al., 2007；以队列为 batch"),
    ("TRACE（Thakur et al., 2026）（IUCompPath/TRACE，无需授权）", "TRACE（Thakur et al., 2026；IUCompPath/TRACE，无需授权）"),
    ("GigaPath（Xu et al., 2024）（slide-level，20x）", "GigaPath（Xu et al., 2024；slide-level，20x）"),
    ("CHIEF（Wang et al., 2024）（10x）", "CHIEF（Wang et al., 2024；10x）"),
    ("TiTAN（Ding et al., 2025）（20x）（三者泛癌诊断性能经独立基准评估（Campanella et al., 2025））",
     "TiTAN（Ding et al., 2025；20x；三者泛癌诊断性能经独立基准评估，Campanella et al., 2025）"),
    ("GSE32894（Sjödahl et al., 2012）（n=308，224 例可评估生存）", "GSE32894（Sjödahl et al., 2012；n=308，224 例可评估生存）"),
    ("GSE135337（Lai et al., 2021）（7 例患者", "GSE135337（Lai et al., 2021；7 例患者"),
    ("GSE171351（Gouin et al., 2021）（10x Visium", "GSE171351（Gouin et al., 2021；10x Visium"),
    ("SHAP（SHapley Additive exPlanations）（Lundberg and Lee, 2017）", "SHAP（SHapley Additive exPlanations；Lundberg and Lee, 2017）"),
    ("DeLong 检验（DeLong et al., 1988）（midrank 方差-协方差估计）", "DeLong 检验（DeLong et al., 1988；midrank 方差-协方差估计）"),
    ("（IDI，近似正态检验）（Pencina et al., 2008）", "（IDI，近似正态检验；Pencina et al., 2008）"),
    ("（TIDE-exclusion，ssGSEA；（Jiang et al., 2018））", "（TIDE-exclusion，ssGSEA；Jiang et al., 2018）"),
    ("签名（（Mariathasan et al., 2018））", "签名（Mariathasan et al., 2018）"),
    ("签名（（Auslander et al., 2018））", "签名（Auslander et al., 2018）"),
    ("Wu et al., 2026）（本研究亦为阴性，见 3.10）", "Wu et al., 2026；本研究亦为阴性，见 3.10）"),
    ("转录组签名 （Jiang et al., 2018）", "转录组签名（Jiang et al., 2018）"),
    ("转录组签名 （Auslander et al., 2018）", "转录组签名（Auslander et al., 2018）"),
    ("转录组签名 （Mariathasan et al., 2018）", "转录组签名（Mariathasan et al., 2018）"),
]


def transform_text(text):
    """对一段文本做全部替换：SF/ST→S、路径清理、括号清理、数字引用→author–year。"""
    s = sft_sub(text)
    for old, new in TEXT_SUBS:
        s = s.replace(old, new)
    for old, new in BRACKET_PAIRS:
        s = s.replace(old, new)
    s = cite_sub(s)
    return s



# ---------- 5. 生成式 AI 声明与声明节顺序 ----------
GENAI_PARA = "生成式 AI 声明（Generative AI Statement）： 本研究使用生成式人工智能工具辅助文稿的语言润色与格式整理，未用于数据分析、结果解释或结论形成；作者对论文全部内容负责。"

# 目标顺序：伦理 → 作者贡献 → 资助 → 致谢 → 利益冲突 → 生成式 AI → 数据可得性 → 补充材料
STMT_ORDER = ["伦理声明", "作者贡献", "资助（", "致谢", "利益冲突", "生成式 AI 声明", "数据可得性", "补充材料（"]
