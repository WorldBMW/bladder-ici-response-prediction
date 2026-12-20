# -*- coding: utf-8 -*-
import json
from pathlib import Path
from docx import Document

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
DOCX = data['data']['document']['content']

ANCHORS = [
    '临床与 TMB 主导',
    'Clinical features and TMB',
    'Running title',
    '背景：',
    '方法：',
    '结果：',
    '结论：',
    '关键词：',
    '其价值更多体现在机制可解释性',
    '3.9 ',
    '本节采用两个非循环检验',
    '程序分与 ICI 应答的直接关联（非循环检验）',
    '单细胞细胞类型定位（GSE135337）',
    '本研究的核心发现可以归为三条判断',
    '第二，本文遇到的',
    '第三，机制与形态学层面的结果都只到方向性证据',
    '应视为方向性提示',
    '在 IMvigor210 的患者级交叉验证中（39 维特征完整',
    'full 模型的外部性能在本研究条件下不具可评估性',
    '机制与形态学分支只提供方向性线索',
    '本文提供的是一套可复现',
]

doc = Document(DOCX)
paras = doc.paragraphs
for a in ANCHORS:
    hits = [i for i, p in enumerate(paras) if a in p.text]
    print('=== %s | hits=%s' % (a, hits[:5]))
    for i in hits[:2]:
        p = paras[i]
        print('  idx=%d style=%s len=%d runs=%d' % (i, p.style.name, len(p.text), len(p.runs)))
        for j, r in enumerate(p.runs[:6]):
            print('    run%d bold=%s text=%r' % (j, r.bold, r.text[:60]))
