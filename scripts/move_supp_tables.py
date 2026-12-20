# -*- coding: utf-8 -*-
"""
1) 以 .bak_suppfig 为基线恢复「删图 + 图重编号」版本，并完成补充图按序重排；
2) 将正文内嵌的全部补充表（S1–S9、S11）移出主稿，生成独立补充文件；
3) 新增 S12（9 个基础通路程序与单细胞 marker 的基因集清单），修正 2.2 的错引；
4) 修正文末补充材料清单。
"""
import copy
import csv
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.table import Table
from docx.text.paragraph import Paragraph

ROOT = r'G:\predict\bladder-ici-response-prediction'
BASE = os.path.join(ROOT, 'papers', 'manuscript_zh_revised_v2.docx.bak_suppfig')
MAIN = os.path.join(ROOT, 'papers', 'manuscript_zh_revised_v2_final.docx')
SUPP = os.path.join(ROOT, 'papers', 'Supplementary_Tables_zh.docx')
GENESET_CSV = os.path.join(ROOT, 'results', 'metrics', 'Supplementary_Table_S1_gene_sets.csv')

FIG_MAP = {'1': '1', '7': '2', '2': '3', '3': '4', '4': '5', '5': '6', '6': '7'}
PAT = re.compile(r'(补充图 ?S)(\d)')

doc = Document(BASE)
body = doc.element.body


def set_text(p, new):
    if not p.runs:
        p.add_run(new)
        return
    p.runs[0].text = new
    for r in p.runs[1:]:
        r.text = ''


def rep(old, new):
    for el in list(body):
        if not el.tag.endswith('}p'):
            continue
        p = Paragraph(el, doc)
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new, 1)
                return True
        full = ''.join(r.text for r in p.runs)
        if old in full and p.runs:
            set_text(p, full.replace(old, new, 1))
            return True
    return False


# ---------- 1. 补充图按出现顺序重排 ----------
for el in list(body):
    if not el.tag.endswith('}p'):
        continue
    p = Paragraph(el, doc)
    if not PAT.search(''.join(r.text for r in p.runs)):
        continue
    for r in p.runs:
        if PAT.search(r.text):
            r.text = PAT.sub(lambda m: m.group(1) + '@@' + FIG_MAP[m.group(2)] + '@@', r.text)
    full = ''.join(r.text for r in p.runs)
    if PAT.search(full):
        set_text(p, PAT.sub(lambda m: m.group(1) + '@@' + FIG_MAP[m.group(2)] + '@@', full))
for el in list(body):
    if not el.tag.endswith('}p'):
        continue
    for r in Paragraph(el, doc).runs:
        if '@@' in r.text:
            r.text = re.sub(r'@@(\d)@@', r'\1', r.text)

# ---------- 2. 修正 2.2 的基因清单引用 ----------
print('2.2 引用修正:', rep('基因清单见补充表 S1', '基因清单见补充表 S12'))

# ---------- 3. 收集并删除正文内嵌补充表 ----------
els = list(body)
blocks = []
targets = []
i = 0
while i < len(els):
    el = els[i]
    if el.tag.endswith('}p'):
        t = (Paragraph(el, doc).text or '').strip()
        if re.match(r'^补充表 ?S\d+\.', t):
            cap, tbl, note = el, None, None
            j = i + 1
            if j < len(els) and els[j].tag.endswith('}tbl'):
                tbl = els[j]
                j += 1
                if j < len(els) and els[j].tag.endswith('}p'):
                    tt = (Paragraph(els[j], doc).text or '').strip()
                    if '注：' in tt[:10] and len(tt) < 500:
                        note = els[j]
                        j += 1
            rows = []
            if tbl is not None:
                T = Table(tbl, doc)
                for row in T.rows:
                    rows.append([c.text.strip() for c in row.cells])
            blocks.append((t, rows, (Paragraph(note, doc).text.strip() if note is not None else '')))
            targets.append((cap, tbl, note))
            i = j
            continue
    i += 1
for cap, tbl, note in targets:
    for el in (note, tbl, cap):
        if el is not None:
            body.remove(el)
print('移出补充表 %d 张：' % len(blocks), [b[0][:9] for b in blocks])

# ---------- 4. 文末清单修正 ----------
rep('以下图表因主文篇幅限制移入补充材料：',
    '以下图表因主文篇幅限制移入补充材料。补充表的完整表格见随稿独立补充文件（Supplementary Tables），此处仅列标题索引：')
