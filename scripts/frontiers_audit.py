# -*- coding: utf-8 -*-
"""审计：正文数字引用分布 + docx 段落结构（为 Frontiers author-year 转换做准备）"""
import json
import re
from pathlib import Path

from docx import Document

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
MD = ROOT / "manuscript_zh_revised_v2.md"
DOCX = ROOT / "papers" / "manuscript_zh_revised_v2.docx"

text = MD.read_text(encoding="utf-8")
lines = text.splitlines()

pat = re.compile(r"\[\d+(?:\s*[,，\-–]\s*\d+)*\]")
hits = []
for i, ln in enumerate(lines, 1):
    for m in pat.finditer(ln):
        hits.append({"line": i, "token": m.group(0)})

doc = Document(DOCX)
paras = doc.paragraphs
ref_start = None
for idx, p in enumerate(paras):
    if p.text.strip().startswith("参考文献"):
        ref_start = idx
        break

ref_paras = []
if ref_start is not None:
    for p in paras[ref_start + 1 :]:
        t = p.text.strip()
        if not t:
            continue
        if t.startswith("补充材料") or t.startswith("以下图表"):
            break
        ref_paras.append({"idx": paras.index(p), "n_runs": len(p.runs), "head": t[:40]})

# 正文含数字引用的段落，检查是否单 run
body_hit_paras = []
for idx, p in enumerate(paras):
    if ref_start is not None and idx >= ref_start:
        continue
    if pat.search(p.text):
        body_hit_paras.append(
            {"idx": idx, "n_runs": len(p.runs), "text": p.text[:60], "tokens": pat.findall(p.text)}
        )

summary = {
    "md_citation_hits": len(hits),
    "md_citation_tokens_sample": hits[:10],
    "docx_paragraphs": len(paras),
    "docx_ref_start_idx": ref_start,
    "docx_ref_count": len(ref_paras),
    "docx_ref_run_stats": sorted({r["n_runs"] for r in ref_paras}),
    "docx_ref_first3": ref_paras[:3],
    "docx_body_hit_paragraphs": len(body_hit_paras),
    "docx_body_hit_samples": body_hit_paras[:12],
    "docx_tables": len(doc.tables),
    "docx_inline_shapes": len(doc.inline_shapes),
}
print(json.dumps(summary, ensure_ascii=False, indent=1))
