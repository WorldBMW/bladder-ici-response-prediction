# -*- coding: utf-8 -*-
import re
from docx import Document

doc = Document(r'G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx')
for p in doc.paragraphs:
    if p.text.startswith('7. **') or '**' in p.text:
        print('STAR:', repr(p.text[:70]))
        print('  runs:', [r.text[:25] for r in p.runs])
