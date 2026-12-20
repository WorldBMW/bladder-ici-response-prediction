# -*- coding: utf-8 -*-
"""表 1 的注只保留必须说明的口径。"""
import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)

HEAD = '注：IMvigor210'

NEW = ('注：应答者定义为 CR/PR，SD/PD 记为非应答。GSE176307 与 GSE328930 的 n 指具可评估应答标签的样本'
       '（两者的表达矩阵分别含 88 与 66 例）。TCGA-BLCA 共 408 例：382 例有形态学数据，380 例同时具备形态学与生存，'
       '406 例具备转录组与可评估生存，3.6 与图 4 使用 406 例。')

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
print('ok, table1 note -> %d chars' % len(NEW))
