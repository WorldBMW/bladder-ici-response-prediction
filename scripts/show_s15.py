from docx import Document
p = r'G:\predict\bladder-ici-response-prediction\papers\Supplementary_Tables_zh.docx'
doc = Document(p)
want = False
for i, para in enumerate(doc.paragraphs):
    t = para.text.strip()
    if t.startswith('补充表 S15'):
        want = True
        print('HEAD:', t[:300]); continue
    if want and t and not t.startswith('补充表 S16'):
        print('  ', t[:200])
    if t.startswith('补充表 S16'):
        break
