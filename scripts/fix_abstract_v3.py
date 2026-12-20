# -*- coding: utf-8 -*-
"""摘要第三轮压缩：锁定主方向，逐句对应已核实的证据。"""
import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)

A = [
 '背景： 免疫检查点抑制剂（ICI）仅使不足 25% 的晚期尿路上皮癌患者获益。bulk 转录组耐药程序被广泛用作应答预测标志物，但其细胞来源尚未被直接检验。',
 '方法： 以 IMvigor210（n=298）训练 39 维临床、生物标志物与通路程序模型并行患者级嵌套交叉验证，用 DeLong、NRI 与 IDI 检验 11 项通路程序的增量；在 GSE176307、GSE328930 与 GSE78220 上量化字段缺失对 AUC 的影响，并以三个单细胞队列定位信号来源。',
 '结果： 通路程序未带来可检出的增量：折外 AUC 0.755，与 28 维临床+生物标志物模型的 0.764 相当（DeLong p=0.880），仅用通路程序建模 0.509。fibroblast_caf 在 31,886 个肿瘤上皮细胞中不富集（fold=0.033），三个单细胞队列一致；myeloid 在巨噬细胞富集（fold=13.5），但该基因集即髓系标志基因，仅作方向性证据；bulk 层面程序分与 CAF、髓系评分正相关（ρ=0.69、0.48）。外部队列缺失 26/39 个特征，0.462 系 0 填充伪影，共有特征的 0.741 亦非迁移成功。',
 '结论： 耐药程序的 bulk 信号不来自肿瘤上皮而随髓系与基质细胞含量升高，样本间差异更多反映细胞组成而非肿瘤细胞状态；以通路程序为输入的模型不应被期望提供超出临床与生物标志物的信息。',
]

k = 0
for p in doc.paragraphs:
    t = ''.join(r.text for r in p.runs)
    if t.startswith(('背景：', '方法：', '结果：', '结论：')):
        assert p.runs
        p.runs[0].text = A[k]
        for r in p.runs[1:]:
            r.text = ''
        k += 1
assert k == 4, k
doc.save(path)
print('abstract v3 chars', sum(len(s) for s in A))
