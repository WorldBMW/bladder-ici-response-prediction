# -*- coding: utf-8 -*-
"""补 4 条 2022 年后文献（编号 40–43），并在讨论区挂载。"""
import copy, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')

ROOT = r'G:\predict\bladder-ici-response-prediction'
DOCX = os.path.join(ROOT, 'papers', 'manuscript_zh_revised_v2.docx')
MD = os.path.join(ROOT, 'manuscript_zh_revised_v2.md')
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

EDITS = [
    ('既往研究已报道 CAF 与内皮细胞参与 UC 的免疫耐药(3)，但较少将其以可计算的通路程序形式纳入预测模型',
     '既往研究已报道 CAF 与内皮细胞参与 UC 的免疫耐药与肿瘤进展(3,40)，但较少将其以可计算的通路程序形式纳入预测模型'),
    ('与既往报道的 SPP1+ 巨噬细胞参与免疫抑制的方向一致(34)，提示其可作为探索性靶点',
     '与既往报道的 SPP1+ 巨噬细胞参与免疫抑制的方向一致(34,41)，提示其可作为探索性靶点'),
    ('提升方向应转向组成校正（如去卷积后建模）或直接使用单细胞与空间分辨率数据。',
     '提升方向应转向组成校正（如去卷积后建模）或直接使用单细胞与空间分辨率数据。膀胱癌中已有研究把 scRNA-seq 与 bulk RNA-seq 联合起来刻画肿瘤免疫微环境的动态变化并据此建模(42)，方向与此一致。'),
    ('针对该隔室的联合策略或可改善免疫排除型 UC 的 ICI 应答；但本研究没有干预数据',
     '针对该隔室的联合策略或可改善免疫排除型 UC 的 ICI 应答；跨癌种的单细胞与空间研究已显示 FAP+ CAF 与 SPP1+ 巨噬细胞在肿瘤内存在空间互作，并共同塑造免疫排斥格局(43)。但本研究没有干预数据'),
]

NEW_REFS = [
    '40. Ma Z, Li X, Mao Y, Wei C, Huang Z, Li G, et al. Interferon-dependent SLC14A1+ cancer-associated fibroblasts promote cancer stemness via WNT5A in bladder cancer. Cancer Cell. (2022) 40:1550–1565.e7. doi: 10.1016/j.ccell.2022.11.005',
    '41. Tran MA, Cho BA, Izadmehr S, Yoo SK, Youssef D, Anker JF, et al. A tumor-promoting inflammatory SPP1+ macrophage–IL6–CRP axis drives immune dysfunction in bladder cancer. Cancer Discov. (2026) 16:1126–1151. doi: 10.1158/2159-8290.CD-25-1774',
    '42. Tan Z, Chen X, Zuo J, Fu S, Wang H, Wang J. Comprehensive analysis of scRNA-Seq and bulk RNA-Seq reveals dynamic changes in the tumor immune microenvironment of bladder cancer and establishes a prognostic model. J Transl Med. (2023) 21:223. doi: 10.1186/s12967-023-04056-z',
    '43. Qi J, Sun H, Zhang Y, Wang Z, Xun Z, Li Z, et al. Single-cell and spatial analysis reveal interaction of FAP+ fibroblasts and SPP1+ macrophages in colorectal cancer. Nat Commun. (2022) 13:1742. doi: 10.1038/s41467-022-29366-6',
]


def do_md():
    t = open(MD, encoding='utf-8').read()
    ok = 0
    for old, new in EDITS:
        if old in t:
            t = t.replace(old, new, 1)
            ok += 1
        else:
            print('!! md miss:', old[:38])
    m = re.search(r'^39\. .*$', t, re.M)
    if not m:
        sys.exit('md 未找到第 39 条')
    t = t[:m.end()] + '\n' + '\n'.join(NEW_REFS) + t[m.end():]
    open(MD, 'w', encoding='utf-8').write(t)
    print('md: 正文 %d/%d，列表 +%d' % (ok, len(EDITS), len(NEW_REFS)))


def do_docx():
    from docx import Document
    from docx.text.paragraph import Paragraph
    doc = Document(DOCX)
    kids = list(doc.element.body)

    def rep(p, old, new):
        runs = p.runs
        if not runs:
            return False
        for r in runs:
            if old in r.text:
                r.text = r.text.replace(old, new, 1)
                return True
        full = ''.join(r.text for r in runs)
        if old in full:
            runs[0].text = full.replace(old, new, 1)
            for r in runs[1:]:
                r.text = ''
            return True
        return False

    ok = 0
    for old, new in EDITS:
        hit = False
        for el in kids:
            if not el.tag.endswith('}p'):
                continue
            if rep(Paragraph(el, doc), old, new):
                ok += 1
                hit = True
                break
        if not hit:
            print('!! docx miss:', old[:38])
    print('docx 正文 %d/%d' % (ok, len(EDITS)))

    last = None
    for el in kids:
        if el.tag.endswith('}p') and (Paragraph(el, doc).text or '').startswith('39. Slyper'):
            last = el
            break
    if last is None:
        sys.exit('docx 未找到第 39 条')
    anchor = last
    for line in NEW_REFS:
        newel = copy.deepcopy(last)
        for numpr in newel.findall('.//' + W + 'numPr'):
            numpr.getparent().remove(numpr)
        ts = newel.findall('.//' + W + 't')
        if ts:
            ts[0].text = line
            for t in ts[1:]:
                t.text = ''
        anchor.addnext(newel)
        anchor = newel
    doc.save(DOCX)
    print('docx 列表 +%d' % len(NEW_REFS))


if __name__ == '__main__':
    do_md()
    do_docx()
