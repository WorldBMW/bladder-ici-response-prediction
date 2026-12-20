# -*- coding: utf-8 -*-
"""修正：3.2 增量段原为一个段落内含换行，拆为三个独立段落（与原稿分段一致）。"""
from pathlib import Path
import copy
from docx import Document

T = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
doc = Document(str(T))

hits = [p for p in doc.paragraphs if p.text.startswith("为量化各模态的增量价值")]
assert len(hits) == 1
p = hits[0]

parts = [x.strip() for x in p.text.split("\n") if x.strip()]
print("parts:", len(parts))

if len(parts) > 1:
    anchor = p._p
    for part in parts:
        new_p = copy.deepcopy(anchor)
        # 只保留首个 run，写入文本
        runs = new_p.findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}r")
        for r in runs[1:]:
            new_p.remove(r)
        texts = runs[0].findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t")
        for t in texts[1:]:
            runs[0].remove(t)
        # 清除可能残留的 w:br
        for br in runs[0].findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}br"):
            runs[0].remove(br)
        texts[0].text = part
        if texts[0].get("{http://www.w3.org/XML/1998/namespace}space") is None:
            texts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        anchor.addprevious(new_p)
    anchor.getparent().remove(anchor)

doc.save(str(T))
print("ok")
