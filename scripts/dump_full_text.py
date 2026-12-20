import sys
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

path = sys.argv[1]
out = sys.argv[2]
doc = Document(path)

lines = []
body = doc.element.body
idx = 0
for child in body.iterchildren():
    tag = child.tag.split('}')[-1]
    if tag == 'p':
        p = Paragraph(child, doc)
        txt = p.text.strip()
        style = p.style.name if p.style is not None else ''
        # 段内是否有图片
        has_img = bool(child.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/main}blip'))
        mark = ' [图片]' if has_img else ''
        if txt or has_img:
            lines.append('[%03d][%s] %s%s' % (idx, style, txt, mark))
        idx += 1
    elif tag == 'tbl':
        t = Table(child, doc)
        lines.append('[TBL rows=%d cols=%d] %s' % (len(t.rows), len(t.columns), t.rows[0].cells[0].text.strip()[:40] if t.rows else ''))
        idx += 1

open(out, 'w', encoding='utf-8').write('\n'.join(lines))
print('paras=%d chars=%d' % (idx, sum(len(l) for l in lines)))
