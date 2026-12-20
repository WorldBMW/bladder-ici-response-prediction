# -*- coding: utf-8 -*-
"""标题去冒号：docx + md。"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph

PAIRS = [
    ('髓系与基质细胞而非肿瘤上皮承载膀胱癌 ICI 耐药程序信号：对 bulk 转录组应答预测的机制解释',
     '髓系与基质细胞而非肿瘤上皮承载膀胱癌 ICI 耐药程序信号'),
    ('2.3 应答预测建模：训练队列与内部验证', '2.3 应答预测建模与内部验证'),
    ('3.9 信号来源定位：耐药程序由髓系与基质细胞承载，肿瘤上皮不承载',
     '3.9 耐药程序由髓系与基质细胞承载，肿瘤上皮不承载'),
    ('3.10 空间转录组：屏障-免疫关系的空间格局', '3.10 空间转录组中的屏障-免疫格局'),
    ('4.4 方法学贡献：外部泛化偏差的归因', '4.4 外部泛化偏差归因的方法学贡献'),
]

if sys.argv[1] == 'md':
    p = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
    t = p.read_text(encoding='utf-8')
    for old, new in PAIRS:
        c = t.count(old)
        assert c == 1, (old[:20], c)
        t = t.replace(old, new)
    p.write_text(t, encoding='utf-8')
    print('md ok')
    raise SystemExit

doc = Document(sys.argv[1])
paras = [Paragraph(c, doc) for c in doc.element.body.iterchildren() if c.tag.endswith('}p')]

for old, new in PAIRS:
    hits = [p for p in paras if p.text.strip() == old or p.text.strip().startswith(old)]
    assert len(hits) == 1, (old[:20], len(hits))
    p = hits[0]
    done = False
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new, 1)
            done = True
            break
    if not done:
        full = ''.join(r.text for r in p.runs)
        assert old in full, old[:20]
        p.runs[0].text = full.replace(old, new, 1)
        for r in p.runs[1:]:
            r.text = ''
    print('ok', old[:22])

doc.save(sys.argv[1])
print('docx saved')

# 复查
doc2 = Document(sys.argv[1])
bad = [Paragraph(c, doc2).text for c in doc2.element.body.iterchildren()
       if c.tag.endswith('}p') and Paragraph(c, doc2).style.name.startswith('Heading')
       and ('：' in Paragraph(c, doc2).text or ':' in Paragraph(c, doc2).text)]
print('剩余含冒号标题:', bad)
