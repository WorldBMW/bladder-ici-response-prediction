from docx import Document
p = r'G:\predict\bladder-ici-response-prediction\papers\Supplementary_Tables_zh.docx'
doc = Document(p)
n = 0
for para in doc.paragraphs:
    t = para.text.strip()
    if not t:
        continue
    if t.startswith('补充表') or t.startswith('Table S') or t.startswith('S1'):
        print(t[:90])
        n += 1
print('--- tables:', len(doc.tables), 'headings:', n)
