# -*- coding: utf-8 -*-
"""补一线适应症撤回半句（引言 P1）。md | docx"""
import json
import sys
from pathlib import Path
from docx import Document

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
MD = ROOT / 'manuscript_zh_revised_v2.md'
ANCHOR = '尿路上皮癌（urothelial carcinoma, UC）'

OLD = '的适应症亦曾获批。'
NEW = '的适应症亦曾获批，后因确证性试验未达主要终点而撤回。'


def patch_md():
    lines = MD.read_text(encoding='utf-8').split('\n')
    n = 0
    for i, ln in enumerate(lines):
        if ln.startswith(ANCHOR):
            assert OLD in ln, 'anchor line missing OLD'
            lines[i] = ln.replace(OLD, NEW)
            n += 1
    assert n == 1, n
    MD.write_text('\n'.join(lines), encoding='utf-8')
    print('md ok')


def patch_docx():
    data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
    path = data['data']['document']['content']
    doc = Document(path)
    hits = [p for p in doc.paragraphs if p.text.startswith(ANCHOR)]
    assert len(hits) == 1, len(hits)
    p = hits[0]
    assert len(p.runs) == 1, len(p.runs)
    assert OLD in p.runs[0].text, p.runs[0].text[-60:]
    p.runs[0].text = p.runs[0].text.replace(OLD, NEW)
    doc.save(path)

    doc = Document(path)
    t = next(x.text for x in doc.paragraphs if x.text.startswith(ANCHOR))
    print('--- 引言 P1 ---')
    print(t)
    print('含撤回表述:', '撤回' in t)


if sys.argv[1] == 'md':
    patch_md()
else:
    patch_docx()
