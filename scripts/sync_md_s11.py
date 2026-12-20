# -*- coding: utf-8 -*-
"""md 同步：S11 基因清单移表。"""
import re
from pathlib import Path

MD = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
t = MD.read_text(encoding='utf-8')

pat = r'取该谱系 4–9 个经典标志基因（[^）]*）'
n = len(re.findall(pat, t))
print('正文括号命中', n)
assert n == 1
t = re.sub(pat, '取该谱系 4–9 个经典标志基因（各谱系基因清单见补充表 S11）', t)

old = 'S11 谱系 marker 富集评分定义与相关/偏相关结果（lineage_marker_scores.csv、lineage_program_correlation.csv）'
new = ('S11 谱系 marker 富集评分的基因清单与相关/偏相关结果（lineage_marker_genes.csv、'
       'lineage_marker_scores.csv、lineage_program_correlation.csv）')
print('条目命中', t.count(old))
assert t.count(old) == 1
t = t.replace(old, new)

note_old = '只做方向性推断（补充表 S11）。'
print('末句命中', t.count(note_old))
t = t.replace(note_old, '只做方向性推断（偏相关结果见补充表 S11）。')

MD.write_text(t, encoding='utf-8')
print('md synced')
