# -*- coding: utf-8 -*-
"""4.5 局限性改写：7 条 932 字 -> 5 条（合并辩解条、删数值复述、清 md 星号）。"""
import copy
import json
import re
from docx import Document

ROOT = r'G:\predict\bladder-ici-response-prediction'
data = json.loads(open(ROOT + r'\scripts\_fetch.json', encoding='utf-8').read())
path = data['data']['document']['content']
doc = Document(path)
ps = doc.paragraphs

LEAD = '本研究存在以下五方面局限：'

ITEMS = [
    ('1. 外部队列无法评估 full 模型，外部验证绑定在单一口径',
     'GSE176307（n=87）与 GSE328930（n=63）缺失 26/39 个特征，0 填充下的 AUC 既非性能下界也不是泛化估计；共有特征模型在训练集 OOF AUC 仅 0.509，故本文不主张转录组信号可稳健跨队列迁移。更简约的 clinical+biomarkers（AUC 0.764、Hosmer–Lemeshow p=0.192）判别力与校准更好，但未做外部验证。真实外部性能只能由具备完整临床与生物标志物数据的大队列评估；样本量小使亚组精度有限，PCD4989g 与 IMmotion150 因受控访问未获授权而未纳入。'),
    ('2. 形态学模态只在非 ICI 终点上受检验',
     '形态学增量在 TCGA-BLCA 生存终点评估，不能外推为 ICI 获益预测；所用特征为病理基础模型的 slide-level 嵌入主成分，属数据驱动的隐式表征，无法回答“哪类组织学形态”在起作用。'),
    ('3. 机制证据来自非治疗队列，且关联强度有限',
     '三个单细胞队列与空间队列均未接受 ICI 治疗，复现的是信号来源方向而非应答预测；GSE135337 质控后 T 细胞仅 1.3%（528/40,346），未解析出独立的 CAF 与内皮细胞簇，GSE169379 与 GSE222315 的注释基于 marker 规则而未逐簇人工复核，myeloid@Monocyte 在三个数据集中均不可检验。程序分与应答的关联经 BH 校正未达 FDR<0.05，空间邻域检验在 Visium 分辨率下为阴性；tcell_inflamed 与 immune_effector（ρ=0.87）、fibroblast_caf 与 immune_exclusion（ρ=0.75）高度共线，SHAP 的边际重要性不宜视为各程序的独立贡献。'),
    ('4. 缺乏预注册与独立留出验证',
     '未进行方案预注册，形态学主成分筛选、亚组划分与部分终点选择均在同一公开队列内完成；除训练集交叉验证外无独立留出验证，形态学增量、亚组差异与单细胞富集等阳性结果均应视为待外部复现的探索性发现。'),
    ('5. bulk 层面的谱系证据止于相对富集',
     '本研究没有同一平台、同一组织的配对单细胞—bulk 样本，snRNA 参考谱与 bulk 的绝对尺度不可比，且上皮标志基因在核转录组中特异性不足致去卷积估计退化，故 bulk 层面只报告 marker 富集评分及其方向性关联，不报告细胞比例；评分与程序分同源于转录组，二者相关不能排除肿瘤纯度、RNA 完整性等共同技术波动。比例层面的定量结论需经平台校正的方法在配对数据上验证。'),
]

i45 = i46 = None
for i, p in enumerate(ps):
    if p.style.name == 'Heading 3' and p.text.startswith('4.5'):
        i45 = i
    if p.style.name == 'Heading 3' and p.text.startswith('4.6'):
        i46 = i
assert i45 is not None and i46 is not None and i46 - i45 == 9, (i45, i46)


def cn(s):
    return len(re.findall(r'[\u4e00-\u9fff]', s))


print('原字数:', sum(cn(p.text) for p in ps[i45 + 1:i46]))

lead_p = ps[i45 + 1]
assert lead_p.text.startswith('本研究存在以下局限性')
tpl = ps[i45 + 2]
print('模板 run bold:', [(r.text[:18], r.bold) for r in tpl.runs])
bold0 = bool(tpl.runs[0].bold) if tpl.runs else True

# 导语
lead_p.runs[0].text = LEAD
for r in lead_p.runs[1:]:
    r._r.getparent().remove(r._r)

# 删除旧 7 条
for p in ps[i45 + 2:i46]:
    p._p.getparent().remove(p._p)

# 插入新 5 条（在 4.6 标题前，按序追加）
h46 = ps[i46]
for head, body in ITEMS:
    np = h46.insert_paragraph_before()
    if tpl._p.pPr is not None:
        np._p.insert(0, copy.deepcopy(tpl._p.pPr))
    np.style = tpl.style
    r0 = np.add_run(head)
    r0.bold = bold0
    r1 = np.add_run('：')
    if tpl.runs[1].bold is not None:
        r1.bold = tpl.runs[1].bold
    np.add_run(body)

doc.save(path)

# 校验
doc = Document(path)
ps = doc.paragraphs
i45 = next(i for i, p in enumerate(ps) if p.style.name == 'Heading 3' and p.text.startswith('4.5'))
i46 = next(i for i, p in enumerate(ps) if p.style.name == 'Heading 3' and p.text.startswith('4.6'))
tot = sum(cn(p.text) for p in ps[i45 + 1:i46])
print('新字数:', tot, '| 段数:', i46 - i45 - 1)
print('星号残留:', [p.text[:40] for p in ps if '**' in p.text])
for p in ps[i45 + 1:i46]:
    print(f'  [{cn(p.text):4d}字] {p.text[:46]}')
