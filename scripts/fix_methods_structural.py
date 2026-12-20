# -*- coding: utf-8 -*-
"""1) 队列/模型清单改为表 1、表 2 表注；2) 2.4 补 pyComBat 敏感性分析；3) DOI 与引用措辞。"""
import copy
import sys
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from docx.table import Table

PATH = sys.argv[1]
doc = Document(PATH)
ch = list(doc.element.body.iterchildren())

NOTE1 = ('注：队列来源与数据构成：IMvigor210（Rosenberg et al., 2016; Mariathasan et al., 2018）'
         '的表达矩阵取自 IMvigor210CoreBiologies R 数据包，TMB、PD-L1 IC/TC、新抗原负荷等生物标志物'
         '与临床变量取自配套临床表，298/348 例具可评估应答标签（CR/PR 为应答者，SD/PD 为非应答者）；'
         'GSE176307（Damrauer et al., 2022）n=87、16 例应答，RNA-seq 经 salmon 定量为 TPM；'
         'GSE328930（DUTRENEO，Grande et al., 2026）n=63、33 例应答，计数矩阵与临床表取自 GEO'
         '（Barrett et al., 2013）；GSE78220（Hugo et al., 2016）为 pembrolizumab 治疗的黑色素瘤队列'
         '（n=27），仅用于跨癌种泛化评估；UC_GENOME（153 例可评估生存）、TCGA-BLCA'
         '（Cancer Genome Atlas Research Network, 2014）与 GSE32894（Sjödahl et al., 2012；'
         '224 例可评估生存）为非 ICI 队列，仅作转录组预后参考；GSE135337（Lai et al., 2021）为 7 例患者'
         ' 8 份样本共 42,823 个细胞的单细胞 RNA-seq；GSE171351（Gouin et al., 2021）为 4 例患者'
         ' 4,086 个 spots 的 10x Visium 空间转录组。')

NOTE2 = ('注：clinical_only（21 特征）含年龄、性别、ECOG、吸烟史、既往 BCG、既往铂类、转移部位、'
         '免疫表型等；biomarkers_only（7 特征）含 TMB、PD-L1 IC、PD-L1 TC、新抗原负荷等；'
         'pathway_only（11 特征）为 ssGSEA 通路程序分；full_model（39 特征）为上述三模态拼接。')


def make_note(text, after_el, tmpl_p):
    newp = copy.deepcopy(tmpl_p)
    runs = newp.findall(qn('w:r'))
    assert runs, 'template paragraph has no run'
    for r in runs[1:]:
        newp.remove(r)
    r0 = runs[0]
    for node in list(r0):
        if node.tag != qn('w:rPr'):
            r0.remove(node)
    t = OxmlElement('w:t')
    t.set(qn('xml:space'), 'preserve')
    t.text = text
    r0.append(t)
    after_el.addnext(newp)
    return newp


def replace_in_para(p, old, new):
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new, 1)
            return 'single-run'
    runs = p.runs
    full = ''.join(x.text for x in runs)
    if old not in full:
        return None
    runs[0].text = full.replace(old, new, 1)
    for x in runs[1:]:
        x.text = ''
    return 'merged-runs'


# 校验索引锚点
assert Paragraph(ch[53], doc).text.startswith('IMvigor210：'), Paragraph(ch[53], doc).text[:20]
assert Paragraph(ch[63], doc).text.startswith('full_model（39 特征）'), Paragraph(ch[63], doc).text[:20]
assert isinstance(Table(ch[70], doc), Table)
assert Paragraph(ch[85], doc).text.startswith('注：ΔAUC'), Paragraph(ch[85], doc).text[:20]

tmpl = ch[85]
tbl1, tbl2 = ch[70], ch[81]

# 1) 表注：先插入，再删原清单（保持元素引用有效）
make_note(NOTE1, tbl1, tmpl)
make_note(NOTE2, tbl2, tmpl)
for el in ch[53:64]:
    el.getparent().remove(el)

# 重新按文本定位需要改写的段落
paras = [Paragraph(c, doc) for c in doc.element.body.iterchildren() if c.tag.endswith('}p')]

def find(prefix):
    hits = [p for p in paras if p.text.strip().startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]

p35 = find('批次校正与归因设计。')
print('2.4', replace_in_para(
    p35,
    '以保留生物学信号）进行校正。',
    '以保留生物学信号）进行校正。为评估以结局为协变量可能引入的乐观偏倚，'
    '另以不含 response 协变量的设置重复校正，其余参数不变，比较校正后外部 AUC 的变化。'))

p52 = find('软件与可复现性。')
print('2.10', replace_in_para(
    p52,
    '并在 Zenodo 归档以获取持久化标识符（DOI），确保结果可完全复现',
    '并已提交 Zenodo 归档，DOI 待分配后补入（见数据可得性声明）'))

p215 = find('数据可得性声明')
print('DAS', replace_in_para(
    p215,
    '（DOI 将在投稿/接收前补全，当前以 DOI pending 占位）',
    '（DOI 待分配，将在接收前补入）'))

p192 = find('我们认为本研究对领域的一个方法学提示在于')
print('4.4', replace_in_para(p192, '（见 3.4 与补充表）', '（见 3.4）'))

doc.save(PATH)
print('saved')
