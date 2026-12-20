# -*- coding: utf-8 -*-
"""2.1-2.6 方法部分润色：讲清方法链条、压缩冗余、平滑衔接。"""
import sys
from docx import Document

PATH = sys.argv[1]

# index -> (bold_label or None, body)
NEW = {}

NEW[24] = (None,
 '本研究为公开数据集的二次分析，数据来自 GEO、TCGA、EGA 与已发表的 R 数据包。各队列的样本量、用途与关键字段汇总于表 1，'
 '在具体分析中的取舍与限制随对应方法说明。分析不涉及人类受试者的新样本采集，符合各数据集的使用协议，因此无需额外的伦理审批与知情同意。')

NEW[25] = ('预处理流程。',
 'bulk 队列的表达矩阵按统一流程处理：基因符号大写、按 symbol 去重（重复基因取均值），再换算为 log2(CPM+1)，'
 '以消除不同定量流程造成的尺度差异（IMvigor210 为 RNA-seq counts，GSE176307 为 salmon 定量 TPM，GSE328930 为 counts），'
 '使后续通路打分与建模处于同一尺度。单细胞与空间数据不参与这一换算：前者用 scanpy 单独质控与标准化（见 2.7），'
 '后者直接对 GSE171351 提供的合并 h5ad 对象打分（见 2.8）。')

NEW[27] = (None,
 '以 2.1 统一尺度后的表达矩阵为输入，用单样本基因集富集分析（ssGSEA；Barbie et al., 2009; Hänzelmann et al., 2013; Subramanian et al., 2005）'
 '为每个样本、细胞或 spot 计算 9 个基础通路程序的富集分（immune_effector、apm、checkpoint、myeloid、fibroblast_caf、endothelial、'
 'immune_exclusion、tcell_inflamed、proliferation；基因清单见补充表 S1），分值反映该程序在样本内的相对激活水平。'
 '在此之上合成两个综合分：耐药程序分（resistance_score）取 myeloid、fibroblast_caf、endothelial 与 immune_exclusion 四个屏障与髓系相关程序的均值，'
 '再减去 immune_effector 与 apm 的均值，即屏障与髓系程序相对免疫效应程序的净偏移；应答程序分（response_score）取 immune_effector、apm 与 tcell_inflamed 的均值。'
 '9 个基础程序加 2 个综合分，构成 11 个通路特征。')

NEW[29] = ('训练队列。',
 '建模仅使用 IMvigor210（atezolizumab 治疗的晚期 UC II 期试验；n=348，298 例可评估，应答率 22.8%）。'
 '表达矩阵取自 IMvigor210CoreBiologies R 数据包的计数矩阵，TMB、PD-L1 IC/TC 与新抗原负荷等生物标志物及临床变量取自配套临床表'
 '（Rosenberg et al., 2016; Mariathasan et al., 2018）。这是全部数据中唯一同时具备临床、生物标志物与转录组三类字段的队列，'
 '因此建模与内部验证都在其内部完成。')

NEW[30] = ('特征与模型。',
 '按模态拆分特征并逐级组合，构造四类模型用于特征消融：(1) clinical_only（21 特征，含年龄、性别、ECOG、吸烟史、既往 BCG、既往铂类、'
 '转移部位与免疫表型等）；(2) biomarkers_only（7 特征，含 TMB、PD-L1 IC、PD-L1 TC 与新抗原负荷等）；'
 '(3) pathway_only（11 特征，即 2.2 的 ssGSEA 通路程序分）；(4) full_model（39 特征，三模态拼接）。'
 '另设 clinical+biomarkers（28 特征）作为不含转录组的简约对照。full_model 与 28 维多模态组合用 LightGBM 拟合（Ke et al., 2017），'
 '三个单模态模型用逻辑回归作为可解释基线；实现均基于 scikit-learn（Pedregosa et al., 2011），'
 '并以 class_weight=balanced 处理 22.8% 的类别不平衡。')

NEW[31] = ('验证与校准。',
 '性能用患者级嵌套 5×5 交叉验证评估：外层 5 折给出评估结果，内层 5 折用于调参，同一患者的多个样本不会落入不同折，'
 '以免患者内重复样本带来乐观偏倚；评估一律基于折外（OOF）预测概率。AUC 与 AP 的 95% 置信区间由 1000 次 Bootstrap 重采样给出。'
 '概率校准采用 Platt/isotonic 校准，并报告 Brier 评分、Brier skill score、校准斜率、期望校准误差（ECE）与 Hosmer–Lemeshow 检验。')

NEW[32] = ('主模型定位。',
 '主模型按三条准则选定：覆盖全部可评估模态；能在两个同癌种外部队列上完成验证与偏差归因；便于与机制及可解释性分析对接。'
 '据此取 full_model（39 特征）为主模型。需要说明的是，特征消融中更简的 clinical+biomarkers（28 特征）判别力数值反而略高'
 '（AUC 0.764 vs 0.755）、校准也更好（补充表 S7），但两者差异不显著（DeLong p=0.880）。'
 '仍取 full_model，是因为全部外部验证与偏差归因都在这两套特征口径上完成，而外部队列可获得的字段也只支持这两种检验，'
 '改以最简模型为主模型会使主模型失去外部验证。本文因此并列报告两者的判别力与校准，不主张 full_model 性能更优；'
 '若以简约性为先，clinical+biomarkers 是可替代的选择（见 4.5 第 1 条）。主模型的可靠性另受样本量约束：'
 '训练集 68 个事件对应 39 个特征，EPV≈1.7，过拟合风险不容忽视；校准斜率 0.633 与 HL 检验 p=0.040 也提示概率偏于自信，'
 '部署前须在外部数据上重新校准。')

