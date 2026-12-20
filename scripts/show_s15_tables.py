from docx import Document
p = r'G:\predict\bladder-ici-response-prediction\papers\Supplementary_Tables_zh.docx'
doc = Document(p)
for ti, t in enumerate(doc.tables):
    rows = []
    for r in t.rows:
        cells = []
        for c in r.cells:
            v = c.text.strip().replace('\n', ' ')
            if not cells or cells[-1] != v:
                cells.append(v)
        rows.append(' | '.join(cells)[:180])
    txt = '\n'.join(rows)
    if '残差' in txt or 'LIBRARY' in txt.upper() or '文库' in txt:
        print('=== TABLE', ti, 'rows', len(t.rows))
        print(txt[:1800])
        print()
