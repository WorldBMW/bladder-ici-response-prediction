# -*- coding: utf-8 -*-
"""图表去重整理：
- 删除与表重复的主图：图 2（训练集 ROC）、图 3（外部验证 ROC）、图 4（形态学 ΔC-index），
  以及一张无题、无正文引用且与表 3 同源的 DeLong/NRI/IDI 图；
- 原图 5/6/7 顺次改为图 2/3/4；
- 同步正文引用与「图 N 幅」字样；
- md 同步。
"""
import os, re, sys
sys.stdout.reconfigure(encoding='utf-8')

ROOT = r'G:\predict\bladder-ici-response-prediction'
DOCX = os.path.join(ROOT, 'papers', 'manuscript_zh_revised_v2.docx')
MD = os.path.join(ROOT, 'manuscript_zh_revised_v2.md')
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}blip'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed'

# 要删除的图：按媒体文件名识别，连同紧随其后的图题段
DROP_MEDIA = {'image2.png', 'image4.png', 'image7.png', 'image12.png'}

# 正文替换（先处理旧图号 → 表，再处理新图号）
TEXT_EDITS = [
    ('图 7 幅；表 7 张', '图 4 幅；表 7 张'),
    ('（图 2、表 2）', '（表 2）'),
    ('（图 3、表 5）', '（表 5）'),
    ('（图 5A、补充表 S2', '（图 2A、补充表 S2'),
    ('（图 5B、补充表 S2）', '（图 2B、补充表 S2）'),
    ('（图 5C 给出该阴性对照', '（图 2C 给出该阴性对照'),
    ('（图 6）。控制上皮评分后', '（图 3）。控制上皮评分后'),
    ('图 7B 仅展示不参与分组定义', '图 4B 仅展示不参与分组定义'),
    ('图 5. 单细胞层面耐药程序的细胞类型定位', '图 2. 单细胞层面耐药程序的细胞类型定位'),
    ('图 6. bulk 层面的谱系富集评分与耐药程序分', '图 3. bulk 层面的谱系富集评分与耐药程序分'),
    ('图 7. 空间转录组层面的屏障-免疫格局', '图 4. 空间转录组层面的屏障-免疫格局'),
]


def docx_drop():
    from docx import Document
    from docx.text.paragraph import Paragraph
    doc = Document(DOCX)
    body = doc.element.body
    kids = list(body)
    pairs = []
    for el in kids:
        if not el.tag.endswith('}p'):
            continue
        hit = False
        for b in el.findall('.//' + A):
            part = doc.part.related_parts.get(b.get(R))
            name = os.path.basename(str(getattr(part, 'partname', '')))
            if name in DROP_MEDIA:
                hit = True
        if not hit:
            continue
        nxt = el.getnext()
        cap = None
        if nxt is not None and nxt.tag.endswith('}p'):
            tt = (Paragraph(nxt, doc).text or '').strip()
            if re.match(r'^图 ?[1-7]\.', tt):
                cap = nxt
        pairs.append((el, cap))
    for el, cap in pairs:
        if cap is not None:
            body.remove(cap)
        body.remove(el)
    doc.save(DOCX)
    print('删除图片 %d 张（含图题 %d 个）' % (len(pairs), sum(1 for _, c in pairs if c is not None)))


def docx_text():
    from docx import Document
    from docx.text.paragraph import Paragraph
    doc = Document(DOCX)
    stats = {}
    for old, new in TEXT_EDITS:
        done = False
        for el in list(doc.element.body):
            if not el.tag.endswith('}p'):
                continue
            p = Paragraph(el, doc)
            for r in p.runs:
                if old in r.text:
                    r.text = r.text.replace(old, new, 1)
                    done = True
                    break
            if done:
                break
            full = ''.join(x.text for x in p.runs)
            if old in full:
                p.runs[0].text = full.replace(old, new, 1)
                for x in p.runs[1:]:
                    x.text = ''
                done = True
                break
        stats[old[:18]] = done
    doc.save(DOCX)
    miss = [k for k, v in stats.items() if not v]
    print('docx 文本替换 %d/%d' % (sum(stats.values()), len(stats)), '未命中:', miss)


def md_edit():
    t = open(MD, encoding='utf-8').read()
    # 删图片行与题注行
    lines = t.split('\n')
    out = []
    drop_next_caption = False
    dropped = 0
    for ln in lines:
        s = ln.strip()
        if s.startswith('![') and any(k in s for k in ['roc_oof', 'delong_nri_idi', 'external_combat_roc', 'morphology_univariate_cindex']):
            drop_next_caption = True
            dropped += 1
            continue
        if drop_next_caption:
            if s == '':
                out.append(ln)
                continue
            if s.startswith('**图'):
                drop_next_caption = False
                continue
            drop_next_caption = False
        out.append(ln)
    t = '\n'.join(out)
    n = 0
    for old, new in TEXT_EDITS:
        if old in t:
            t = t.replace(old, new)
            n += 1
    open(MD, 'w', encoding='utf-8').write(t)
    print('md 删图 %d，文本替换 %d/%d' % (dropped, n, len(TEXT_EDITS)))


if __name__ == '__main__':
    docx_drop()
    docx_text()
    md_edit()
