import sys
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_LINE_SPACING

path = sys.argv[1]
doc = Document(path)

paras = list(doc.paragraphs)
start = None
for i, p in enumerate(paras):
    if p.text.strip() == '4.5 局限性':
        start = i
        break
if start is None:
    print('ABORT: heading not found')
    sys.exit(1)

end = len(paras)
for j in range(start + 1, len(paras)):
    if paras[j].text.strip().startswith('4.6'):
        end = j
        break

section = paras[start + 1:end]
if len(section) != 5:
    print('ABORT: section paragraphs = %d' % len(section))
    sys.exit(1)

for p in section:
    pf = p.paragraph_format
    # 去掉列表式缩进（left/18pt），改为与正文一致的 24pt 首行缩进
    pf.left_indent = None
    pf.right_indent = None
    pf.first_line_indent = Pt(24)
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(10)
    for r in p.runs:
        r.font.size = Pt(12)
        r.font.bold = False
        r.font.name = 'Arial'

doc.save(path)
print('OK formatted %d paragraphs' % len(section))
