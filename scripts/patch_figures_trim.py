# -*- coding: utf-8 -*-
"""精简图表：删除 5 张与表格重复或信息量低的图，主图重编号 8→6。"""
import re

from docx import Document
from docx.oxml.ns import qn

MD = r"G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md"
DOCX = r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx"

DROP_MD_PREFIX = ["![补充图 SF1.", "![补充图 SF2.", "![图 3.", "![补充图 SF4.", "![图 6."]
DROP_CAP_PREFIX = ["补充图 SF1.", "补充图 SF2.", "图 3. 本模型与已发表", "补充图 SF4.", "图 6. 非循环机制检验"]

# 顺序敏感：先删图 6 的文字引用，再处理图 3，再重编号
STEPS = [
    ("，直接检验其与 ICI 应答的关联（图 6）。", "，直接检验其与 ICI 应答的关联。"),
    ("在两队列方向并不一致（图 6）", "在两队列方向并不一致"),
    ("（表 4，图 3）", "（表 4）"),
    ("图 3 与表 4 均展示了", "表 4 另给出了"),
    ("作为预处理敏感性的稳健性对照（图 3）", "作为预处理敏感性的稳健性对照（表 4）"),
]
PH = [("图 8", "图 §6"), ("图 7", "图 §5"), ("图 5", "图 §4"), ("图 4", "图 §3")]
RESTORE = [("图 §6", "图 6"), ("图 §5", "图 5"), ("图 §4", "图 4"), ("图 §3", "图 3")]


def transform(text):
    for a, b in STEPS:
        text = text.replace(a, b)
    for a, b in PH:
        text = text.replace(a, b)
    for a, b in RESTORE:
        text = text.replace(a, b)
    return text


def patch_md():
    with open(MD, "r", encoding="utf-8") as f:
        lines = f.read().split("\n")
    keep = [ln for ln in lines if not any(ln.startswith(p) for p in DROP_MD_PREFIX)]
    print("md 删图行数", len(lines) - len(keep))
    text = transform("\n".join(keep))
    with open(MD, "w", encoding="utf-8") as f:
        f.write(text)
    print("MD patched")


def patch_docx():
    d = Document(DOCX)
    paras = list(d.paragraphs)
    removed = 0
    for p in paras:
        if any(p.text.startswith(pre) for pre in DROP_CAP_PREFIX):
            prev = p._element.getprevious()
            # 删题注段
            p._element.getparent().remove(p._element)
            # 删前一个图片段
            if prev is not None and len(prev.findall(".//" + qn("w:drawing"))) > 0:
                prev.getparent().remove(prev)
            removed += 1
    print("docx 删除图组", removed)

    # 文本替换：段落 + 表格单元格
    hit = 0
    miss = []

    def fix(par):
        nonlocal hit
        for r in par.runs:
            new = transform(r.text)
            if new != r.text:
                r.text = new
                hit += 1
        # 跨 run 情况：整段重写（仅当段落含旧模式时）
        if any(k in par.text for k in ["图 §", "（图 6）", "（表 4，图 3）", "图 3 与表 4"]):
            miss.append((par.text[:40], par))

    for p in d.paragraphs:
        fix(p)
    for tb in d.tables:
        for row in tb.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    fix(p)

    print("run 级替换", hit, "跨 run 待处理", len(miss))
    for t, _ in miss:
        print("  MISS:", t)
    d.save(DOCX)
    print("DOCX patched")


if __name__ == "__main__":
    patch_md()
    patch_docx()
