# -*- coding: utf-8 -*-
"""把 Supplementary_Tables_zh.docx 合并渲染成一份带 S1–S18 题注的 PDF（两遍排版，目录带页码）。"""
import sys, os, re, shutil
sys.path.insert(0, r'G:\predict\_pylibs')

from docx import Document
from docx.oxml.ns import qn

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, Table, TableStyle, CondPageBreak, PageBreak)

SRC = r'G:\predict\bladder-ici-response-prediction\papers\Supplementary_Tables_zh.docx'
OUT = r'G:\predict\bladder-ici-response-prediction\papers\Supplementary_Tables_S1-S18.pdf'
TMP = r'G:\predict\_tmp_supp_pass1.pdf'

REG = 'MSYH'
def pick(*paths):
    for p in paths:
        if os.path.exists(p):
            return p
pdfmetrics.registerFont(TTFont(REG, pick(r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simsun.ttc'), subfontIndex=0))
pdfmetrics.registerFont(TTFont('MSYH-B', pick(r'C:\Windows\Fonts\msyhbd.ttc', r'C:\Windows\Fonts\simhei.ttf'), subfontIndex=0))
pdfmetrics.registerFontFamily(REG, normal=REG, bold='MSYH-B', italic=REG, boldItalic='MSYH-B')

SUP_MAP = {'⁻': '−', '⁺': '+', '⁰': '0', '¹': '1', '²': '2', '³': '3',
           '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9'}
SUP_RE = re.compile('[⁻⁺⁰¹⁴⁵⁶⁷⁸⁹]+')

def clean(s):
    s = (s or '').replace('\u00a0', ' ').replace('`', '').replace('\\*', '*')
    s = s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    s = SUP_RE.sub(lambda m: '<super>%s</super>' % ''.join(SUP_MAP[c] for c in m.group(0)), s)
    return s.strip()

def vlen(s):
    return sum(2 if ord(c) > 0x2E80 else 1 for c in (s or ''))

doc = Document(SRC)
items = []
pi = 0
for ch in doc.element.body.iterchildren():
    if ch.tag == qn('w:p'):
        txt = ''.join(n.text or '' for n in ch.iter(qn('w:t')))
        pi += 1
        t = txt.strip()
        if not t:
            continue
        if t.startswith('补充表 S'):
            items.append(('cap', t))
        elif re.match(r'^[（(][a-e][）)]', t):
            items.append(('sub', t))
        elif t.startswith('注：') or t.startswith('* 注') or t.startswith('†') or t.startswith('须同时披露'):
            items.append(('note', t))
        else:
            items.append(('body', t))
    elif ch.tag == qn('w:tbl'):
        rows = []
        for tr in ch.findall(qn('w:tr')):
            rows.append([''.join(n.text or '' for n in tc.iter(qn('w:t')))
                         for tc in tr.findall(qn('w:tc'))])
        items.append(('tbl', rows))

caps = [t for k, t in items if k == 'cap']
def short_cap(t):
    s = clean(t)
    i = s.find('（')
    if i > 0:
        s = s[:i]
    return s.rstrip('。. ')

W, H = landscape(A4)
LM = RM = 14 * mm
TM, BM = 18 * mm, 15 * mm
AVAIL = W - LM - RM

st_title = ParagraphStyle('t', fontName='MSYH-B', fontSize=16, leading=23, alignment=TA_CENTER, spaceAfter=5)
st_sub = ParagraphStyle('s', fontName=REG, fontSize=10.5, leading=16, alignment=TA_CENTER,
                        textColor=colors.HexColor('#333333'), spaceAfter=2)
st_meta = ParagraphStyle('m', fontName=REG, fontSize=8.4, leading=13, alignment=TA_CENTER,
                         textColor=colors.HexColor('#666666'))
st_h2 = ParagraphStyle('h2', fontName='MSYH-B', fontSize=10.5, leading=16, spaceBefore=6, spaceAfter=5)
st_cap = ParagraphStyle('c', fontName='MSYH-B', fontSize=9.3, leading=13.2, spaceBefore=8, spaceAfter=3, keepWithNext=1)
st_sub2 = ParagraphStyle('sl', fontName='MSYH-B', fontSize=8.6, leading=12.4, spaceBefore=5, spaceAfter=2.5, keepWithNext=1)
st_note = ParagraphStyle('n', fontName=REG, fontSize=8, leading=11.6, spaceBefore=3, spaceAfter=9,
                         textColor=colors.HexColor('#2B2B2B'), alignment=TA_JUSTIFY)
st_body = ParagraphStyle('b', fontName=REG, fontSize=8.5, leading=12.6, spaceBefore=2, spaceAfter=5,
                         alignment=TA_JUSTIFY, firstLineIndent=17)
st_cell = ParagraphStyle('cc', fontName=REG, fontSize=7.1, leading=9.2)
st_head = ParagraphStyle('ch', fontName='MSYH-B', fontSize=7.1, leading=9.2, alignment=TA_CENTER)
st_tocl = ParagraphStyle('tl', fontName=REG, fontSize=8.7, leading=14)
st_tocr = ParagraphStyle('tr', fontName=REG, fontSize=8.7, leading=14, alignment=2)

def P(txt, style):
    return Paragraph(clean(txt), style)

def make_table(rows):
    ncol = max(len(r) for r in rows)
    rows = [r + [''] * (ncol - len(r)) for r in rows]
    weights = []
    for j in range(ncol):
        m = 4
        for i, r in enumerate(rows):
            m = max(m, min(vlen(r[j]), 40 if i == 0 else 140))
        weights.append(m ** 0.62)
    tot = sum(weights)
    widths = [max(AVAIL * w / tot, 12 * mm) for w in weights]
    k = AVAIL / sum(widths)
    widths = [w * k for w in widths]
    data = [[Paragraph(clean(c), st_head if i == 0 else st_cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign='LEFT')
    t.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#B8B8B8')),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#EDEDED')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 3.2), ('RIGHTPADDING', (0, 0), (-1, -1), 3.2),
        ('TOPPADDING', (0, 0), (-1, -1), 2.4), ('BOTTOMPADDING', (0, 0), (-1, -1), 2.8),
        ('TOPPADDING', (0, 0), (-1, 0), 3.2), ('BOTTOMPADDING', (0, 0), (-1, 0), 3.4),
    ]))
    return t

class Marked(Paragraph):
    def __init__(self, txt, style, key):
        Paragraph.__init__(self, clean(txt), style)
        self._key = key

class Doc(BaseDocTemplate):
    def __init__(self, *a, **kw):
        self.page_map = kw.pop('page_map', None)
        BaseDocTemplate.__init__(self, *a, **kw)
    def afterFlowable(self, f):
        if getattr(f, '_key', None) and self.page_map is not None:
            self.page_map.setdefault(f._key, self.page)

def header_footer(canv, d):
    canv.saveState()
    canv.setFont(REG, 7.6)
    canv.setFillColor(colors.HexColor('#777777'))
    canv.drawString(LM, H - 11 * mm, '补充材料｜Bulk 耐药程序分反映组织构成与被稀释的肿瘤细胞程序（膀胱癌 ICI 应答预测）')
    canv.drawRightString(W - RM, H - 11 * mm, '补充表 S1–S18')
    canv.setStrokeColor(colors.HexColor('#CCCCCC'))
    canv.setLineWidth(0.4)
    canv.line(LM, H - 12.6 * mm, W - RM, H - 12.6 * mm)
    canv.setFont(REG, 8)
    canv.setFillColor(colors.HexColor('#555555'))
    canv.drawCentredString(W / 2, 8 * mm, '%d' % d.page)
    canv.restoreState()

def make_story(page_map):
    s = []
    s.append(Spacer(1, 6 * mm))
    s.append(P('补充材料', st_title))
    s.append(P('Bulk 耐药程序分反映组织构成与被稀释的肿瘤细胞程序，而非可跨队列迁移的 ICI 判别信息：膀胱癌应答预测的边界与解释', st_sub))
    s.append(P('Supplementary Tables S1–S18', st_sub))
    s.append(Spacer(1, 3 * mm))
    s.append(P('本文件收录主文引用的全部补充表，共 23 张（S1–S18，其中 S15 含 a–e 五个分表，S18 含 a、b 两个分表），编号与主文一致；'
               '各表源数据位于 results/metrics/。', st_meta))
    s.append(Paragraph('', st_sub))
    s.append(Paragraph('目录', st_h2))
    rows = []
    for t in caps:
        sn = re.match(r'补充表 (S\d+)', clean(t))
        label = sn.group(1) if sn else ''
        pg = '' if page_map is None else str(page_map.get(short_cap(t), ''))
        rows.append([Paragraph(label, st_tocl), Paragraph(short_cap(t), st_tocl), Paragraph(pg, st_tocr)])
    t = Table(rows, colWidths=[18 * mm, 225 * mm, 14 * mm], hAlign='LEFT')
    t.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 1),
        ('TOPPADDING', (0, 0), (-1, -1), 0.6), ('BOTTOMPADDING', (0, 0), (-1, -1), 0.6),
        ('LINEBELOW', (0, -1), (-1, -1), 0.4, colors.HexColor('#DDDDDD')),
    ]))
    s.append(t)
    s.append(PageBreak())

    for kind, payload in items:
        if kind == 'cap':
            s.append(CondPageBreak(55 * mm))
            s.append(Marked(payload, st_cap, short_cap(payload)))
        elif kind == 'sub':
            s.append(Marked(payload, st_sub2, short_cap(payload)))
        elif kind == 'note':
            s.append(P(payload, st_note))
        elif kind == 'body':
            s.append(P(payload, st_body))
        else:
            s.append(make_table(payload))
            s.append(Spacer(1, 3 * mm))
    return s

def build(path, page_map):
    d = Doc(path, pagesize=(W, H), leftMargin=LM, rightMargin=RM, topMargin=TM, bottomMargin=BM,
            page_map=page_map,
            title='Supplementary Material: Supplementary Tables S1-S18',
            author='Bai Mingwei; Gu Zhengmin; Zhang Ye; Ni Zhiping; Guo Lang',
            subject='Bladder cancer ICI response prediction - supplementary tables',
            creator='reportlab')
    frame = Frame(LM, BM, AVAIL, H - TM - BM, id='f', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    d.addPageTemplates([PageTemplate(id='p', frames=[frame], onPage=header_footer)])
    d.build(make_story(page_map))

pm = {}
build(TMP, pm)
build(OUT, pm)
if os.path.exists(TMP):
    os.remove(TMP)
print('written', OUT, os.path.getsize(OUT), 'bytes; pages mapped', len(pm))

