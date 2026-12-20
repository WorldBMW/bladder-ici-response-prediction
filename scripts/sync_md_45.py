# -*- coding: utf-8 -*-
"""md 同步：4.5 改 5 条 + 全文“局限性第 N 条”引用重映射。"""
from pathlib import Path

MD = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
lines = MD.read_text(encoding='utf-8').split('\n')

assert lines[417].startswith('### 4.5'), lines[417]
assert lines[419].startswith('本研究存在以下局限性'), lines[419]
assert lines[420].startswith('1. '), lines[420]
assert lines[426].startswith('7. '), lines[426]

LEAD = '本研究存在以下五方面局限：'
ITEMS = [
    '1. **外部队列无法评估 full 模型，外部验证绑定在单一口径**：GSE176307（n=87）与 GSE328930（n=63）缺失 26/39 个特征，0 填充下的 AUC 既非性能下界也不是泛化估计；共有特征模型在训练集 OOF AUC 仅 0.509，故本文不主张转录组信号可稳健跨队列迁移。更简约的 clinical+biomarkers（AUC 0.764、HL p=0.192）判别力与校准更好，但未做外部验证。真实外部性能只能由具备完整临床与生物标志物数据的大队列评估；样本量小使亚组精度有限，PCD4989g 与 IMmotion150 因受控访问未获授权而未纳入。',
    '2. **形态学模态只在非 ICI 终点上受检验**：形态学增量在 TCGA-BLCA 生存终点评估，不能外推为 ICI 获益预测；所用特征为病理基础模型的 slide-level 嵌入主成分，属数据驱动的隐式表征，无法回答“哪类组织学形态”在起作用；图 4 的 C-index 0.60 线仅为展示筛选参考，是否入选集成由似然比检验与 ΔC-index 置信区间判定。',
    '3. **机制证据来自非治疗队列，注释与关联强度均受限**：三个单细胞队列与空间队列均未接受 ICI 治疗，复现的是信号来源方向而非应答预测；GSE135337 质控后 T 细胞仅 1.3%（528/40,346），未解析出独立的 CAF 与内皮细胞簇，且仅 1 例配对癌旁组织，SPP1+ 巨噬细胞的阳性富集部分受该单一样本驱动；GSE169379 与 GSE222315 的注释基于 marker 规则而未逐簇人工复核，myeloid@Monocyte 在三个数据集中均不可检验。程序分与应答的关联经 BH 校正未达 FDR<0.05，空间邻域检验在 Visium 分辨率下为阴性；tcell_inflamed 与 immune_effector（ρ=0.87）、fibroblast_caf 与 immune_exclusion（ρ=0.75）高度共线，SHAP 的边际重要性不宜视为各程序的独立贡献。',
    '4. **缺乏预注册与独立留出验证**：未进行方案预注册，形态学主成分筛选、亚组划分与部分终点选择均在同一公开队列内完成；除训练集交叉验证外无独立留出验证，形态学增量、亚组差异与单细胞富集等阳性结果均应视为待外部复现的探索性发现。',
    '5. **bulk 层面的谱系证据止于相对富集**：本研究没有同一平台、同一组织的配对单细胞—bulk 样本，snRNA 参考谱与 bulk 的绝对尺度不可比，且上皮标志基因在核转录组中特异性不足致去卷积估计退化，故 bulk 层面只报告 marker 富集评分及其方向性关联，不报告细胞比例；评分与程序分同源于转录组，二者相关不能排除肿瘤纯度、RNA 完整性等共同技术波动。比例层面的定量结论需经平台校正的方法在配对数据上验证。',
]

lines[419:427] = [LEAD] + ITEMS
txt = '\n'.join(lines)

REFS = [
    ('该权衡见局限性第 5 条', '该权衡见 4.5 第 1 条'),
    ('见局限性第 1 条', '见 4.5 第 1 条'),
    ('详见 3.7 与局限性第 2 条', '详见 3.7 与 4.5 第 2 条'),
    ('（局限性第 6 条）', '（4.5 第 4 条）'),
    ('见局限性第 4、10 条', '见 4.5 第 2、4 条'),
    ('详见局限性第 10 条', '详见 4.5 第 2 条'),
    ('记入局限性第 4 条', '记入 4.5 第 3 条'),
    ('见局限性第 7 条', '见 4.5 第 3 条'),
]
for old, new in REFS:
    c = txt.count(old)
    assert c >= 1, old
    txt = txt.replace(old, new)
    print(f'{old} -> {new} ({c})')

MD.write_text(txt, encoding='utf-8')
print('MD OK')
