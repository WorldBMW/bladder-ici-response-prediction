# -*- coding: utf-8 -*-
"""括号内容瘦身：删重复数值、压元话语、修基因名笔误。docx|md 双模式。"""
import sys
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph

PAIRS = [
    # 2.3 方法与 3.2 结果重复报告同一组校准数值
    ('（AUC 0.764 vs 0.755）、校准更优（校准斜率 0.627 vs 0.633、HL p=0.192 vs 0.040、ECE 0.052 vs 0.066；补充表 S7），但二者差异不显著（DeLong p=0.880）。',
     '（AUC 0.764 vs 0.755）、校准更优（补充表 S7），但二者差异不显著（DeLong p=0.880）。'),
    # 3.10 编辑动作型元话语
    ('（该图已移除主文，因 Visium 规则网格使最近邻距离近乎常数、检验效能有限；数值随代码仓库一并提供，阴性结论记入 4.5 第 3 条）',
     '（Visium 规则网格使最近邻距离近乎常数，该检验效能有限，故此图未列入主文；数值随代码提供，见 4.5 第 3 条）'),
    # 4.2 重复 3.7 的结果数值
    ('（C-index Δ=+0.078；联合 25 个主成分 LRT p<0.001，df=25；最优单个主成分 LRT p=0.012；该增量系在同一非 ICI 队列内数据驱动筛选后评估）',
     '（增量幅度与检验结果见 3.7；该增量为非 ICI 队列内数据驱动筛选后的探索性估计）'),
    # 基因名笔误
    ('/CD68/CS1R 等', '/CD68/CSF1R 等'),
]

if sys.argv[1] == 'md':
    p = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
    t = p.read_text(encoding='utf-8')
    for old, new in PAIRS:
        c = t.count(old)
        print('md', c, old[:20])
        if c:
            t = t.replace(old, new)
    p.write_text(t, encoding='utf-8')
    raise SystemExit

doc = Document(sys.argv[1])
paras = [Paragraph(c, doc) for c in doc.element.body.iterchildren() if c.tag.endswith('}p')]
for old, new in PAIRS:
    hits = [p for p in paras if old in p.text]
    assert len(hits) == 1, (old[:24], len(hits))
    p = hits[0]
    done = False
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new, 1)
            done = True
            break
    if not done:
        full = ''.join(r.text for r in p.runs)
        p.runs[0].text = full.replace(old, new, 1)
        for r in p.runs[1:]:
            r.text = ''
    print('ok', old[:24])
doc.save(sys.argv[1])
print('docx saved')
