# -*- coding: utf-8 -*-
import sys
from docx import Document
doc = Document(sys.argv[1])
for i, p in enumerate(doc.paragraphs, start=1):
    if p.text.startswith('在 bulk 转录组层面，膀胱癌 ICI 耐药程序的信号不来自肿瘤上皮') or \
       p.text.startswith('上述配对消融只在训练队列内部完成') or \
       p.text.startswith('机制与形态学分支只提供方向性线索'):
        print('=== P%03d ===' % i)
        print(p.text)
