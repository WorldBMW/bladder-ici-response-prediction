# -*- coding: utf-8 -*-
import json
from pathlib import Path
from docx import Document

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
DOCX = data['data']['document']['content']

ANCHORS = [
    '空间邻域检验未检出显著隔离',
    '为把通路程序的信号定位到具体细胞类型',
    '(1) 细胞类型定位（GSE135337）',
    '本研究的核心判断是信号来源与判别力来源的分离',
    '机制数据来自非治疗队列',
    '在 bulk 转录组层面，膀胱癌 ICI 耐药程序',
    'S9 TRIPOD',
]

doc = Document(DOCX)
paras = doc.paragraphs
for a in ANCHORS:
    hits = [i for i, p in enumerate(paras) if a in p.text]
    print('=== %s | hits=%s' % (a, hits[:5]))
    for i in hits[:2]:
        p = paras[i]
        print('  idx=%d style=%s len=%d runs=%d' % (i, p.style.name, len(p.text), len(p.runs)))
        for j, r in enumerate(p.runs[:5]):
            print('    run%d bold=%s text=%r' % (j, r.bold, r.text[:70]))
