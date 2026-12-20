# -*- coding: utf-8 -*-
"""精简表 1 的注。"""
import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)

HEAD = '注：队列来源与数据构成'

NEW = ('注：IMvigor210[3, 8]的表达矩阵取自 IMvigor210CoreBiologies R 数据包，生物标志物与临床变量取自配套临床表，'
       '298/348 例具可评估应答标签（CR/PR 为应答，SD/PD 为非应答）；'
       'GSE176307[28]、GSE328930（DUTRENEO）[29]与 GSE78220[31]的 n 均指具可评估应答标签者（表达矩阵分别含 88、66 与 27 例）；'
       'GSE135337[20]、GSE171351[22]、GSE169379 与 GSE222315 为单细胞与空间转录组数据，用途见 2.7 与 3.7；'
       'UC_GENOME、TCGA-BLCA[17]与 GSE32894[18]为非 ICI 队列，仅作转录组预后参考。'
       'TCGA-BLCA 共 408 例：382 例有形态学数据，380 例同时具备形态学与生存，406 例具备转录组与可评估生存（3.6 与图 4 使用后者）。')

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
print('ok, table1 note shortened; old/robust check done')
