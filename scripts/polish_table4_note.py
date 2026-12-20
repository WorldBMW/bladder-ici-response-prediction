# -*- coding: utf-8 -*-
"""润色表 4 的注。"""
import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)

HEAD = '注：TIDE 官方总分需经其在线工具计算'

NEW = ('注：TIDE 官方总分需经其在线工具计算，本表对比的是其已发表的免疫排斥签名组分（CAF/M2/MDSC 基因集）；'
       'IMPRES 在 log2 标准化表达空间按基因表达比值的均值计算，线性原始表达空间的结果一并列出，'
       '以显示该指标对预处理方式的敏感性。95% CI 由 1000 次病人级 bootstrap 重采样给出；'
       'full_model 的区间取自嵌套交叉验证框架（表 2）。'
       'TMB（n=234）与 PD-L1 IC（n=297）的样本量小于 298，系原始字段缺失所致，其 AUC 在各自可用样本上计算，未作填补。')

hit = 0
for p in doc.paragraphs:
    if p.text.startswith(HEAD):
        runs = [r for r in p.runs if r.text]
        assert runs
        runs[-1].text = NEW
        for r in runs[:-1]:
            r.text = ''
        hit += 1

assert hit == 1, hit
doc.save(path)
print('ok, table4 note rewritten')
