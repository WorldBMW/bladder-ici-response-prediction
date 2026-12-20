# -*- coding: utf-8 -*-
"""补充图 SF 删 3 张后重编号 SF1–SF8，并清理残留引用。"""
from docx import Document

MD = r"G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md"
DOCX = r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx"

DROP_PREFIX = ["- SF1 特征消融", "- SF2 模态增量", "- SF4 外部验证 AUC",
               "SF1 特征消融", "SF2 模态增量", "SF4 外部验证 AUC"]

SIMPLE = [("（表 3，补充图 SF2）", "（表 3）")]

# 大编号优先，避免 SF1 前缀误匹配
RENUM = [("SF11", "SF§8"), ("SF10", "SF§7"), ("SF9", "SF§6"), ("SF8", "SF§5"),
         ("SF7", "SF§4"), ("SF6", "SF§3"), ("SF5", "SF§2"), ("SF3", "SF§1")]
RESTORE = [("SF§%d" % i, "SF%d" % i) for i in range(1, 9)]


def transform(text):
    for a, b in SIMPLE:
        text = text.replace(a, b)
    for a, b in RENUM:
        text = text.replace(a, b)
    for a, b in RESTORE:
        text = text.replace(a, b)
    return text


def patch_md():
    lines = open(MD, encoding="utf-8").read().split("\n")
    keep = [ln for ln in lines if not any(ln.startswith(p) for p in DROP_PREFIX)]
    print("md 删清单行", len(lines) - len(keep))
    open(MD, "w", encoding="utf-8").write(transform("\n".join(keep)))
    print("MD patched")


def patch_docx():
    d = Document(DOCX)
    n = 0
    for p in list(d.paragraphs):
        if any(p.text.strip().startswith(pre) for pre in DROP_PREFIX):
            p._element.getparent().remove(p._element)
            n += 1
    print("docx 删清单段", n)

    hit = 0

    def fix(par):
        nonlocal hit
        for r in par.runs:
            new = transform(r.text)
            if new != r.text:
                r.text = new
                hit += 1

    for p in d.paragraphs:
        fix(p)
    for tb in d.tables:
        for row in tb.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    fix(p)
    print("run 级替换", hit)
    d.save(DOCX)
    print("DOCX patched")


if __name__ == "__main__":
    patch_md()
    patch_docx()
