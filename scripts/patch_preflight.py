# -*- coding: utf-8 -*-
"""docx 端投稿前整修：摘要压缩、页首字数、3.9 导语与编号、去重复句、图号对调。"""
import json
from docx import Document

ROOT = r'G:\predict\bladder-ici-response-prediction'

ABS = {
    '背景：': '免疫检查点抑制剂（ICI）仅使不足 25% 的晚期尿路上皮癌患者获益。bulk 转录组衍生的免疫与耐药通路程序被广泛用作应答预测标志物，但这些程序在肿瘤微环境中由哪类细胞表达、其样本间变异是否主要反映细胞组成，尚缺乏直接检验。',
    '方法：': '以 IMvigor210（n=298，应答率 22.8%）为训练队列，整合临床、生物标志物与 11 项通路程序共 39 维特征构建 LightGBM 模型，采用患者级嵌套交叉验证；在 GSE176307、GSE328930 与 GSE78220 上做外部验证；以 GSE135337 单细胞定位信号来源并在 GSE169379、GSE222315 重复，辅以 GSE171351 空间转录组、TCGA-BLCA 形态学嵌入与 bulk 谱系 marker 评分。',
    '结果：': '训练集折外 AUC 0.755（95% CI 0.686–0.817）；临床+生物标志物（28 维）判别力相当（0.764）而校准更好（Hosmer–Lemeshow p=0.192 vs 0.040），加入通路程序未提升判别力（DeLong p=0.880，单独建模 AUC 0.509）。信号来源方面，myeloid 程序在巨噬细胞富集（fold=13.5，p=0.006），fibroblast_caf 在 31,886 个肿瘤上皮细胞中不富集（fold=0.033，p=1.000），5 条判据在 3 个单细胞队列方向全一致；bulk 层面耐药程序分与 CAF、髓系评分正相关（ρ=0.69、0.48）、与上皮负相关（ρ=−0.23），控制上皮后仍成立，TCGA-BLCA 方向一致。外部队列缺失 26/39 个特征，full 模型 0.462 为 0 填充产物；形态学嵌入使 TCGA-BLCA 生存模型 C-index 由 0.658 升至 0.736。',
    '结论：': '膀胱癌 ICI 耐药程序的信号主要由髓系与基质细胞承载、肿瘤上皮几乎不承载；样本间程序分差异更多反映细胞组成而非肿瘤细胞状态，这解释了通路程序为何不带来样本级判别力增量。bulk 耐药标志物的解读与建模应受此细胞来源边界约束。',
}

data = json.loads(open(ROOT + r'\scripts\_fetch.json', encoding='utf-8').read())
docx_path = data['data']['document']['content']
doc = Document(docx_path)
ps = doc.paragraphs


def one(pred, tag):
    hits = [p for p in ps if pred(p)]
    assert len(hits) == 1, (tag, len(hits), [h.text[:20] for h in hits])
    return hits[0]


# 1 摘要：run0 为粗体标签，run1 为正文
for label, body in ABS.items():
    p = one(lambda x, k=label: x.text.startswith(k) and len(x.text) > 60, 'abs' + label)
    assert len(p.runs) >= 2, (label, len(p.runs))
    p.runs[0].text = label
    p.runs[1].text = ' ' + body
    for r in p.runs[2:]:
        r._r.getparent().remove(r._r)

# 2 页首字数
p = one(lambda x: '字数与图表' in x.text[:12], 'head')
hit = False
for r in p.runs:
    if '8,700' in r.text:
        r.text = r.text.replace('8,700', '9,700')
        hit = True
assert hit, '8,700 not replaced'

# 3 3.9 导语
p = one(lambda x: x.text.startswith('本节不检验'), 'lead')
old_s = '先以跨谱系阴性对照确定信号来源，再以程序分与应答的直接关联作旁证。'
new_s = '先以程序分与 ICI 应答的直接关联作旁证，再以跨谱系阴性对照确定信号来源。'
assert old_s in p.runs[0].text, p.runs[0].text[-80:]
p.runs[0].text = p.runs[0].text.replace(old_s, new_s)

# 4 (2)→(1)
p = one(lambda x: x.text.startswith('(2) 旁证'), 'p2')
assert '(2) 旁证' in p.runs[0].text
p.runs[0].text = p.runs[0].text.replace('(2) 旁证', '(1) 旁证')

# 5 (1)→(2) + 段末重复句
p = one(lambda x: x.text.startswith('(1) 细胞类型定位'), 'p1')
p.runs[0].text = p.runs[0].text.replace('(1) 细胞类型定位', '(2) 细胞类型定位')
p.runs[0].text = p.runs[0].text.replace('：先给阴性对照结论', '：阴性对照结论')
done = False
for r in p.runs:
    t = r.text
    a = t.find('真正有信息量的是阴性对照')
    if a >= 0:
        b = t.find('从细胞层面确立了信号来源的特异性。', a)
        assert b > a, 'tail end not found'
        b += len('从细胞层面确立了信号来源的特异性。')
        r.text = t[:a] + '（图 5C 给出该阴性对照的表达匹配零分布。）' + t[b:]
        done = True
        break
assert done, 'dup sentence not found'

# 6 图号对调
p = one(lambda x: x.text.startswith('图 7. bulk 层面'), 'cap-bulk')
p.runs[0].text = p.runs[0].text.replace('图 7. bulk 层面', '图 6. bulk 层面')
p = one(lambda x: x.text.startswith('图 6. 空间转录组'), 'cap-spatial')
p.runs[0].text = p.runs[0].text.replace('图 6. 空间转录组', '图 7. 空间转录组')

p = one(lambda x: '（图 7）' in x.text, 'body-fig7')
for r in p.runs:
    if '（图 7）' in r.text:
        r.text = r.text.replace('（图 7）', '（图 6）')

p = one(lambda x: '图 6B 仅展示' in x.text, 'body-6B')
for r in p.runs:
    if '图 6B 仅展示' in r.text:
        r.text = r.text.replace('图 6B 仅展示', '图 7B 仅展示')

doc.save(docx_path)
print('DOCX OK', docx_path)
