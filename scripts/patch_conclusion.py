# -*- coding: utf-8 -*-
"""删结论末段（自我定位+免责），把可复现陈述并入前一段。md | docx"""
import copy
import json
import re
import sys
from pathlib import Path
from docx import Document

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
MD = ROOT / 'manuscript_zh_revised_v2.md'
OLD_TAIL = '因果地位或临床效用。'
NEW_TAIL = '因果地位或临床效用；正文报告的每个数值均对应随附的指标文件，可独立复核。'


def patch_md():
    txt = MD.read_text(encoding='utf-8')
    assert txt.count(OLD_TAIL) == 1
    txt = txt.replace(OLD_TAIL, NEW_TAIL)
    start = txt.index('本文的产出是把')
    end = txt.index('前瞻性大队列回答。', start)
    end = txt.index('\n', end)
    txt = txt[:start] + txt[end + 1:]
    # 清理可能出现的连续空行
    txt = re.sub(r'\n{3,}', '\n\n', txt)
    MD.write_text(txt, encoding='utf-8')
    print('md ok; 主体段尾:', NEW_TAIL[-30:])


def patch_docx():
    data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
    path = data['data']['document']['content']
    doc = Document(path)
    ps = doc.paragraphs

    p3 = next(p for p in ps if p.text.startswith('机制与形态学分支只提供方向性线索'))
    done = False
    for r in p3.runs:
        if OLD_TAIL in r.text:
            r.text = r.text.replace(OLD_TAIL, NEW_TAIL)
            done = True
            break
    if not done:
        # 跨 run：定位含“因果地位或临床效用”的 run
        for r in p3.runs:
            if '因果地位或临床效用。' in r.text:
                r.text = r.text.replace('因果地位或临床效用。', NEW_TAIL[5:])
                done = True
                break
    assert done, [r.text[-30:] for r in p3.runs]
    print('p3 patched:', NEW_TAIL[-20:] in p3.text)

    p4 = next(p for p in ps if p.text.startswith('本文的产出是把'))
    p4._p.getparent().remove(p4._p)

    doc.save(path)
    doc = Document(path)
    ps = doc.paragraphs
    i5 = next(i for i, p in enumerate(ps) if p.style.name.startswith('Heading') and p.text.strip().startswith('5. 结论'))
    for i in range(i5, i5 + 6):
        p = ps[i]
        print(f'--- {i} [{p.style.name}] {len(re.findall(chr(91) + chr(92) + "u4e00-" + chr(92) + "u9fff" + chr(93), p.text))} 字')
        print(p.text)


if sys.argv[1] == 'md':
    patch_md()
else:
    patch_docx()
