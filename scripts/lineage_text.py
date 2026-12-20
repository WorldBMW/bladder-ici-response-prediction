# -*- coding: utf-8 -*-
"""bulk 谱系富集评分一节的文本常量。"""

METHOD_LABEL = 'bulk 层面的谱系富集评分。'
METHOD_BODY = (
    '单细胞只能说明程序基因在哪类细胞中表达，不能说明整块肿瘤中程序信号随哪类细胞增多而升高。'
    '为此在 IMvigor210 bulk 转录组（n=348）上为 8 条谱系各构建 marker 富集评分：取该谱系 4–9 个经典标志基因'
    '（上皮 EPCAM/KRT8/KRT18/KRT19/CDH1/KRT5/KRT14/KRT6A；CAF COL1A1/COL1A2/COL3A1/DCN/LUM/FAP/PDGFRB/POSTN/FN1；'
    '内皮 PECAM1/VWF/CDH5/ENG/CLDN5/ESAM；髓系 CD68/CSF1R/AIF1/LYZ/ITGAM/CD14/C1QA/C1QB/FCGR2A；'
    'SPP1+ 巨噬细胞 SPP1/MMP9/TREM2/CD9/GPNMB/VEGFA；T 细胞 CD3D/CD3E/CD2/CD8A/CD4/GZMB/PRF1/GZMK；'
    'B/浆细胞 MS4A1/CD79A/CD19/MZB1；中性粒 FCGR3B/CXCR2/S100A8/S100A9/CSF3R），'
    '在 log2(CPM+1) 上取均值，得到每例的谱系评分。该评分是相对富集而非细胞比例：本研究亦尝试以 GSE169379'
    '（含 CAF 与内皮亚型）为参考谱做非负最小二乘去卷积，但 snRNA 参考与 bulk 的跨平台绝对尺度不可比、'
    '且上皮标志基因在核转录组中特异性不足（EPCAM 在上皮谱均值 63.7 CPM、在 CAF 谱 32.6 CPM，仅 2 倍），'
    '单一谱即可靠放大拟合全谱，估计退化为 CAF≈0.91，故不报告绝对比例，只做方向性推断（补充表 S11）。'
)

S39_LABEL = 'bulk 层面的谱系一致性（IMvigor210，n=348）。'
S39_BODY = (
    '以 8 条谱系的 marker 富集评分与耐药程序分做 Spearman 相关：CAF ρ=0.69、髓系 0.48、内皮 0.42、'
    'T 细胞 0.40、B/浆细胞 0.36、SPP1+ 巨噬细胞 0.35、中性粒 0.11，上皮为负（ρ=−0.23），'
    '除中性粒（p=0.039）外均 p<10⁻⁴（图 7）。控制上皮评分后，CAF（偏相关 r=0.72）、髓系（0.49）、'
    'SPP1+ 巨噬细胞（0.44）与内皮（0.41）仍显著，说明耐药程序分偏高不是「上皮偏少」的副产物。'
    '进一步同时控制上皮、CAF 与 T 细胞后，髓系与 CAF 的偏相关归零（−0.10，p=0.068；−0.01，p=0.880），'
    '因为三者在队列中高度共线（髓系–CAF ρ=0.67、髓系–T 细胞 ρ=0.79）：bulk 层面无法把间质与髓系拆成两个独立通道，'
    '这与单细胞中 myeloid 程序在巨噬细胞富集、fibroblast_caf 在 CAF 与平滑肌富集指向同一「间质–髓系」区室相符。'
)

FIG7_PATH = 'results/figures/fig8_lineage_marker_scores.png'
FIG7_CAPTION = (
    '图 7. bulk 层面的谱系富集评分与耐药程序分。A：8 条谱系 marker 评分与耐药程序分的 Spearman ρ'
    '（IMvigor210，n=348）；B–D：CAF、髓系与上皮评分对耐药程序分的散点与线性拟合，标注 ρ 与 p'
)

D45_NEW = (
    '7. **bulk 层面的谱系证据止于相对富集**：本研究没有同一平台、同一组织的配对单细胞—bulk 样本，'
    'snRNA 参考谱与 bulk 的绝对尺度不可比，且上皮标志基因在核转录组中特异性不足，去卷积估计退化，'
    '故 bulk 层面只报告 marker 富集评分及其方向性关联，不报告细胞比例；评分与程序分同源于转录组，'
    '二者相关不能排除肿瘤纯度、RNA 完整性等共同技术波动。比例层面的定量结论需经平台校正的方法'
    '（如 CIBERSORTx、MuSiC/BayesPrism）在配对数据上验证。'
)

LIST_NEW = ('S11 谱系 marker 富集评分定义与相关/偏相关结果'
            '（lineage_marker_scores.csv、lineage_program_correlation.csv）')
