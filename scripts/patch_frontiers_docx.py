# -*- coding: utf-8 -*-
"""对取回的 DOCX 工作文件套用 Frontiers 格式（与 md 同源规则）"""
import copy
import json
import re
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph

sys.path.insert(0, str(Path(__file__).parent))
import frontiers_rules as R  # noqa: E402

DOCX = Path(sys.argv[1])
bak = DOCX.with_suffix(".bak_frontiers.docx")
if not bak.exists():
    shutil.copyfile(DOCX, bak)

doc = Document(DOCX)


def write_back(p, new):
    runs = p.runs
    if not runs:
        return
    if len(runs) == 1:
        runs[0].text = new
        return
    first = runs[0].text
    if first and new.startswith(first):
        runs[1].text = new[len(first):]
        for r in runs[2:]:
            r.text = ""
    else:
        runs[0].text = new
        for r in runs[1:]:
            r.text = ""


def set_label_body(p, label, body):
    runs = p.runs
    assert runs, p.text[:20]
    if len(runs) >= 2:
        runs[0].text = label
        runs[1].text = " " + body
        for r in runs[2:]:
            r.text = ""
    else:
        runs[0].text = f"{label} {body}"


# ---- 1. 逐段文本替换 ----
changed = 0
for p in doc.paragraphs:
    new = R.transform_text(p.text)
    if new != p.text:
        write_back(p, new)
        changed += 1

# ---- 2. 摘要四段 ----
abs_done = {}
for p in doc.paragraphs:
    t = p.text.strip()
    for lab in ("背景：", "方法：", "结果：", "结论："):
        if t.startswith(lab) and len(t) > 80:
            set_label_body(p, lab, R.NEW_ABSTRACT[lab[:-1]])
            abs_done[lab] = True
assert len(abs_done) == 4, abs_done

# ---- 3. 关键词 ----
kw = [p for p in doc.paragraphs if p.text.strip().startswith("关键词：")]
assert len(kw) == 1, len(kw)
set_label_body(kw[0], "关键词：", R.NEW_KEYWORDS)

# ---- 4. 题名页字数与图表 ----
rt = [p for p in doc.paragraphs if p.text.strip().startswith("Running title:")]
assert len(rt) == 1
rt = rt[0]
new_p = copy.deepcopy(rt._p)
rt._p.addnext(new_p)
np_ = Paragraph(new_p, rt._parent)
if len(np_.runs) >= 2:
    np_.runs[0].text = "字数与图表："
    np_.runs[1].text = " 正文约 8,700 英文词（按 1 汉字≈0.6 英文词折算）；图 6 幅；表 7 张"
    for r in np_.runs[2:]:
        r.text = ""
else:
    np_.runs[0].text = "字数与图表： 正文约 8,700 英文词（按 1 汉字≈0.6 英文词折算）；图 6 幅；表 7 张"

# ---- 5. 参考文献重排 ----
ref_head = [p for p in doc.paragraphs if p.text.strip() == "参考文献"]
assert len(ref_head) == 1
ref_paras = []
found = False
for p in doc.paragraphs:
    if not found:
        if p.text.strip() == "参考文献":
            found = True
        continue
    t = p.text.strip()
    if not t:
        continue
    if t.startswith("补充材料"):
        break
    ref_paras.append(p)
assert len(ref_paras) == 35, len(ref_paras)
for p, num in zip(ref_paras, R.REF_ORDER):
    write_back(p, R.REF_ENTRIES[num])

# ---- 6. 声明节顺序 + 生成式 AI 声明 ----
def find_stmt(prefix):
    hits = [p for p in doc.paragraphs if p.text.strip().startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


ethics = find_stmt("伦理声明（Ethics Statement）")
contrib = find_stmt("作者贡献（Author Contributions）")
funding = find_stmt("资助（Funding）")
coi = find_stmt("利益冲突声明（Conflict of Interest）")
data_av = find_stmt("数据可得性声明（Data Availability Statement）")
ack = find_stmt("致谢（Acknowledgments）")
suppl = find_stmt("补充材料（Supplementary Material）：")

funding._p.addnext(ack._p)

g_p = copy.deepcopy(coi._p)
coi._p.addnext(g_p)
g = Paragraph(g_p, coi._parent)
g.runs[0].text = "生成式 AI 声明（Generative AI Statement）："
g.runs[1].text = " 本研究使用生成式人工智能工具辅助文稿的语言润色与格式整理，未用于数据分析、结果解释或结论形成；作者对论文全部内容负责。"
for r in g.runs[2:]:
    r.text = ""

# ---- 7. 表格单元格 ----
cell_changes = 0
for tb in doc.tables:
    for row in tb.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                new = R.transform_text(p.text)
                if new != p.text:
                    write_back(p, new)
                    cell_changes += 1

doc.save(DOCX)

# ---- 8. 自检 ----
chk = Document(DOCX)
alltext = "\n".join(p.text for p in chk.paragraphs)
order = []
for p in chk.paragraphs:
    t = p.text.strip()
    for k in ("伦理声明", "作者贡献", "资助（", "致谢", "利益冲突", "生成式 AI", "数据可得性", "补充材料（"):
        if t.startswith(k):
            order.append(k)
            break
print(json.dumps({
    "paras_changed": changed,
    "cells_changed": cell_changes,
    "left_SF_ST": len(re.findall(r"SF\d|ST\d", alltext)),
    "left_numcite": len([m for m in re.findall(r"\[(\d[\d,，\-–]*)\]", alltext)
                         if all(1 <= int(x) <= 35 for x in re.split(r"[,，\-–]", m) if x.isdigit())]),
    "stmt_order": order,
    "ref_first": [p.text[:40] for p in chk.paragraphs if p.text.startswith("Auslander")],
    "ref_last": [p.text[:40] for p in chk.paragraphs if p.text.startswith("Xu H")],
    "abstract_sample": [p.text[:30] for p in chk.paragraphs if p.text.startswith("背景：") and len(p.text) > 60],
}, ensure_ascii=False, indent=1))
