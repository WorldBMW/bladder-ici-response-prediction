"""扫描全稿所有 '图 N' / '图N' 引用，确定主图最大编号，避免新图冲突。"""
import re
from docx import Document
from pathlib import Path
doc = Document(str(Path(r"g:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised.docx")))
full = "\n".join(p.text for p in doc.paragraphs)
# 匹配 图 5 / 图5 / 图 6B 等
nums = set()
for m in re.finditer(r"图\s*(\d+)", full):
    nums.add(int(m.group(1)))
print("主图编号引用:", sorted(nums))
# SF 编号
sf = set(re.findall(r"SF\s*(\d+)", full))
print("SF 编号引用:", sorted(sf, key=int))
# 统计内嵌图
print("inline images:", len(doc.inline_shapes))
print("DONE")
