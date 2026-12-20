# -*- coding: utf-8 -*-
"""在讨论区补挂 5 条新文献（编号 35–39）与 3 处重复引用，并同步 md 与 docx。"""
import copy, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')

ROOT = r'G:\predict\bladder-ici-response-prediction'
DOCX = os.path.join(ROOT, 'papers', 'manuscript_zh_revised_v2.docx')
MD = os.path.join(ROOT, 'manuscript_zh_revised_v2.md')

# (旧子串, 新子串) —— 正文内补引用
EDITS = [
    ('第二，样本级的可判别性因此主要落在临床字段与 TMB 上。IMvigor210',
     '第二，样本级的可判别性因此主要落在临床字段与 TMB 上。TMB 与 ICI 获益的关联已在跨癌种队列[35]与 CTLA-4 阻断队列[36]中被反复观察到。IMvigor210'),
    ('而非“迁移失败”（见 3.4、4.4）。',
     '而非“迁移失败”（见 3.4、4.4）；按预测模型报告规范，外部验证要求特征口径完整一致[27]。'),
    ('IMvigor210 队列本身已被多项研究用于构建预测模型，部分报告了较高的内部交叉验证 AUC',
     'IMvigor210 队列本身已被多项研究用于构建预测模型[32,33]，部分报告了较高的内部交叉验证 AUC'),
    ('bulk 层面签名优化的上限受细胞组成混杂约束，提升方向应转向组成校正',
     'bulk 层面签名优化的上限受细胞组成混杂约束[37]，提升方向应转向组成校正'),
    ('批次校正以 response 为协变量可能引入结局信息，并补充了不含 response 协变量的敏感性分析',
     '批次校正以 response 为协变量可能引入结局信息[38]，并补充了不含 response 协变量的敏感性分析'),
    ('snRNA 参考谱与 bulk 的绝对尺度不可比，且上皮标志基因在核转录组中特异性不足',
     'snRNA 参考谱与 bulk 的绝对尺度不可比[39]，且上皮标志基因在核转录组中特异性不足'),
]

NEW_REFS = [
    '35. Samstein RM, Lee CH, Shoushtari AN, Hellmann MD, Shen R, Janjigian YY, et al. Tumor mutational load predicts survival after immunotherapy across multiple cancer types. Nat Genet. (2019) 51:202–206. doi: 10.1038/s41588-018-0312-8',
    '36. Van Allen EM, Miao D, Schilling B, Shukla SA, Blank C, Zimmer L, et al. Genomic correlates of response to CTLA-4 blockade in metastatic melanoma. Science. (2015) 350:207–211. doi: 10.1126/science.aad0095',
    '37. Avila Cobos F, Vandesompele J, Mestdagh P, De Preter K. Computational deconvolution of transcriptomics data from mixed cell populations. Bioinformatics. (2018) 34:1969–1979. doi: 10.1093/bioinformatics/bty019',
    '38. Nygaard V, Rødland EA, Hovig E. Methods that remove batch effects while retaining group differences may lead to exaggerated confidence in downstream analyses. Biostatistics. (2016) 17:29–39. doi: 10.1093/biostatistics/kxv027',
    '39. Slyper M, Porter CBM, Ashenberg O, Waldman J, Drokhlyansky E, Wakiro I, et al. A single-cell and single-nucleus RNA-Seq toolbox for fresh and frozen human tumors. Nat Med. (2020) 26:792–802. doi: 10.1038/s41591-020-0844-1',
]


def do_md():
    t = open(MD, encoding='utf-8').read()
    ok = 0
    for old, new in EDITS:
        if old in t:
            t = t.replace(old, new, 1)
            ok += 1
        else:
            print('!! md 未命中:', old[:40])
    m = re.search(r'^34\. .*$', t, re.M)
    if not m:
        sys.exit('md 未找到第 34 条')
    tail = '\n'.join(NEW_REFS)
    t = t[:m.end()] + '\n' + tail + t[m.end():]
    open(MD, 'w', encoding='utf-8').write(t)
    print('md: 正文替换 %d/%d，列表追加 %d 条' % (ok, len(EDITS), len(NEW_REFS)))


def do_docx():
    from docx import Document
    from docx.text.paragraph import Paragraph
    doc = Document(DOCX)
    kids = list(doc.element.body)

    def replace_in_para(p, old, new):
        runs = p.runs
        if not runs:
            return False
        if len(runs) == 1:
            if old in runs[0].text:
                runs[0].text = runs[0].text.replace(old, new, 1)
                return 'single'
            return False
        for r in runs:
            if old in r.text:
                r.text = r.text.replace(old, new, 1)
                return 'run'
        full = ''.join(r.text for r in runs)
        if old in full:
            runs[0].text = full.replace(old, new, 1)
            for r in runs[1:]:
                r.text = ''
            return 'merged'
        return False

    stats = {'single': 0, 'run': 0, 'merged': 0, 'miss': 0}
    for old, new in EDITS:
        done = False
        for el in kids:
            if not el.tag.endswith('}p'):
                continue
            p = Paragraph(el, doc)
            r = replace_in_para(p, old, new)
            if r:
                stats[r] += 1
                done = True
                break
        if not done:
            stats['miss'] += 1
            print('!! docx 未命中:', old[:40])
    print('docx 正文替换:', stats)

    # 追加参考文献条目：复制最后一条（34）的段落格式
    last = None
    for i, el in enumerate(kids):
        if not el.tag.endswith('}p'):
            continue
        if (Paragraph(el, doc).text or '').startswith('34. Cheng S'):
            last = el
            break
    if last is None:
        sys.exit('docx 未找到第 34 条')
    W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    anchor = last
    for line in NEW_REFS:
        newel = copy.deepcopy(last)
        # 去掉自动编号，避免与文本里的手工编号重复
        for numpr in newel.findall('.//' + W + 'numPr'):
            parent = numpr.getparent()
            parent.remove(numpr)
        ts = newel.findall('.//' + W + 't')
        if ts:
            ts[0].text = line
            for t in ts[1:]:
                t.text = ''
        anchor.addnext(newel)
        anchor = newel
    doc.save(DOCX)
    print('docx 列表追加 %d 条' % len(NEW_REFS))


if __name__ == '__main__':
    if '--md' in sys.argv:
        do_md()
    elif '--docx' in sys.argv:
        do_docx()
    else:
        do_md()
        do_docx()