rep('所有补充图与补充表的源文件位于 results/figures/ 与 results/metrics/，投稿时将打包为独立补充材料',
    '补充图 S1–S7 已置于正文相应位置，源文件位于 results/figures/；补充表 S1–S12 的完整表格见独立补充文件 Supplementary_Tables_zh.docx，源文件位于 results/metrics/')

# 图清单裸编号重排（S1 段与 S12 段除外）
flag = False
pending = []
for el in list(body):
    if not el.tag.endswith('}p'):
        continue
    p = Paragraph(el, doc)
    t = (p.text or '').strip()
    if t == '补充图':
        flag = True
        continue
    if t == '补充表':
        flag = False
        continue
    if flag:
        m = re.match(r'^S(\d+)(\s)(.*)$', t)
        if m:
            set_text(p, 'S@@%s@@%s%s' % (FIG_MAP[m.group(1)], m.group(2), m.group(3)))
            pending.append(p)
for p in pending:
    for r in p.runs:
        if '@@' in r.text:
            r.text = re.sub(r'@@(\d)@@', r'\1', r.text)

# 表清单追加 S12
s11_el = None
for el in list(body):
    if el.tag.endswith('}p') and re.match(r'^S11\s', (Paragraph(el, doc).text or '').strip()):
        s11_el = el
if s11_el is not None:
    new_el = copy.deepcopy(s11_el)
    s11_el.addnext(new_el)
    set_text(Paragraph(new_el, doc),
             'S12 ssGSEA 通路程序与单细胞注释 marker 的基因集清单（基因数 4–15；Supplementary_Table_S1_gene_sets.csv）')
    print('表清单已追加 S12')
doc.save(MAIN)
print('主稿已保存')

# ---------- 5. 生成独立补充表文件 ----------
sd = Document()
sec = sd.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2)
sec.top_margin = sec.bottom_margin = Cm(2)


def cjk(run, size=10.5, bold=False, font='宋体'):
    run.font.name = 'Times New Roman'
    run.font.size = Pt(size)
    run.bold = bold
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font)


h = sd.add_paragraph()
h.alignment = WD_ALIGN_PARAGRAPH.CENTER
cjk(h.add_run('补充材料：补充表 S1–S12'), 15, True, '黑体')

p = sd.add_paragraph()
cjk(p.add_run('本文件收录主文引用的全部补充表，编号与主文一致；各表源数据文件位于 results/metrics/。'), 10.5)


def add_table(rows, fs=8.5):
    ncol = max(len(r) for r in rows)
    T = sd.add_table(rows=len(rows), cols=ncol)
    T.style = 'Table Grid'
    for a, row in enumerate(rows):
        for b in range(ncol):
            cell = T.cell(a, b)
            cell.text = ''
            txt = row[b] if b < len(row) else ''
            cjk(cell.paragraphs[0].add_run(txt), fs, bold=(a == 0))


for cap, rows, note in blocks:
    p = sd.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    cjk(p.add_run(cap), 10.5, True, '黑体')
    if rows:
        add_table(rows)
    if note:
        p = sd.add_paragraph()
        cjk(p.add_run(note), 8.5)

# S12：基因集清单
rows = list(csv.reader(open(GENESET_CSV, encoding='utf-8-sig')))
p = sd.add_paragraph()
p.paragraph_format.space_before = Pt(10)
p.paragraph_format.space_after = Pt(4)
cjk(p.add_run('补充表 S12. ssGSEA 通路程序与单细胞注释 marker 的基因集清单'
              '（对应 results/metrics/Supplementary_Table_S1_gene_sets.csv）'), 10.5, True, '黑体')
add_table(rows, 8.0)
p = sd.add_paragraph()
cjk(p.add_run('注：耐药程序分（resistance_score）取 myeloid、fibroblast_caf、endothelial 与 immune_exclusion '
              '四个程序的均值，再减去 immune_effector 与 apm 的均值；应答程序分（response_score）按方法 2.2 定义。'
              '综合分在单基因表中仅登记其衍生关系，不重复列基因。'), 8.5)

sd.save(SUPP)
print('补充表文件已生成:', SUPP, '共 %d 张（含 S12）' % (len(blocks) + 1))
