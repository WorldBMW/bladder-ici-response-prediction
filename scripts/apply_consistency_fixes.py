# -*- coding: utf-8 -*-
"""按一致性审计 P0/P1 清单修改主稿（Canvas 取回的工作 DOCX）。"""
import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)

def para_text(p):
    return ''.join(r.text for r in p.runs)

def set_para(p, new):
    """整段替换，保留首 run 的格式。"""
    if not p.runs:
        p.add_run(new)
        return
    p.runs[0].text = new
    for r in p.runs[1:]:
        r.text = ''

def replace_in_para(p, old, new):
    """按 run 跨度替换，保留未命中 run 的格式。返回命中次数。"""
    runs = p.runs
    full = ''.join(r.text for r in runs)
    idx = full.find(old)
    if idx < 0:
        return 0
    cnt = 1
    if full.find(old, idx + 1) >= 0:
        cnt = 2
    end = idx + len(old)
    pos = 0
    first = True
    for r in runs:
        rs, re_ = pos, pos + len(r.text)
        pos = re_
        if re_ <= idx or rs >= end:
            continue
        local_s = max(idx - rs, 0)
        local_e = min(end - rs, len(r.text))
        if first:
            r.text = r.text[:local_s] + new + r.text[local_e:]
            first = False
        else:
            r.text = r.text[:local_s] + r.text[local_e:]
    return cnt

paras = doc.paragraphs
hits = {}

def need(p, old, new, tag):
    n = replace_in_para(p, old, new)
    assert n == 1, 'MISS %s (hits=%d)' % (tag, n)
    hits[tag] = n

# ---------- 第一轮：实质矛盾 ----------
# A1 §3.8 末句方向
for p in paras:
    t = para_text(p)
    if t.startswith('综上，空间数据支持'):
        need(p, '非普遍共上调', '在同一组织区域共现（弱正相关）', 'A1a')
        need(p, '但未能在 Visium 分辨率下确证空间排斥', '同时也未能在 Visium 分辨率下确证屏障对效应 T 细胞的物理排斥，二者并非空间互斥', 'A1b')
        break
else:
    raise AssertionError('A1 para not found')

# A2 §3.3 首句
for p in paras:
    if para_text(p).startswith('full_model 的 OOF 概率校准后 Brier'):
        need(p, 'OOF 概率校准后 Brier 评分', 'OOF 概率 Brier 评分', 'A2')
        break
else:
    raise AssertionError('A2 para not found')

# ---------- 第二轮：引用与口径 ----------
for p in paras:
    t = para_text(p)
    if '（方法 2.8）' in t:
        need(p, '（方法 2.8）', '（方法 2.7）', 'B1')
    if 'Supplementary Tables S1–S14' in t:
        need(p, 'Supplementary Tables S1–S14', 'Supplementary Tables S1–S17', 'B2')
    if t.startswith('伦理声明'):
        need(p, 'IMvigor210、GSE176307、GSE328930、GSE78220、TCGA-BLCA、UC_GENOME、GSE135337、GSE171351、GSE32894',
             'IMvigor210、GSE176307、GSE328930、GSE78220、GSE135337、GSE171351、GSE169379、GSE222315、TCGA-BLCA、UC_GENOME、GSE32894', 'B3')
    if t.startswith('注：队列来源与数据构成'):
        need(p, '正文的 n 均指后者。。',
             '正文的 n 均指后者。TCGA-BLCA 共 408 例：382 例有形态学数据，380 例同时具备形态学与生存、406 例具备转录组与可评估生存（3.6 与图 4 使用后者）。', 'B4')
    if t.startswith('需特别指出两点'):
        need(p, '（不含该协变量的敏感性分析结果随代码仓库一并提供）',
             '（输出见代码仓库 results/metrics/ 下的 ComBat 敏感性结果）', 'B5a')
    if t.startswith('本节不检验'):
        need(p, '为此采用两个非循环检验：先以程序分与 ICI 应答的直接关联作旁证，再以跨谱系阴性对照确定信号来源。',
             '为此先以程序分与 ICI 应答的直接关联作旁证，再以跨谱系阴性对照确定信号来源，并以跨数据集复现与 bulk 谱系一致性作为外部与样本层面的旁证。', 'B6')
    if 'SPP1+ 巨噬细胞）4.34' in t:
        need(p, '4.34/2.57/9.98', '4.33/2.57/9.98', 'B7')
    if t.startswith('① 旁证'):
        need(p, '屏障相关程序（fibroblast_caf、endothelial、immune_exclusion）高分对应更低应答概率，方向在两队列间一致',
             'fibroblast_caf 与 immune_exclusion 高分对应更低应答概率，方向在两队列间一致（endothelial 的逐程序估计见随代码提供的关联结果，未纳入一致性判断）', 'B8')
    # P1-5
    if t.startswith('SHAP 分析显示，full_model 中最重要的 5 个特征'):
        need(p, '这些程序与免疫及基质相关特征高度共线（见 4.5 第 3 条）',
             '这些程序之间高度共线（tcell_inflamed 与 immune_effector ρ=0.87、fibroblast_caf 与 immune_exclusion ρ=0.75；见 4.5 第 3 条）', 'C5')

