# -*- coding: utf-8 -*-
"""S11 基因清单落表：正文括号精简 + docx 新增补充表 S11 表体 + 清单条目更新。"""
import copy
import csv
import sys
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.text.paragraph import Paragraph
from docx.table import Table

PATH = sys.argv[1]

ROWS = [
    ('上皮（Epithelial）', ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'CDH1', 'KRT5', 'KRT14', 'KRT6A']),
    ('癌相关成纤维细胞（CAF）', ['COL1A1', 'COL1A2', 'COL3A1', 'DCN', 'LUM', 'FAP', 'PDGFRB', 'POSTN', 'FN1']),
    ('内皮（Endothelial）', ['PECAM1', 'VWF', 'CDH5', 'ENG', 'CLDN5', 'ESAM']),
    ('髓系（Myeloid）', ['CD68', 'CSF1R', 'AIF1', 'LYZ', 'ITGAM', 'CD14', 'C1QA', 'C1QB', 'FCGR2A']),
    ('SPP1+ 巨噬细胞', ['SPP1', 'MMP9', 'TREM2', 'CD9', 'GPNMB', 'VEGFA']),
    ('T 细胞（T cell）', ['CD3D', 'CD3E', 'CD2', 'CD8A', 'CD4', 'GZMB', 'PRF1', 'GZMK']),
    ('B/浆细胞（B/plasma）', ['MS4A1', 'CD79A', 'CD19', 'MZB1']),
    ('中性粒细胞（Neutrophil）', ['FCGR3B', 'CXCR2', 'S100A8', 'S100A9', 'CSF3R']),
]
TOTAL = sum(len(g) for _, g in ROWS)
assert TOTAL == 55, TOTAL

# 1) 落 CSV
out = Path(r'G:\predict\bladder-ici-response-prediction\results\metrics\lineage_marker_genes.csv')
with out.open('w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh)
    w.writerow(['lineage', 'n_genes', 'genes'])
    for name, genes in ROWS:
        w.writerow([name, len(genes), ';'.join(genes)])
print('csv ->', out)

doc = Document(PATH)
paras = [Paragraph(c, doc) for c in doc.element.body.iterchildren() if c.tag.endswith('}p')]


def style_run(r, size=10, bold=False):
    r.font.name = 'Arial'
    r.font.size = Pt(size)
    r.bold = bold
    r._element.get_or_add_rPr()
    rfonts = r._element.rPr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        r._element.rPr.append(rfonts)
    for attr in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rfonts.set(qn(attr), 'Arial')


def rewrite_body(p, pattern, new, expect=1):
    import re
    assert p.runs, p.text[:20]
    assert p.runs[0].bold, ('首 run 非加粗，避免破坏格式', p.text[:20])
    body = ''.join(r.text for r in p.runs[1:])
    got = len(re.findall(pattern, body))
    assert got == expect, (pattern, got)
    body = re.sub(pattern, new, body)
    p.runs[1].text = body
    for r in p.runs[2:]:
        r.text = ''

# 2) 正文段精简
p44 = [p for p in paras if p.text.strip().startswith('bulk 层面的谱系富集评分。')]
assert len(p44) == 1
rewrite_body(p44[0], r'取该谱系 4–9 个经典标志基因（[^）]*）', '取该谱系 4–9 个经典标志基因（各谱系基因清单见补充表 S11）')
rewrite_body(p44[0], r'只做方向性推断（补充表 S11）。', '只做方向性推断（偏相关结果见补充表 S11）。')
print('正文已精简')

# 3) 补充表清单条目 S11
p266 = [p for p in paras if p.text.strip().startswith('S11 谱系 marker')]
assert len(p266) == 1
for r in p266[0].runs:
    if 'lineage_marker_scores.csv' in r.text and 'S11 谱系 marker 富集评分定义' in r.text:
        r.text = r.text.replace(
            'S11 谱系 marker 富集评分定义与相关/偏相关结果（lineage_marker_scores.csv、lineage_program_correlation.csv）',
            'S11 谱系 marker 富集评分的基因清单与相关/偏相关结果（lineage_marker_genes.csv、'
            'lineage_marker_scores.csv、lineage_program_correlation.csv）')
        break
else:
    full = ''.join(r.text for r in p266[0].runs)
    assert '（lineage_marker_scores.csv' in full, full[:60]
    p266[0].runs[0].text = full.replace(
        'S11 谱系 marker 富集评分定义与相关/偏相关结果（lineage_marker_scores.csv、lineage_program_correlation.csv）',
        'S11 谱系 marker 富集评分的基因清单与相关/偏相关结果（lineage_marker_genes.csv、'
        'lineage_marker_scores.csv、lineage_program_correlation.csv）')
    for r in p266[0].runs[1:]:
        r.text = ''
print('清单条目已更新')

# 4) 插入表体：段 279（S9 表）之后
ch = list(doc.element.body.iterchildren())
anchor = None
for i, c in enumerate(ch):
    if c.tag.endswith('}tbl'):
        prev = Paragraph(ch[i - 1], doc).text
        if prev.strip().startswith('补充表 S9'):
            anchor = c
assert anchor is not None

# 题注
cap = doc.add_paragraph()
cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
style_run(cap.add_run('补充表 S11. 谱系 marker 富集评分的基因清单（对应 results/metrics/lineage_marker_genes.csv）'),
          size=12, bold=True)

# 表
tbl = doc.add_table(rows=1 + len(ROWS), cols=3)
s7_pr = None
for i, c in enumerate(ch):
    if c.tag.endswith('}tbl') and Paragraph(ch[i - 1], doc).text.strip().startswith('补充表 S7'):
        s7_pr = c.find(qn('w:tblPr'))
assert s7_pr is not None
tbl._tbl.replace(tbl._tbl.find(qn('w:tblPr')), copy.deepcopy(s7_pr))

hdr = ['谱系', '基因数', '标志基因']
for j, h in enumerate(hdr):
    cell = tbl.rows[0].cells[j]
    cell.text = ''
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    style_run(p.add_run(h), size=10, bold=True)

for i, (name, genes) in enumerate(ROWS, start=1):
    vals = [name, str(len(genes)), '、'.join(genes)]
    for j, v in enumerate(vals):
        cell = tbl.rows[i].cells[j]
        cell.text = ''
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j < 2 else WD_ALIGN_PARAGRAPH.LEFT
        style_run(p.add_run(v), size=10, bold=False)

# 注
note = doc.add_paragraph()
style_run(note.add_run(f'注：谱系评分取该谱系标志基因在 log2(CPM+1) 表达上的均值，不做基因长度校正；'
                       f'8 条谱系共 {TOTAL} 个基因，与 3.9 的谱系富集评分一一对应。'), size=12, bold=False)

# 移动到位
anchor.addnext(note._p)
anchor.addnext(tbl._tbl)
anchor.addnext(cap._p)

doc.save(PATH)
print('docx saved')
