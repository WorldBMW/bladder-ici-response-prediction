"""验证：重新打开保存后的 docx，检查 3.9 新内容位置与 4.5 改写结果。"""
from docx import Document
from pathlib import Path
doc = Document(str(Path(r"g:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised.docx")))
ps = doc.paragraphs

# 找 3.9 / 3.10 标题索引
i39 = i310 = None
for i, p in enumerate(ps):
    t = p.text.strip()
    if t.startswith("3.9") and "机制" in t: i39 = i
    if t.startswith("3.10"): i310 = i
print(f"3.9 idx={i39}, 3.10 idx={i310}, 之间段数={i310-i39-1}")
print("--- 3.9 -> 3.10 之间每段前 50 字 ---")
for i in range(i39, i310+1):
    print(f"  [{i}] {ps[i].text[:50]!r}")

# 检查关键句是否存在
full = "\n".join(p.text for p in ps)
checks = {
    "(3) IMvigor210 内 bulk 去卷积": "(3) IMvigor210" in full,
    "(4) 独立外部单细胞": "(4) 独立外部单细胞" in full,
    "3/3 方向完全一致": "3/3 方向完全一致" in full,
    "图 9.": "图 9." in full,
    "图 10.": "图 10." in full,
    "ρ=−0.579": "−0.579" in full,
    "4.5 新局限 myeloid@Monocyte": "myeloid@Monocyte" in full,
    "4.5 改写 3.9(4) 引用": "3.9(4)" in full,
}
print("\n--- 内容命中检查 ---")
for k, v in checks.items():
    print(f"  {'OK ' if v else 'MISS'} {k}")

# 标题总数应不变（242 之前；插入正文段不新增标题）
heads = [p for p in ps if (p.style.name or "").startswith("Heading")]
print(f"\n标题总数: {len(heads)} (修改前 38+，应不变)")
print("4.5 后标题:", [p.text[:30] for p in heads if p.text.startswith("4.")])
print("inline images:", len(doc.inline_shapes))
print("DONE")
