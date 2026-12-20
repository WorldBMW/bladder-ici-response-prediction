# -*- coding: utf-8 -*-
"""md 同步：pyComBat 敏感性分析、Zenodo DOI 措辞、4.4 引用。"""
from pathlib import Path

MD = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
t = MD.read_text(encoding='utf-8')

PAIRS = [
    ('以保留生物学信号）进行校正。',
     '以保留生物学信号）进行校正。为评估以结局为协变量可能引入的乐观偏倚，'
     '另以不含 response 协变量的设置重复校正，其余参数不变，比较校正后外部 AUC 的变化。'),
    ('并在 Zenodo 归档以获取持久化标识符（DOI），确保结果可完全复现',
     '并已提交 Zenodo 归档，DOI 待分配后补入（见数据可得性声明）'),
    ('（DOI 将在投稿/接收前补全，当前以 DOI pending 占位）',
     '（DOI 待分配，将在接收前补入）'),
    ('（见 3.4 与补充表）', '（见 3.4）'),
]
for old, new in PAIRS:
    c = t.count(old)
    print(c, '×', old[:22])
    assert c == 1, old[:22]
    t = t.replace(old, new)
MD.write_text(t, encoding='utf-8')
print('md synced')
