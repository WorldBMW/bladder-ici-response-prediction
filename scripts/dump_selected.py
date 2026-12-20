# -*- coding: utf-8 -*-
import sys
from docx import Document

doc = Document(sys.argv[1])
want = [29, 33, 34, 35, 36, 55, 57]
for i, p in enumerate(doc.paragraphs, start=1):
    if i in want:
        print('=== P%03d ===' % i)
        print(p.text)
