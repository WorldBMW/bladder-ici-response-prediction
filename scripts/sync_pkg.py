# -*- coding: utf-8 -*-
"""核对文档内嵌图与投稿包图件是否一致，并同步补充材料到投稿包。"""
import hashlib
import shutil
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
DOC = ROOT / "papers" / "manuscript_zh.docx"
PKG = ROOT / "papers" / "Frontiers_in_Oncology"

with zipfile.ZipFile(DOC) as z:
    media = [n for n in z.namelist() if n.startswith("word/media/")]

emb = []
with zipfile.ZipFile(DOC) as z:
    for n in media:
        emb.append((n, hashlib.md5(z.read(n)).hexdigest()))

figs = {}
for p in sorted((PKG / "Figures").glob("Figure*.png")):
    figs[p.name] = hashlib.md5(p.read_bytes()).hexdigest()

print("内嵌图件数:", len(emb))
for n, h in emb:
    print("  ", n, h)
print("投稿包图件:")
for k, v in figs.items():
    print("  ", k, v)

hs = set(v for _, v in emb)
for k, v in figs.items():
    print(("MATCH " if v in hs else "DIFF  "), k)

shutil.copyfile(ROOT / "papers" / "Supplementary_Tables_zh.docx",
                PKG / "Supplementary" / "Supplementary_Tables_zh.docx")
print("补充材料已同步到投稿包")
