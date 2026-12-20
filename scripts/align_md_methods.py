# -*- coding: utf-8 -*-
"""md 补丁：三处与 docx 对齐。"""
from pathlib import Path

MD = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
txt = MD.read_text(encoding='utf-8')

PAIRS = [
    ('（ssGSEA；Subramanian et al., 2005; Hänzelmann et al., 2013; Barbie et al., 2009）',
     '（ssGSEA；Barbie et al., 2009; Hänzelmann et al., 2013; Subramanian et al., 2005）'),
    ('（Johnson et al., 2007；以队列为 batch、以 response 为协变量以保留生物学信号）',
     '（Johnson et al., 2007；队列为 batch，response 为协变量以保留生物学信号）'),
    ('（Ding et al., 2025；20x；三者泛癌诊断性能经独立基准评估，Campanella et al., 2025）',
     '（Ding et al., 2025；20x），三者泛癌诊断性能经独立基准评估（Campanella et al., 2025）'),
]
for old, new in PAIRS:
    c = txt.count(old)
    print(c, '×', old[:30])
    assert c == 1, old[:30]
    txt = txt.replace(old, new)
MD.write_text(txt, encoding='utf-8')
print('md aligned')
