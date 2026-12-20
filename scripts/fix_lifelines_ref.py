# -*- coding: utf-8 -*-
"""修正 lifelines 文献（DOI/年份/卷页/作者）并在正文补 [19]；同时可用于 docx 与 md。"""
import sys
import shutil
from pathlib import Path

OLD_REF = '19. Davidson-Pilon C, Kalderstam J, et al. lifelines: survival analysis in Python. J Open Source Softw. (2021) 6:2978. doi: 10.21105/joss.02978'
NEW_REF = '19. Davidson-Pilon C. lifelines: survival analysis in Python. J Open Source Softw. (2019) 4(40):1317. doi: 10.21105/joss.01317'
OLD_TXT = '生存分析使用 lifelines 实现。'
NEW_TXT = '生存分析使用 lifelines 实现[19]。'

path = Path(sys.argv[1])
if path.suffix == '.docx':
    from docx import Document
    from docx.text.paragraph import Paragraph
    shutil.copyfile(path, str(path) + '.bak_lifelines')
    d = Document(str(path))
    ch = list(d.element.body)
    hits = 0
    for el in ch:
        if not el.tag.endswith('}p'):
            continue
        par = Paragraph(el, d)
        t = par.text
        if t.strip() == OLD_REF or t.strip().startswith('19. Davidson-Pilon'):
            par.runs[0].text = NEW_REF
            for r in par.runs[1:]:
                r.text = ''
            hits += 1
            print('ref fixed:', par.text)
        elif OLD_TXT in t:
            # 逐 run 替换
            for r in par.runs:
                if OLD_TXT in r.text:
                    r.text = r.text.replace(OLD_TXT, NEW_TXT)
                    hits += 1
                    print('text fixed')
                    break
    d.save(str(path))
    print('hits', hits)
else:
    s = path.read_text(encoding='utf-8')
    shutil.copyfile(path, str(path) + '.bak_lifelines')
    assert OLD_REF in s, 'ref line not found'
    s = s.replace(OLD_REF, NEW_REF).replace(OLD_TXT, NEW_TXT)
    path.write_text(s, encoding='utf-8')
    print('md updated')
