# -*- coding: utf-8 -*-
import re
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8")
z = zipfile.ZipFile(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
x = z.read("word/document.xml").decode("utf8")
print("blip 数:", len(re.findall("a:blip", x)))
print("rIds:", sorted(set(re.findall(r'r:embed="(rId\d+)"', x))))
rels = z.read("word/_rels/document.xml.rels").decode("utf8")
for m in re.finditer(r'Id="(rId\d+)"[^>]*Target="(media/[^"]+)"', rels):
    print("  ", m.group(1), m.group(2))
