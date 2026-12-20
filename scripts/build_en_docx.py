# -*- coding: utf-8 -*-
"""把 _en_part1.md / _en_part2.md 合成英文投稿稿 docx，并统计字数。"""
import re, sys
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = r'G:\predict\bladder-ici-response-prediction\papers'
OUT = BASE + r'\manuscript_en_20261220.docx'
DUMP = BASE + r'\_fulltext_dump.txt'
parts = [open(BASE + r'\_en_part1.md', encoding='utf-8').read(),
         open(BASE + r'\_en_part2.md', encoding='utf-8').read()]

doc = Document()
st = doc.styles['Normal']
st.font.name = 'Times New Roman'
st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
sec = doc.sections[0]
sec.left_margin = sec.right_margin = Inches(1.0)
sec.top_margin = sec.bottom_margin = Inches(1.0)

# Frontiers 要求：单倍行距 + 行号 + 页码
_ln = OxmlElement('w:lnNumType')
_ln.set(qn('w:countBy'), '1'); _ln.set(qn('w:restart'), 'continuous')
sec._sectPr.append(_ln)
_fp = sec.footer.paragraphs[0]
_fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
_r = _fp.add_run(); _r.font.size = Pt(10)
_fld = OxmlElement('w:fldSimple'); _fld.set(qn('w:instr'), 'PAGE')
_run = OxmlElement('w:r'); _t = OxmlElement('w:t'); _t.text = '1'
_run.append(_t); _fld.append(_run); _fp._p.append(_fld)

def set_run(r, size=12, bold=False, italic=False):
    r.font.size = Pt(size); r.bold = bold; r.italic = italic
    r.font.name = 'Times New Roman'

def body(text, indent=True, size=12, spacing=1.0, before=0, after=6, align=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = spacing
    pf.space_before = Pt(before); pf.space_after = Pt(after)
    if indent:
        pf.first_line_indent = Inches(0.5)
    if align is not None:
        p.alignment = align
    p.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.JUSTIFY
    # **bold** 行内解析
    for i, seg in enumerate(re.split(r'(\*\*[^*]+\*\*)', text)):
        if not seg:
            continue
        if seg.startswith('**') and seg.endswith('**'):
            r = p.add_run(seg[2:-2]); set_run(r, size, bold=True)
        else:
            r = p.add_run(seg); set_run(r, size)
    return p

def heading(text, level):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(14 if level == 2 else 10)
    pf.space_after = Pt(6)
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run(r, 13 if level == 2 else 12, bold=True)
    if level == 2:
        r.font.color.rgb = RGBColor(0x1F, 0x38, 0x64)
    return p

def caption(text, size=10):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(10); pf.space_after = Pt(4)
    pf.keep_with_next = True
    pf.line_spacing = 1.15
    for seg in re.split(r'(\*\*[^*]+\*\*)', text):
        if not seg:
            continue
        if seg.startswith('**') and seg.endswith('**'):
            r = p.add_run(seg[2:-2]); set_run(r, size, bold=True)
        else:
            r = p.add_run(seg); set_run(r, size)
    return p

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    el = OxmlElement('w:shd'); el.set(qn('w:val'), 'clear')
    el.set(qn('w:color'), 'auto'); el.set(qn('w:fill'), hexcolor)
    tcPr.append(el)

def add_table(rows):
    ncol = max(len(r) for r in rows)
    t = doc.add_table(rows=0, cols=ncol)
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ri, cells in enumerate(rows):
        row = t.add_row().cells
        for ci in range(ncol):
            txt = cells[ci] if ci < len(cells) else ''
            txt = txt.replace('\\|', '|').replace('**', '')
            para = row[ci].paragraphs[0]
            para.paragraph_format.space_before = Pt(2)
            para.paragraph_format.space_after = Pt(2)
            r = para.add_run(txt)
            set_run(r, 9, bold=(ri == 0))
            if ri == 0:
                shade(row[ci], 'EDEDED')
    return t

def emit(md):
    lines = md.split('\n')
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip() or ln.strip() == '---':
            i += 1; continue
        if ln.startswith('# '):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(10)
            r = p.add_run(ln[2:].strip()); set_run(r, 16, bold=True)
            i += 1; continue
        if ln.startswith('## '):
            heading(ln[3:].strip(), 2); i += 1; continue
        if ln.startswith('### '):
            heading(ln[4:].strip(), 3); i += 1; continue
        if ln.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-{2,}:?', c) for c in cells):
                    rows.append(cells)
                i += 1
            add_table(rows)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
            continue
        if ln.startswith('**Note.'):
            body(ln, indent=False, size=9, spacing=1.0, before=2, after=10)
            i += 1; continue
        if re.match(r'\*\*(Table|Figure) \d+\.', ln):
            caption(ln); i += 1; continue
        body(ln); i += 1

for md in parts:
    emit(md)

# ---- 参考文献（从中文稿导出的英文参考文献）----
heading('References', 2)
refs = []
in_refs = False
for line in open(DUMP, encoding='utf-8'):
    if '参考文献' in line:
        in_refs = True
        continue
    if not in_refs:
        continue
    m = re.match(r'\[\d+\]\[[^\]]*\]\s*(\d+\..*)$', line.rstrip('\n'))
    if m:
        refs.append(m.group(1))
for ref in refs:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.15; pf.space_after = Pt(4)
    pf.left_indent = Inches(0.3); pf.first_line_indent = Inches(-0.3)
    r = p.add_run(ref); set_run(r, 10)

doc.save(OUT)
print('saved', OUT, 'refs', len(refs))

# ---- 字数统计 ----
paras = doc.paragraphs
def wc(s):
    return len(re.findall(r"[A-Za-z][A-Za-z'’-]*", s))

full = '\n'.join(p.text for p in paras)
abs_words = wc(full[full.find('Abstract'):full.find('Keywords:')])
ref_start = full.find('References')
bodytxt = full[:ref_start]
figure_leg = sum(wc(p.text) for p in paras if re.match(r'Figure \d+\.', p.text))
table_cap = sum(wc(p.text) for p in paras if re.match(r'Table \d+\.', p.text))
note_w = sum(wc(p.text) for p in paras if p.text.startswith('Note.'))
tbl_words = sum(wc(c.text) for t in doc.tables for row in t.rows for c in row.cells)
ref_words = wc(full[ref_start:])
print('=== WORD COUNT ===')
print('abstract:', abs_words)
print('body incl. legends/captions/notes, excl. references:', wc(bodytxt))
print('  of which figure legends:', figure_leg)
print('  of which table captions:', table_cap)
print('  of which table notes:', note_w)
print('  main text (body - legends - table caps - table notes):', wc(bodytxt) - figure_leg - table_cap - note_w)
print('table cell words:', tbl_words)
print('references:', ref_words, 'entries:', len([r for r in refs]))
print('whole document:', wc(full) + tbl_words)
print('tables:', len(doc.tables), 'paragraphs:', len(paras))

