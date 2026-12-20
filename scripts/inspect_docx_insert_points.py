"""1) 安全备份当前 revised；2) 用 manuscript_zh.docx 作基线覆盖 revised；
3) 打印 revised 全部标题(带段落索引) + 3.9 全文 + 第4章局限性段落，定位插入点。"""
import shutil
from pathlib import Path
from docx import Document

ROOT = Path(r"g:\predict\bladder-ici-response-prediction\papers")
revised = ROOT / "manuscript_zh_revised.docx"
zh = ROOT / "manuscript_zh.docx"
bak = ROOT / "manuscript_zh_revised_pre20261219_safety.docx"

# 安全备份（若已存在则不覆盖）
if not bak.exists():
    shutil.copyfile(revised, bak)
    print(f"[backup] {revised.name} -> {bak.name}")
else:
    print(f"[backup] 已存在，跳过: {bak.name}")

# 设基线：zh.docx -> revised.docx
shutil.copyfile(zh, revised)
print(f"[baseline] {zh.name} -> {revised.name}")

doc = Document(str(revised))
print(f"\n=== all headings (idx | style | text) ===")
for i, p in enumerate(doc.paragraphs):
    style = (p.style.name or "")
    if style.startswith("Heading"):
        print(f"{i:4d} | {style:10s} | {p.text[:70]}")

# 定位 3.9 与第4章的段落索引范围
print("\n=== locate 3.9 and section 4 boundary ===")
idx_39 = idx_4 = idx_310 = None
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if t.startswith("3.9") and "机制" in t:
        idx_39 = i
    if t.startswith("3.10"):
        idx_310 = i
    if (t == "4 讨论" or t == "4. 讨论") and p.style.name.startswith("Heading 2"):
        idx_4 = i
print(f"3.9 heading idx={idx_39}, 3.10 heading idx={idx_310}, 4 discussion idx={idx_4}")

print("\n=== 3.9 section text (idx 3.9 -> 3.10) ===")
if idx_39 is not None and idx_310 is not None:
    for i in range(idx_39, idx_310):
        print(f"{i:4d} [{doc.paragraphs[i].style.name}] {doc.paragraphs[i].text[:120]}")

print("\n=== section 4 paragraphs (4.x headings + '局限' context) ===")
if idx_4 is not None:
    for i in range(idx_4, min(idx_4 + 60, len(doc.paragraphs))):
        p = doc.paragraphs[i]
        if p.style.name.startswith("Heading") or "局限" in p.text:
            print(f"{i:4d} [{p.style.name}] {p.text[:120]}")
print("DONE")
