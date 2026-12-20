# -*- coding: utf-8 -*-
"""讨论部分（4.1-4.4）承上启下修订：删自评元话语、补文献引用、加边界句。"""
import sys
from docx import Document
from docx.text.paragraph import Paragraph

PATH = sys.argv[1]
doc = Document(PATH)
body = doc.element.body
children = list(body)


def para(i):
    return Paragraph(children[i], doc)


def rep(p, pairs):
    hit = 0
    for old, new in pairs:
        done = False
        for variant_old, variant_new in ((old, new),
                                         (old.replace('“', '"').replace('”', '"'),
                                          new.replace('“', '"').replace('”', '"')),
                                         (old.replace('“', '""').replace('”', '""'),
                                          new.replace('“', '""').replace('”', '""'))):
            if variant_old in p.text:
                for r in p.runs:
                    if variant_old in r.text:
                        r.text = r.text.replace(variant_old, variant_new)
                        done = True
                        hit += 1
                        break
                if done:
                    break
        if not done:
            print('  MISS:', old[:28])
    return hit


# ---- [173] 第三点末句：去掉自我定位元话语 ----
p173 = para(173)
n = rep(p173, [(
 '本研究的产出因此不是“外部队列 AUC 是多少”，而是把“不可评估”与“迁移失败”区分开的评估方法（见 3.4、4.4）。',
 '据此，外部队列的低 AUC 应读作“不可评估”，而非“迁移失败”（见 3.4、4.4）。')])
print('173', n, len(p173.text))

# ---- [176] 4.2 首段：删自评 ----
p176 = para(176)
n = rep(p176, [
 ('两种情形，这在同类研究中较为少见；(2)', '两种情形；(2)'),
 ('并如实报告了空间邻域距离检验的阴性结果与经 BH 校正后未达显著的关联，避免了通路富集分析中的假阳性与过度宣称。',
  '并报告了空间邻域距离检验的阴性结果与经 BH 校正后未达显著的关联。'),
])
print('176', n, len(p176.text))

# ---- [177] 4.2 第二段：补引用、去破折号 ----
p177 = para(177)
n = rep(p177, [
 ('在机制层面需强调：', '在机制层面，'),
 ('（见 3.10 与 4.5 第 3 条）——barrier-high 区', '（见 3.10 与 4.5 第 3 条）：barrier-high 区'),
 ('既往研究报道了 CAF 与内皮细胞在 UC 免疫耐药中的作用，但较少将其以可计算的通路程序形式纳入预测模型并在单细胞/空间分辨率刻画。',
  '既往研究已报道 CAF 与内皮细胞参与 UC 的免疫耐药（Mariathasan et al., 2018），但较少将其以可计算的通路程序形式纳入预测模型，'
  '并在单细胞与空间分辨率上刻画。'),
 ('与近期报道的 SPP1+ 巨噬细胞参与免疫耐药的结论方向一致，提示其可作为潜在探索性靶点',
  '与既往报道的 SPP1+ 巨噬细胞参与免疫抑制的方向一致（Cheng et al., 2021），提示其可作为探索性靶点'),
])
print('177', n, len(p177.text))

# ---- [180] 4.3：补临床外推的边界 ----
p180 = para(180)
n = rep(p180, [(
 '临床上，这意味着对于免疫排除型 UC，靶向髓系/基质屏障或 SPP1+ 巨噬细胞的联合治疗策略可能改善 ICI 应答，值得在前瞻性研究中验证。',
 '临床上，若髓系与基质屏障确为耐药程序的承载者，针对该隔室的联合策略或可改善免疫排除型 UC 的 ICI 应答；'
 '但本研究没有干预数据，也无治疗前后配对样本，这一推断只到“值得在前瞻性研究中检验”为止。')])
print('180', n, len(p180.text))

# ---- [183] 4.4：去元话语 ----
p183 = para(183)
n = rep(p183, [
 ('我们认为本研究对领域的一个方法学提示在于：', '本研究对领域的方法学提示是：'),
 ('我们补充了不含 response 协变量的敏感性分析（见 3.4），外部 AUC 的变化提示批次校正策略对结果的影响。',
  '并补充了不含 response 协变量的敏感性分析（见 3.4），外部 AUC 的变化反映批次校正策略对结果的影响。'),
 ('这一发现提示未来的多中心验证研究应优先保证外部队列的临床数据完整度，并在评估时同时报告“共有特征模型”的性能以供参照。',
  '多中心验证研究因此应优先保证外部队列的临床数据完整度，并在评估时同时报告共有特征模型的性能以供参照。'),
])
print('183', n, len(p183.text))

doc.save(PATH)
print('saved')
