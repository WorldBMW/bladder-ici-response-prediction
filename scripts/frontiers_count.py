# -*- coding: utf-8 -*-
"""统计正文汉字量，并列出 docx 中需要改动的段落（关键词、声明、SF/ST、表题）"""
import json
import re
from pathlib import Path

from docx import Document

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
MD = ROOT / "manuscript_zh_revised_v2.md"
DOCX = ROOT / "papers" / "manuscript_zh_revised_v2.docx"

text = MD.read_text(encoding="utf-8")
han = re.compile(r"[\u4e00-\u9fff]")

i_intro = text.index("## 1. 引言")
i_stmt = text.index("## 声明")
body = text[i_intro:i_stmt]
abs_start = text.index("## 摘要")
abs_end = text.index("---", abs_start)
abstract = text[abs_start:abs_end]

stats = {
    "body_han_chars": len(han.findall(body)),
    "body_est_en_words": round(len(han.findall(body)) * 0.6),
    "abstract_han_chars": len(han.findall(abstract)),
    "abstract_est_en_words": round(len(han.findall(abstract)) * 0.6),
    "total_han_chars": len(han.findall(text)),
}

doc = Document(DOCX)
paras = doc.paragraphs
keys = ("关键词", "伦理声明", "作者贡献", "资助（", "利益冲突", "数据可得性", "致谢", "补充材料（Supplementary", "参考文献", "Running title", "通讯作者")
hits = {}
for idx, p in enumerate(paras):
    t = p.text.strip()
    if not t:
        continue
    for k in keys:
        if t.startswith(k) or (k in t and len(t) < 120):
            hits.setdefault(k, []).append({"idx": idx, "n_runs": len(p.runs), "text": t[:50]})

sft = []
for idx, p in enumerate(paras):
    if re.search(r"SF\d|ST\d", p.text):
        sft.append({"idx": idx, "n_runs": len(p.runs), "text": p.text[:70]})

print(json.dumps({"stats": stats, "key_paras": hits, "sf_st_paras": len(sft), "sf_st_sample": sft[:6]}, ensure_ascii=False, indent=1))
