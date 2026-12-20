"""方案1：把主文 表 5（GSE176307 四种策略）移入补充材料为 S17，表 6→表 5。

用法: python scripts/move_table5_to_supp.py <主稿docx> <补充表docx>
- 主稿：删除 表 5 题注与表格；正文两处引用改为指向补充表 S17；表 6 → 表 5；“表 6 张” → “表 5 张”
- 补充表：抬头改 S1–S17；追加 S17（题注 / 5×4 表 / 注）；修正 S9、S2、S11 中过期的节号与表号
"""
from __future__ import annotations
import copy
import re
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

CAP = ("补充表 S17. 外部验证与归因：GSE176307 四种策略的判别力"
       "（AUC 及 95% CI；对应 results/metrics/external_validation_combat_comparison.csv）")
NOTE = ("注：full_model 的 26 个临床与生物标志物特征在该队列以 0 填充，其 AUC 只作伪影诊断，不作性能估计；"
        "common-feature 仅使用两队列共有的 11 个通路特征，不产生 0 填充。本表出自应答模型管线"
        "（0 填充基线 + pyComBat 对照），与补充表 S15（c）的 ComBat 设置与残差对照（不含 0 填充基线）"
        "属不同管线，两者不可互换解读。")


def sub_para_text(p, text):
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def replace_in_para(p, old, new):
    if old not in p.text:
        return 0
    runs = p.runs
    spans, pos = [], 0
    for r in runs:
        spans.append((pos, pos + len(r.text), r))
        pos += len(r.text)
    text = "".join(r.text for r in runs)
    i = text.find(old)
    if i < 0:
        return 0
    s0, e0 = i, i + len(old)
    first = True
    for s, e, r in spans:
        if e <= s0 or s >= e0:
            continue
        ls, le = max(s0, s) - s, min(e0, e) - s
        if first:
            r.text = r.text[:ls] + new + r.text[le:]
            first = False
        else:
            r.text = r.text[:ls] + r.text[le:]
    return 1


def main(main_path, supp_path):
    main_path, supp_path = Path(main_path), Path(supp_path)
    for f in (main_path, supp_path):
        bak = f.with_name(f.stem + ".pre_s17.docx")
        if not bak.exists():
            shutil.copyfile(f, bak)

    # ---------------- 主稿 ----------------
    doc = Document(str(main_path))
    body = doc.element.body
    cap_el = tbl_el = None
    kids = list(body)
    for i, ch in enumerate(kids):
        if ch.tag == qn("w:p"):
            t = Paragraph(ch, doc).text.strip()
            if t.startswith("表 5."):
                cap_el = ch
                nxt = kids[i + 1]
                if nxt.tag == qn("w:tbl"):
                    tbl_el = nxt
                break
    assert cap_el is not None and tbl_el is not None, "未找到 表 5 及其表格"
    rows = [[c.text.strip() for c in r.cells] for r in Table(tbl_el, doc).rows]

    # 正文引用与编号
    reps = [
        ("四种策略的完整数值见表 5。", "四种策略的完整数值见补充表 S17。"),
        ("全部数值列于补充表 S14，表 5 不再列出该队列。", "全部数值列于补充表 S14，此处不再列出该队列。"),
        ("图 8 幅；表 6 张", "图 8 幅；表 5 张"),
        ("（0.716；表 6）", "（0.716；表 5）"),
        ("表 6. SHAP TOP 特征重要性", "表 5. SHAP TOP 特征重要性"),
    ]
    hits = {old: 0 for old, _ in reps}
    for p in doc.paragraphs:
        for old, new in reps:
            hits[old] += replace_in_para(p, old, new)
    for old, new in reps:
        assert hits[old] >= 1, f"未命中：{old}"

    body.remove(tbl_el)
    body.remove(cap_el)
    doc.save(str(main_path))
    print("主稿已改；表 5 行内容:", rows)

    # ---------------- 补充材料 ----------------
    s = Document(str(supp_path))
    sb = s.element.body
    sect = sb.find(qn("w:sectPr"))
    assert sect is not None

    # 抬头
    for p in s.paragraphs:
        if p.text.strip().startswith("补充材料：补充表 S1–S16"):
            sub_para_text(p, "补充材料：补充表 S1–S17")
            break

    # 过期引用修正（段落）
    fixed = 0
    for p in s.paragraphs:
        t = p.text
        if "详见正文 3.9）" in t:
            fixed += replace_in_para(p, "详见正文 3.9）", "详见正文 3.7）")
        if "与 3.9 的谱系富集评分" in t:
            fixed += replace_in_para(p, "与 3.9 的谱系富集评分", "与 3.7 的谱系富集评分")
    # 过期引用修正（S9 TRIPOD 表单元格）
    tripod = [
        ("3.2、3.4、3.5；表 2、表 5（AUC/AP", "3.2、3.4、3.5；表 2、表 4（AUC/AP"),
        ("3.11、补充表 S4", "3.9、补充表 S4"),
        ("2.9、3.12、表 7（SHAP）", "2.9、3.10、表 5（SHAP）"),
    ]
    for t in s.tables:
        for r in t.rows:
            for c in r.cells:
                for old, new in tripod:
                    if old in c.text:
                        for p in c.paragraphs:
                            fixed += replace_in_para(p, old, new)
    print("交叉引用修正条数:", fixed)

    # 以 S16(b) 表为模板生成 S17（8×4 → 5×4）
    tpl_tbl = s.tables[20]._tbl   # T21：8 行 4 列
    new_tbl = copy.deepcopy(tpl_tbl)
    trs = new_tbl.findall(qn("w:tr"))
    for tr in trs[5:]:
        new_tbl.remove(tr)
    # 题注与注的段落模板
    cap_tpl = note_tpl = None
    for ch in sb:
        if ch.tag == qn("w:p"):
            t = Paragraph(ch, s).text.strip()
            if t.startswith("补充表 S16."):
                cap_tpl = ch
            elif t.startswith("注：") and cap_tpl is not None and note_tpl is None:
                note_tpl = ch
    assert cap_tpl is not None and note_tpl is not None

    cap_new = copy.deepcopy(cap_tpl)
    note_new = copy.deepcopy(note_tpl)
    sect.addprevious(cap_new)
    sect.addprevious(new_tbl)
    sect.addprevious(note_new)

    sub_para_text(Paragraph(cap_new, s), CAP)
    sub_para_text(Paragraph(note_new, s), NOTE)

    tbl_obj = Table(new_tbl, s)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            sub_para_text(tbl_obj.cell(ri, ci).paragraphs[0], val)

    s.save(str(supp_path))
    print("补充材料已追加 S17；表数:", len(s.tables))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