# B5c 追加 S15(c) 管线说明到 §3.4「需特别指出两点」段末
for p in paras:
    if para_text(p).startswith('需特别指出两点'):
        add = '另需说明，补充表 S15(c) 的 GSE176307 ComBat 对照（0.724 / 0.726 / 0.709）来自归因管线（results/metrics/r3_combat_attribution.csv），与本处建模管线（results/metrics/external_validation_combat_comparison.csv）不是同一分析，数值不可互换解读。'
        p.add_run(add)
        hits['B5c'] = 1
        break

# ---------- 第三轮：措辞 ----------
# C1 题名（按内容定位，避免空段落偏移）
for p in paras:
    t = para_text(p)
    if t.startswith('髓系与基质细胞而非肿瘤上皮承载膀胱癌'):
        set_para(p, '膀胱癌 ICI 耐药程序的信号不来自肿瘤上皮而随髓系与基质细胞含量升高：对 bulk 转录组应答预测的机制解释')
        hits['C1a'] = 1
    elif t.startswith('Myeloid and stromal cells rather than tumor epithelium'):
        set_para(p, 'The ICI resistance program signal in bladder cancer is not carried by tumor epithelium but scales with myeloid and stromal cell content: a mechanistic account of bulk transcriptomic response prediction')
        hits['C1b'] = 1
    elif t.startswith('Running title:'):
        set_para(p, 'Running title: Non-epithelial origin of the resistance signal')
        hits['C1c'] = 1

# C2 摘要四段
abs_new = [
 '背景： 免疫检查点抑制剂（ICI）仅使不足 25% 的晚期尿路上皮癌患者获益。bulk 转录组导出的免疫与耐药通路程序被广泛用作应答预测标志物，但这些程序由哪类细胞表达、其样本间变异是否只反映细胞组成，尚未被直接检验。',
 '方法： 以 IMvigor210（n=298，应答率 22.8%）为训练队列，整合临床、生物标志物与 11 项通路程序共 39 维特征构建 LightGBM 模型，行患者级嵌套交叉验证，用配对 DeLong、NRI 与 IDI 判定通路程序的增量；在 GSE176307、GSE328930 与 GSE78220 上量化字段缺失对 AUC 的影响；以三个单细胞队列定位信号来源，辅以空间转录组与 bulk 谱系评分。',
 '结果： 通路程序未带来可检出的判别力增量：full 模型折外 AUC 0.755（0.686–0.817），与 28 维临床+生物标志物模型的 0.764 相当（DeLong p=0.880），后者校准更好（HL p=0.192 vs 0.040）；仅用通路程序建模 0.509。fibroblast_caf 在 31,886 个肿瘤上皮细胞中不富集（fold=0.033，p=1.000），三个单细胞队列方向一致；myeloid 在巨噬细胞富集（fold=13.5，p=0.006），但该基因集本身由髓系标志基因构成，仅作方向性证据；bulk 层面耐药程序分与 CAF、髓系评分正相关（ρ=0.69、0.48），与上皮负相关（ρ=−0.23）。外部队列缺失 26/39 个特征，full 模型 0.462 系 0 填充产物；仅用共有特征的 0.741 同样不能读作迁移成功，该模型训练集内 AUC 仅 0.509。',
 '结论： 膀胱癌 ICI 耐药程序的 bulk 信号不来自肿瘤上皮，而随髓系与基质细胞含量升高；样本间程序分差异更多反映细胞组成而非肿瘤细胞状态。这解释了通路程序为何不带来可检出的判别力增量，也界定了 bulk 耐药标志物的解读边界。',
]
k = 0
for p in paras:
    t = para_text(p)
    if t.startswith(('背景：', '方法：', '结果：', '结论：')):
        set_para(p, abs_new[k]); k += 1
assert k == 4, 'abstract paras %d' % k
hits['C2'] = 4

# C3 引言「两步」→「三段」
for p in paras:
    t = para_text(p)
    if '做法分两步。第一步是证伪' in t:
        need(p, '做法分两步。第一步是证伪', '做法分三段。第一段是证伪', 'C3a')
        need(p, '第二步是解释', '第二段是解释', 'C3b')
        need(p, '两步之间还插入一个方法学环节', '两段之间插入一个方法学环节', 'C3c')

# C4 4.3 点估计
for p in paras:
    if '预测效能最高（AUC 0.824）' in para_text(p):
        need(p, '预测效能最高（AUC 0.824）', '预测效能的点估计最高（AUC 0.824）', 'C4')

# C6 图 8 题注
for p in paras:
    if para_text(p).startswith('图 8. 亚组分析'):
        set_para(p, '图 8. 亚组分析 AUC 森林图。各亚组基于训练集 OOF 预测，误差线为 1000 次 Bootstrap 95% CI；亚组间未作假设检验。')
        hits['C6'] = 1

# C7 表 3 注
for p in paras:
    if '加粗未达显著的关键比较提示通路程序无增量判别力' in para_text(p):
        need(p, '加粗未达显著的关键比较提示通路程序无增量判别力', '加粗标出的是判定通路程序无增量的关键比较', 'C7')

# C8 表 4 单元格 [32]/[33] → （32）/（33）
for tb in doc.tables:
    for row in tb.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                t = para_text(p)
                if ' [32]' in t:
                    need(p, ' [32]', '（32）', 'C8a')
                if ' [33]' in t:
                    need(p, ' [33]', '（33）', 'C8b')

doc.save(path)
print('OK', sorted(hits))
