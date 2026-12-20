"""比对 papers/ 下各中文 docx：章节标题列表 + 图片数量 + 关键内容命中，
用于判断哪个是含「第二章替换+删图」的最新基线。"""
import sys
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn

ROOT = Path(r"g:\predict\bladder-ici-response-prediction\papers")
files = ["manuscript_zh_revised.docx", "manuscript_zh.docx", "manuscript_zh copy.docx"]

# 关键词：用于判断第二章是否已替换、图是否已删
KW_CHAP2 = ["第二章", "2 结果", "3 讨论", "4 方法", "局限性"]
KW_DEL_FIG = ["图5", "图 5", "图7", "图 7", "图8", "图 8", "SF1", "SF2", "SF3"]
# 新增复现内容应还没出现，作为负对照
KW_NEW = ["去卷积", "GSE169379", "GSE222315", "NNLS"]


def headings(doc):
    hs = []
    for p in doc.paragraphs:
        style = (p.style.name or "").lower()
        txt = p.text.strip()
        if txt and ("heading" in style or "标题" in style):
            hs.append(f"[{p.style.name}] {txt[:60]}")
    return hs


def n_images(doc):
    return len(doc.inline_shapes)


for fn in files:
    p = ROOT / fn
    if not p.exists():
        print(f"== {fn}: 不存在 =="); continue
    doc = Document(str(p))
    print(f"\n========== {fn} ({round(p.stat().st_size/1_000_000,2)} MB) ==========")
    print(f"inline images: {n_images(doc)}  | paragraphs: {len(doc.paragraphs)}")
    hs = headings(doc)
    print(f"headings ({len(hs)}):")
    for h in hs[:30]:
        print("   ", h)
    full = "\n".join(par.text for par in doc.paragraphs)
    print("keyword hits:")
    for kw in KW_CHAP2 + KW_DEL_FIG + KW_NEW:
        c = full.count(kw)
        if c:
            print(f"   '{kw}': {c}")
print("\nDONE")
