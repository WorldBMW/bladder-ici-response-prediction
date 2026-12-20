# -*- coding: utf-8 -*-
"""补写 TCGA-BLCA 跨队列重复段（md | docx）。"""
import copy
import json
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
MD = ROOT / 'manuscript_zh_revised_v2.md'

ANCHOR = '**bulk 层面的谱系一致性（IMvigor210，n=348）。**'
LABEL = '跨队列重复（TCGA-BLCA，n=408）。'
BODY = (
    '同一评分在非 ICI 队列 TCGA-BLCA（n=408）上重复，方向与 IMvigor210 一致：内皮 ρ=0.49、CAF 0.49、'
    'SPP1+ 巨噬细胞 0.22、髓系 0.18、B/浆细胞 0.19，上皮 ρ=−0.10（p<0.05）；T 细胞 0.06（p=0.21）未达显著。'
    '控制上皮评分后，内皮（偏相关 r=0.50）、CAF（0.50）、SPP1+ 巨噬细胞（0.26）与髓系（0.18）仍显著'
    '（p≤2×10⁻⁴）。两个队列间强度有别（髓系在 TCGA 明显偏弱、T 细胞在 TCGA 不显著），但方向一致，'
    '说明耐药程序与间质/髓系富集的同向关系是组织构成的属性，不依赖 ICI 治疗背景。'
)


def patch_md():
    lines = MD.read_text(encoding='utf-8').split('\n')
    shutil.copyfile(MD, str(MD) + '.bak_tcga')
    hit = [i for i, ln in enumerate(lines) if ln.startswith(ANCHOR)]
    assert len(hit) == 1, hit
    assert not any(LABEL in ln for ln in lines), 'already patched'
    lines.insert(hit[0] + 1, '')
    lines.insert(hit[0] + 2, '**' + LABEL + '**' + BODY)
    MD.write_text('\n'.join(lines), encoding='utf-8')
    print('MD OK')


def patch_docx():
    data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
    docx_path = data['data']['document']['content']
    doc = Document(docx_path)
    hits = [p for p in doc.paragraphs if p.text.startswith('bulk 层面的谱系一致性')]
    assert len(hits) == 1, len(hits)
    p = hits[0]
    assert not any(LABEL in x.text for x in doc.paragraphs), 'already patched'
    new_el = copy.deepcopy(p._p)
    p._p.addnext(new_el)
    np = Paragraph(new_el, p._parent)
    np.runs[0].text = LABEL
    np.runs[0].bold = True
    for r in list(np.runs)[1:]:
        r._r.getparent().remove(r._r)
    rb = np.add_run(BODY)
    rb.bold = False
    doc.save(docx_path)
    print('DOCX OK', docx_path)


if sys.argv[1] == 'md':
    patch_md()
else:
    patch_docx()
