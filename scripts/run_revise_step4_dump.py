# -*- coding: utf-8 -*-
"""按前缀定位并导出待改段落全文 + 表 5/表 2 表头（只读）。"""
from docx import Document
from pathlib import Path

SRC = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
doc = Document(str(SRC))
prefixes = [
    "在 IMvigor210 训练集（n=298）上",
    "按简约性原则并列报告的",
    "为量化各模态的增量价值",
    "注：clinical_only（21 特征）",
    "表 3. 各模态组合",
    "在外部应答验证队列中",
    "需特别指出两点",
    "GSE328930（DUTRENEO）",
    "跨队列重复（TCGA-BLCA",
    "① 旁证",
    "② 细胞类型定位",
    "跨数据集复现（GSE169379",
    "本研究的核心判断是",
    "第二，样本级的可判别性",
    "第三，本文遇到的",
    "第四，上述结论的强度",
    "本研究对领域的方法学提示",
    "外部队列无法评估 full 模型",
    "在 bulk 转录组层面，膀胱癌",
    "上述配对消融只在训练队列",
    "机制与形态学分支只提供",
    "注：队列来源与数据构成",
    "本研究共整合 11 个公开数据集",
    "表 5. 外部验证与归因分析",
    "在三个独立膀胱癌生存队列中",
]
out = []
for pre in prefixes:
    hits = [p for p in doc.paragraphs if p.text.startswith(pre)]
    out.append(f"\n===== PREFIX {pre!r} hits={len(hits)}")
    for p in hits:
        out.append(f"[{p.style.name}] {p.text}")

for ti, t in enumerate(doc.tables):
    out.append(f"\n##### TABLE idx={ti} {len(t.rows)}x{len(t.columns)}")
    for row in t.rows:
        out.append("  " + " || ".join(c.text.strip() for c in row.cells))

Path(r"G:\predict\bladder-ici-response-prediction\papers\_targets2.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
