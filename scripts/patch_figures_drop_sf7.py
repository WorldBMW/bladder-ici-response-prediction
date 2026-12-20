# -*- coding: utf-8 -*-
"""移除仅有清单条目、正文无图的 SF7（屏障程序循环描述图），SF8→SF7 收口。"""
from docx import Document

MD = r"G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md"
DOCX = r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx"

DROP_PREFIX = ["- SF7 3 个屏障程序", "SF7 3 个屏障程序"]

SIMPLE = [
    ("（补充表 ST3、图 6；参与 barrier-high/low 分组定义的 3 个屏障程序的描述性差异见补充图 SF7，主图 6B 仅展示不参与分组定义的非循环免疫程序）",
     "（补充表 ST3 同时给出 3 个参与 barrier-high/low 分组定义的屏障程序的描述性差异；图 6B 仅展示不参与分组定义的非循环免疫程序）"),
    ("SF8", "SF7"),
]


def transform(text):
    for a, b in SIMPLE:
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
