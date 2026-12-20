# -*- coding: utf-8 -*-
"""3.6 节末两图清理：删除补充图 S3（TCGA KM），保留箱线图并重排为 S3，
   连带 S4->S3、S5->S4、S6->S5，并补齐 S1/S3/S4 的正文引用。
   输入：scripts/_path.txt 中的取回副本；输出：papers/manuscript_zh.docx
"""
import shutil
import sys
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding='utf-8')
src = open(r'scripts\_path.txt', encoding='utf-8').read().strip()
out = r'papers\manuscript_zh.docx'
shutil.copyfile(out, out + '.bak_dropS3b')

d = Document(src)
body = list(d.element.body)


def para_text(el):
    return ''.join(node.text or '' for node in el.iter() if node.tag.endswith('}t'))


def has_img(el):
    return 'graphicData' in el.xml


def remove_el(el):
    parent = el.getparent()
    if parent is not None:
        parent.remove(el)
        return True
    return False


def rep_in_para(p_el, old, new):
    from docx.text.paragraph import Paragraph
    p = Paragraph(p_el, d)
    full = ''.join(r.text for r in p.runs)
    if old not in full or not p.runs:
        return False
    p.runs[0].text = full.replace(old, new)
    for r in p.runs[1:]:
        r.text = ''
    return True


def append_text(p_el, text):
    from docx.text.paragraph import Paragraph
    p = Paragraph(p_el, d)
    r = p.add_run(text)
    base = p.runs[0] if p.runs else None
    size = base.font.size if base and base.font.size else Pt(10.5)
    r.font.size = size
    r.font.name = 'Times New Roman'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    return True


log = []
# 1) 删除 S3 图片段与其题注段（连续两个 element：图片 + 题注）
idx_img = None
for i, el in enumerate(body):
    if el.tag.endswith('}p') and has_img(el) and i + 1 < len(body):
        nxt = body[i + 1]
        if nxt.tag.endswith('}p') and para_text(nxt).strip().startswith('补充图 S3.'):
            idx_img = i
            break
if idx_img is None:
    print('未找到 S3 图段，终止')
    sys.exit(1)
img_el, cap_el = body[idx_img], body[idx_img + 1]
remove_el(cap_el)
remove_el(img_el)
log.append('删除 S3 图与题注 @%d' % idx_img)

# 2) 图题与正文引用重排
pairs = [
    ('补充图 S4. 各队列', '补充图 S3. 各队列'),
    ('补充图 S5. 形态学', '补充图 S4. 形态学'),
    ('补充图 S6. 亚组', '补充图 S5. 亚组'),
    ('（补充图 S6、补充表 S4）', '（补充图 S5、补充表 S4）'),
    ('S4 各队列耐药程序分分布箱线图', 'S3 各队列耐药程序分分布箱线图'),
    ('S5 形态学主成分与转录组耐药程序分的 Spearman 相关', 'S4 形态学主成分与转录组耐药程序分的 Spearman 相关'),
    ('S6 亚组分析 AUC 森林图', 'S5 亚组分析 AUC 森林图'),
    ('补充图 S1–S6 已置于正文相应位置', '补充图 S1–S5 已置于正文相应位置'),
]
for old, new in pairs:
    hit = 0
    for el in body:
        if not el.tag.endswith('}p'):
            continue
        t = para_text(el)
        if old in t and rep_in_para(el, old, new):
            hit += 1
    log.append('%s -> %s : %d处' % (old[:18], new[:18], hit))

# 3) 清单里删除 S3 旧行
for el in body:
    if not el.tag.endswith('}p') or el.getparent() is None:
        continue
    t = para_text(el)
    if 'TCGA-BLCA 按耐药程序分高低分层的 Kaplan' in t and not t.strip().startswith('补充图'):
        if remove_el(el):
            log.append('删除清单旧 S3 行')
        break

# 4) 补齐正文引用
targets = [
    ('其结果不用于 ICI 获益预测的外推。', '（补充图 S3）'),
    ('临床部署前须在独立队列上重新校准并重复 DCA。', '（补充图 S1）'),
    ('为"形态学—转录组"模态互补提供了生物学依据。', '（补充图 S4）'),
]
for anchor, add in targets:
    done = False
    for el in body:
        if not el.tag.endswith('}p') or el.getparent() is None:
            continue
        t = para_text(el).strip()
        if t.startswith('补充图'):
            continue
        if t.endswith(anchor):
            done = append_text(el, add)
            break
    log.append('补引 %s <- %s : %s' % (add, anchor[-12:], done))

d.save(out)
print('\n'.join(log))
print('saved', out)
