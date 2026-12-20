# -*- coding: utf-8 -*-
import os
import sys
import time
from pathlib import Path

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
F = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
print("mtime", time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(F))), "size", F.stat().st_size)
d = Document(str(F))
for k, t in enumerate(d.tables):
    h = [c.text.strip() for c in t.rows[0].cells]
    print(k, len(t.rows), "x", len(h), h)
