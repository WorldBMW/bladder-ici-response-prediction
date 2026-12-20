# -*- coding: utf-8 -*-
"""补充材料：S15/S17 题注补管线口径说明。"""
from docx import Document

path = r'G:\predict\bladder-ici-response-prediction\papers\Supplementary_Tables_zh.docx'
doc = Document(path)

def text(p):
    return ''.join(r.text for r in p.runs)

done = []
for p in doc.paragraphs:
    t = text(p)
    if t.startswith('补充表 S15.') and '管线' not in t:
        p.add_run('本题注统辖三张表：依次为 (a) 特征块消融、(b) 配对 Bootstrap 增量、(c) 外部归因与组成校正残差。其中 (c) 来自归因管线（results/metrics/r3_combat_attribution.csv），与正文 3.4 及补充表 S17 的建模管线（results/metrics/external_validation_combat_comparison.csv)不是同一分析，数值不可互换解读。')
        done.append('S15')
    if t.startswith('补充表 S17.') and 'cov=response' not in t:
        p.add_run('表中 pyComBat 校正均以 response 为结局协变量（cov=response）；不含该协变量的敏感性结果与另一套归因管线数值见补充表 S15(c)，不可与本表互换。')
        done.append('S17')

assert done == ['S15', 'S17'], done
doc.save(path)
print('supp ok', done)
