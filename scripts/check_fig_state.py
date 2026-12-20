"""核对 docx 内嵌图是否与 Manuscript_Figures 同名文件一致，并打印图题注。"""
import hashlib
import sys
import zipfile
from pathlib import Path
from docx import Document

p = Path(sys.argv[1])
MF = Path(r"G:\predict\bladder-ici-response-prediction\papers\Manuscript_Figures")
h = lambda b: hashlib.md5(b).hexdigest()
want = {f: h((MF / f).read_bytes()) for f in [
    "Figure2_calibration.png", "Figure4_survival.png", "Figure8_subgroup_forest.png"]}
with zipfile.ZipFile(p) as z:
    media = {n: h(z.read(n)) for n in z.namelist() if n.startswith("word/media/")}
for f, v in want.items():
    print(f, "MATCH" if v in media.values() else "MISSING")
d = Document(str(p))
print("inline shapes:", len(d.inline_shapes))
for pr in d.paragraphs:
    t = pr.text.strip()
    if t.startswith("图 2.") or t.startswith("图 3."):
        print("CAP:", t[:150])
