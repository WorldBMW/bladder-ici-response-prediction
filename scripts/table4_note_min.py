# -*- coding: utf-8 -*-
"""表 4 的注只保留必须说明的口径。"""
import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)

HEAD = '注：TIDE 官方总分'

NEW = ('注：TMB（n=234）与 PD-L1 IC（n=297）的样本量小于 298 系原始字段缺失所致，'
       '其 AUC 在各自可用样本上计算，未作填补；TIDE 一行为其已发表的免疫排斥签名组分（CAF/M2/MDSC 基因集），非官方总分；'
       'full_model 的 95% CI 取自嵌套交叉验证（表 2），其余方法由 1000 次病人级 bootstrap 重采样给出。')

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
print('ok, table4 note -> %d chars' % len(NEW))
