"""打印 3.9 (133-142) 和 4.5 (180-191) 的完整正文，用于匹配风格与定位第3条局限。"""
from docx import Document
from pathlib import Path
doc = Document(str(Path(r"g:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised.docx")))
ps = doc.paragraphs
print("===== 3.9 FULL (idx 133-142) =====")
for i in range(133, 143):
    print(f"\n[{i}] {ps[i].text}")
print("\n\n===== 4.5 FULL (idx 180-191) =====")
for i in range(180, 192):
    print(f"\n[{i}] {ps[i].text}")
print("\nDONE")
