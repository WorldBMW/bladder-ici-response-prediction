# -*- coding: utf-8 -*-
"""方法部分语言修订（不改事实）：病句、括套括、文献序、表述精度。md | docx"""
import json
import sys
from pathlib import Path
from docx import Document

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
MD = ROOT / 'manuscript_zh_revised_v2.md'

PAIRS = [
    ('之间定量流程的尺度差异', '等不同定量流程造成的尺度差异'),
    ('（Subramanian et al., 2005; Hänzelmann et al., 2013; Barbie et al., 2009）',
     '（Barbie et al., 2009; Hänzelmann et al., 2013; Subramanian et al., 2005）'),
    ('需要如实说明的是', '需说明的是'),
    ('未改以最简模型为主模型的原因是：', '之所以仍以 full_model 为主模型，是因为'),
    ('能够在两个外部队列上完成验证与偏差归因', '能够在两个同癌种外部队列上完成验证与偏差归因'),
    ('（以队列为 batch、以 response 为协变量以保留生物学信号）',
     '（队列为 batch，response 为协变量以保留生物学信号）'),
    ('GigaPath（Xu et al., 2024）（slide-level，20x）、CHIEF（Wang et al., 2024）（10x）与 TiTAN（Ding et al., 2025）（20x）（三者泛癌诊断性能经独立基准评估（Campanella et al., 2025））',
     'GigaPath（Xu et al., 2024；slide-level，20x）、CHIEF（Wang et al., 2024；10x）与 TiTAN（Ding et al., 2025；20x），'
     '三者泛癌诊断性能经独立基准评估（Campanella et al., 2025）'),
    ('TCGA-BLCA（n=408，非 ICI 队列（Cancer Genome Atlas Research Network, 2014），仅作转录组预后参考）',
     'TCGA-BLCA（n=408；非 ICI 队列，Cancer Genome Atlas Research Network, 2014；仅作转录组预后参考）'),
]


def patch_md():
    txt = MD.read_text(encoding='utf-8')
    for old, new in PAIRS:
        c = txt.count(old)
        print(f'  {c} × {old[:32]}')
        txt = txt.replace(old, new)
    MD.write_text(txt, encoding='utf-8')
    print('md ok')


def patch_docx():
    data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
    path = data['data']['document']['content']
    doc = Document(path)
    ps = doc.paragraphs
    for i2, p in enumerate(ps):
        for old, new in PAIRS:
            if old in p.text:
                for r in p.runs:
                    if old in r.text:
                        r.text = r.text.replace(old, new)
                        print(f'  [para {i2}] run-level ok: {old[:26]}')
                        break
                else:
                    print(f'  !! [para {i2}] 跨 run，未替换: {old[:26]}')
    doc.save(path)
    doc = Document(path)
    allt = '\n'.join(x.text for x in doc.paragraphs)
    left = [old[:22] for old, _ in PAIRS if old in allt]
    print('残留未替换:', left)


if sys.argv[1] == 'md':
    patch_md()
else:
    patch_docx()
