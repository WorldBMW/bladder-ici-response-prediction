# -*- coding: utf-8 -*-
"""全文括号修整：相邻括号合并、嵌套括号拆解、一处与表注重复的定义删除。"""
import sys
from docx import Document
from docx.text.paragraph import Paragraph

PATH = sys.argv[1]
doc = Document(PATH)
paras = [Paragraph(c, doc) for c in doc.element.body.iterchildren() if c.tag.endswith('}p')]

PAIRS = [
    # 相邻括号合并
    ('（ssGSEA）（Barbie et al., 2009', '（ssGSEA；Barbie et al., 2009'),
    ('（Johnson et al., 2007）（队列为 batch', '（Johnson et al., 2007；队列为 batch'),
    ('（Thakur et al., 2026）（IUCompPath/TRACE', '（Thakur et al., 2026；IUCompPath/TRACE'),
    ('（Sjödahl et al., 2012）（n=308', '（Sjödahl et al., 2012；n=308'),
    ('与分级（grade）（三者在 TCGA-BLCA', '与分级（grade；三者在 TCGA-BLCA'),
    ('（Lai et al., 2021）（7 例患者', '（Lai et al., 2021；7 例患者'),
    ('（Gouin et al., 2021）（10x Visium', '（Gouin et al., 2021；10x Visium'),
    ('（SHapley Additive exPlanations）（Lundberg and Lee, 2017）',
     '（SHapley Additive exPlanations；Lundberg and Lee, 2017）'),
    ('（DeLong et al., 1988）（midrank', '（DeLong et al., 1988；midrank'),
    ('（IDI，近似正态检验）（Pencina et al., 2008）',
     '（IDI，近似正态检验；Pencina et al., 2008）'),
    ('（DeLong / NRI / IDI）（n=298', '（DeLong / NRI / IDI；n=298'),
    ('（AUC 及 95% CI）（对应 results/', '（AUC 及 95% CI；对应 results/'),
    ('（TCGA-BLCA，n=380）（对应 results/', '（TCGA-BLCA，n=380；对应 results/'),
    ('（前 5 项）（对应 results/', '（前 5 项；对应 results/'),
    ('（p 0.046/0.002/0.002）（补充表 S10）', '（p 0.046/0.002/0.002；补充表 S10）'),
    ('（0.716）（补充图 S6、表 7）', '（0.716；补充图 S6、表 7）'),
    # 嵌套括号拆解
    ('与经验 p 值（p=(更极端置换次数+1)/(总置换次数+1)）。',
     '与经验 p 值；经验 p 值按（更极端置换次数+1）/（总置换次数+1）计算。'),
    ('（TIDE-exclusion，ssGSEA；（Jiang et al., 2018））',
     '（TIDE-exclusion，ssGSEA；Jiang et al., 2018）'),
    ('（（Mariathasan et al., 2018））', '（Mariathasan et al., 2018）'),
    ('（（Auslander et al., 2018））', '（Auslander et al., 2018）'),
    ('p 为 500 次置换的经验 p（(k+1)/(501)）。', 'p 为 500 次置换的经验 p，按（k+1）/501 计算。'),
    # 与表 1 表注重复的应答定义
    ('（n=348，其中 298 例具有可评估应答标签；CR/PR 定义为应答、SD/PD 为非应答，应答率 22.8%）',
     '（n=348，298 例可评估，应答率 22.8%）'),
]

single = merged = 0
for old, new in PAIRS:
    hits = [p for p in paras if old in p.text]
    assert len(hits) == 1, (old[:24], len(hits))
    p = hits[0]
    done = False
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new, 1)
            done = True
            single += 1
            break
    if not done:
        full = ''.join(r.text for r in p.runs)
        p.runs[0].text = full.replace(old, new, 1)
        for r in p.runs[1:]:
            r.text = ''
        merged += 1
    print('ok', old[:26])

doc.save(PATH)
print(f'saved  single={single} merged={merged}')