NEW[34] = ('外部队列。',
 '内部验证完成后，在两个同癌种外部队列上考察泛化，并以一个跨癌种队列作对照，构成与数据来源见表 1 及其表注：'
 'GSE176307（atezolizumab；n=87，16 例应答）与 GSE328930（DUTRENEO，新辅助 durvalumab + tremelimumab；n=63，33 例应答）'
 '为膀胱癌 ICI 队列；GSE78220（pembrolizumab；n=27）为黑色素瘤队列，仅用于考察模型跨癌种套用的可行性。'
 'PCD4989g 与 IMmotion150 的原始数据处于 EGA 受控访问、本研究未获授权，故未纳入（见 4.5 第 1 条）。')

NEW[35] = ('批次校正与归因设计。',
 '外部队列与训练队列之间存在平台与批次效应，用 pyComBat 校正（Johnson et al., 2007），以队列为 batch、以 response 为协变量，以保留生物学信号。'
 '以结局作协变量可能引入乐观偏倚，故另以不含 response 协变量的设置重复校正，其余参数不变，比较校正前后外部 AUC 的变化。'
 '为判断外部泛化偏差来自“字段缺失”还是“信号不迁移”，在 GSE176307 中并列比较四种策略：'
 '(1) full_model 直接预测，缺失的 26 个临床与生物标志物特征以 0 填充（“0 填充伪影”）；'
 '(2) 只保留两队列共有的 11 个通路特征建模（common-feature），不产生 0 填充；'
 '(3) full_model + pyComBat；(4) common-feature + pyComBat。四者的 AUC 差异即给出两种偏差来源的相对贡献。')

NEW[37] = (None,
 '形态学分支使用 TRACE（Thakur et al., 2026；IUCompPath/TRACE，无需授权）提供的 TCGA-BLCA H&E 全切片 slide-level 嵌入，'
 '共 n=380 例同时具备形态学与生存数据。该队列为非 ICI 治疗队列，形态学增量因此只在预后终点上评估，不作 ICI 获益的外推。'
 '特征取自三个公开的自监督病理基础模型：GigaPath（Xu et al., 2024；slide-level，20x）、CHIEF（Wang et al., 2024；10x）'
 '与 TiTAN（Ding et al., 2025；20x），三者的泛癌诊断性能已由独立基准评估（Campanella et al., 2025）。'
 '每位患者的多张切片先取嵌入均值聚为患者级表征，标准化后对三模型拼接矩阵作 PCA，取前 25 个主成分（me_01–me_25）作为形态学特征。'
 '随后在 TCGA-BLCA 中逐一计算这 25 个主成分的单变量 C-index，并用 Cox 回归评估其在临床基线模型之上的增量价值'
 '（C-index 变化 Δ 与似然比检验 LRT）。单变量 C-index>0.60 只作为决定哪些主成分写入主文展示的阈值，既非显著性判据，'
 '也不参与多模态集成的入选条件；主成分的筛选、展示与增量检验均在同一队列内完成，存在数据驱动的选择偏倚（见 3.7 与 4.5 第 2、4 条）。')

NEW[39] = ('生存队列。',
 '耐药程序分的探索性预后分析基于三个队列：UC_GENOME（n=176，其中 153 例可评估生存）、'
 'TCGA-BLCA（n=408；非 ICI 队列，Cancer Genome Atlas Research Network, 2014；仅作转录组预后参考）'
 '与 GSE32894（Sjödahl et al., 2012；n=308，224 例可评估生存）。三者随访时长与终点定义不同，结果按队列分别报告，不作合并。')

NEW[40] = ('分析。',
 '将耐药程序分（resistance_score）按队列内中位数分为高、低两组，用 Cox 比例风险回归（Davidson-Pilon et al., 2021）'
 '评估其与总生存的关联，报告 C-index、风险比（HR）与 log-rank p 值。临床增量价值通过比较临床基线模型与'
 '“临床基线 + 形态学/通路”嵌套模型的 C-index 及似然比检验 p 值判断。临床基线模型的协变量为年龄、病理分期（stage）与分级（grade）；'
 '三者均已在 TCGA-BLCA 中确认可用并纳入基线，以便排除形态学增量仅是在替代分期与分级信息。'
 'TCGA-BLCA 为非 ICI 治疗队列，其生存结果只作转录组预后方向的参考，不用于 ICI 应答结论的外推。')

doc = Document(PATH)
paras = doc.paragraphs
print('total paragraphs', len(paras))

GUARD = {
    24: '公开数据集的二次分析',
    25: '预处理流程',
    27: 'ssGSEA',
    29: '训练队列',
    30: '特征与模型',
    31: '验证与校准',
    32: '主模型定位',
    34: '外部队列',
    35: '批次校正',
    37: 'TRACE',
    39: '生存队列',
    40: 'Cox',
}

for idx, (label, body) in NEW.items():
    p = paras[idx]
    if GUARD[idx] not in p.text:
        raise SystemExit(f'GUARD FAIL at {idx}: {p.text[:40]}')
    runs = p.runs
    if not runs:
        raise SystemExit(f'NO RUN at {idx}')
    if label is None:
        runs[0].text = body
        for r in runs[1:]:
            r.text = ''
    else:
        if len(runs) < 2:
            raise SystemExit(f'EXPECT 2 RUNS at {idx}, got {len(runs)}')
        runs[0].text = label + ' '
        runs[0].bold = True
        runs[1].text = body
        runs[1].bold = False
        for r in runs[2:]:
            r.text = ''
    print(idx, len(p.text), '->', len(runs[0].text) + (len(runs[1].text) if len(runs) > 1 else 0))

doc.save(PATH)
print('saved')
