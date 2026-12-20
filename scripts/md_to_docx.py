"""manuscript_zh.md -> manuscript_zh.docx （中文字体微软雅黑，标题/表格/列表/加粗解析）。
用法: python md_to_docx.py [source.md]   # 默认 manuscript_zh.md -> 同名 .docx"""
import re, os, sys
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

IMG_RE = re.compile(r"^!\[(.*?)\]\((.*?)\)\s*$")

CJK = "微软雅黑"
ASCII = "Arial"
SRC = sys.argv[1] if len(sys.argv) > 1 else "manuscript_zh.md"
DST = os.path.splitext(SRC)[0] + ".docx"


def set_font(run, size=12, bold=False, italic=False, mono=False):
    run.font.name = "Consolas" if mono else ASCII
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:eastAsia"), CJK)


INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)")


def add_runs(paragraph, text, size=12, base_bold=False):
    pos = 0
    for m in INLINE.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos:m.start()]); set_font(r, size, base_bold)
        tok = m.group()
        if tok.startswith("**"):
            r = paragraph.add_run(tok[2:-2]); set_font(r, size, True)
        elif tok.startswith("`"):
            r = paragraph.add_run(tok[1:-1]); set_font(r, size, base_bold, mono=True)
        else:
            r = paragraph.add_run(tok[1:-1]); set_font(r, size, base_bold, italic=True)
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:]); set_font(r, size, base_bold)


def shade_cell(cell, fill="D9E2F3"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def add_hline(paragraph):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "6"); b.set(qn("w:color"), "BBBBBB")
    pBdr.append(b); pPr.append(pBdr)


def main():
    doc = Document()
    # 页面 A4
    for section in doc.sections:
        section.page_width = Inches(8.27); section.page_height = Inches(11.69)
        section.top_margin = Inches(1); section.bottom_margin = Inches(1)
        section.left_margin = Inches(1); section.right_margin = Inches(1)
    # Normal 默认中文字体
    normal = doc.styles["Normal"]
    normal.font.name = ASCII; normal.font.size = Pt(12)
    rPr = normal.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts"); rPr.insert(0, rFonts)
    rFonts.set(qn("w:eastAsia"), CJK)

    lines = open(SRC, encoding="utf-8").read().split("\n")
    i = 0
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        if not s:
            i += 1; continue
        # 图片
        mimg = IMG_RE.match(s)
        if mimg:
            alt, path = mimg.group(1), mimg.group(2).strip()
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            if os.path.exists(path):
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(12)
                p.paragraph_format.space_after = Pt(2)
                # 按图像真实宽高比嵌入：宽度不超版心(6.27")，高度不超页面可用(8.8")，避免高图溢出
                from PIL import Image as PILImage
                with PILImage.open(path) as im:
                    iw, ih = im.size
                aspect = iw / ih
                disp_w = min(6.27, 8.8 * aspect)
                p.add_run().add_picture(path, width=Inches(disp_w))
            cap = doc.add_paragraph(); cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_runs(cap, alt if os.path.exists(path) else ("[图片缺失: " + path + "]"), 10, base_bold=True)
            i += 1; continue
        # 代码块
        if s.startswith("```"):
            i += 1; buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i]); i += 1
            i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.2)
            for cl in buf:
                r = p.add_run(cl + "\n"); set_font(r, 9, mono=True)
            continue
        # 表名 / 图注（**表 N.** 或 **图 N.** 开头的独立段落）：统一 10pt、左对齐、无首行缩进
        if re.match(r"^\*\*(表|图|Table|Figure|Supplementary)\b", s):
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(4)
            add_runs(p, s, 10)
            i += 1; continue
        # 标题
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            lvl = len(m.group(1)); txt = m.group(2)
            p = doc.add_heading(level=lvl)
            for r in list(p.runs):
                r.text = ""
            add_runs(p, txt, size=max(11, 18 - lvl * 2), base_bold=True)
            i += 1; continue
        # 表格
        if s.startswith("|") and s.endswith("|"):
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            tlines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tlines.append(lines[i].strip()); i += 1
            rows = [tl for tl in tlines if not re.match(r"^\|[\s\-:|]+\|$", tl)]
            # 按「未转义」竖线分割单元格，并把转义竖线 \| 还原为 |
            def _split_row(tl):
                parts = re.split(r"(?<!\\)\|", tl)
                if parts and parts[0].strip() == "":
                    parts = parts[1:]
                if parts and parts[-1].strip() == "":
                    parts = parts[:-1]
                return [p.replace("\\|", "|").strip() for p in parts]
            data = [_split_row(tl) for tl in rows]
            if data:
                ncols = max(len(r) for r in data)
                tbl = doc.add_table(rows=len(data), cols=ncols)
                tbl.style = "Table Grid"
                tbl.autofit = True
                from docx.oxml.ns import qn as _q
                tblPr = tbl._tbl.tblPr
                tblW = OxmlElement("w:tblW"); tblW.set(_q("w:w"), "5000"); tblW.set(_q("w:type"), "pct")
                tblPr.append(tblW)
                for ri, row in enumerate(data):
                    tr = tbl.rows[ri]._tr
                    trPr = tr.get_or_add_trPr()
                    cantSplit = OxmlElement("w:cantSplit"); trPr.append(cantSplit)
                    is_head = (ri == 0)
                    for ci in range(ncols):
                        cell = tbl.cell(ri, ci)
                        cell.text = ""
                        cell.margin_top = Pt(3); cell.margin_bottom = Pt(3)
                        cell.margin_left = Pt(80); cell.margin_right = Pt(80)
                        p = cell.paragraphs[0]
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if is_head else WD_ALIGN_PARAGRAPH.LEFT
                        txt = row[ci] if ci < len(row) else ""
                        add_runs(p, txt, size=10, base_bold=is_head)
                        # 配色：表头浅灰底黑字加粗（贴近期刊最终排版样式）；正文斑马纹
                        if is_head:
                            shade_cell(cell, "E7E6E6")
                        elif ri % 2 == 0:
                            shade_cell(cell, "F7F7F7")
            continue
        # 无序列表
        if re.match(r"^[-*]\s+", s):
            p = doc.add_paragraph(style="List Bullet")
            add_runs(p, re.sub(r"^[-*]\s+", "", s), 12); i += 1; continue
        # 有序列表：保留手写编号文本（Word 自动编号存于 numPr，不可被文本提取，会致数字对账缺失）
        if re.match(r"^\d+\.\s+", s):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.space_after = Pt(2)
            add_runs(p, s, 12); i += 1; continue
        # 引用
        if s.startswith(">"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.3)
            add_runs(p, re.sub(r"^>\s?", "", s), 11); i += 1; continue
        # 分割线
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", s):
            add_hline(doc.add_paragraph()); i += 1; continue
        # 普通段落
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(24)
        p.paragraph_format.line_spacing = 1.5
        add_runs(p, s, 12)
        i += 1

    doc.save(DST)
    print("saved:", DST)


if __name__ == "__main__":
    main()
