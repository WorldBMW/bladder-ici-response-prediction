import sys, re, copy
from docx import Document

path = sys.argv[1]
doc = Document(path)
paras = doc.paragraphs

def find_one(pred, label):
    hits = [p for p in paras if pred(p.text)]
    if len(hits) != 1:
        print('ABORT %s -> %d hits' % (label, len(hits)))
        sys.exit(1)
    return hits[0]

def set_text_keep_fmt(p, new_text):
    runs = p.runs
    if not runs:
        print('ABORT no runs:', p.text[:40])
        sys.exit(1)
    runs[0].text = new_text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)

# ---------- E1 摘要口径 ----------
p = find_one(lambda t: '0.462 系 0 填充伪影' in t, 'E1 abstract')
set_text_keep_fmt(p, p.text.replace(
    '外部队列缺失 26/39 个特征，0.462 系 0 填充伪影，共有特征的 0.741 亦非迁移成功。',
    '外部队列缺失 26/39 个特征，0.462 与 0.741 都是输入不完整条件下的数值：前者不具性能含义，后者亦非迁移成功。'))

# ---------- E2 结论首句 ----------
p = find_one(lambda t: t.startswith('bulk 转录组的 ICI 耐药程序分不携带肿瘤细胞的耐药信息'), 'E2 conclusion')
set_text_keep_fmt(p, p.text.replace(
    'bulk 转录组的 ICI 耐药程序分不携带肿瘤细胞的耐药信息：',
    'bulk 转录组的 ICI 耐药程序分主要随髓系与基质成分升高，而非肿瘤细胞状态：'))

# ---------- E5 3.4 增补：0.741 与 0.509 的自洽解释 ----------
anchor = find_one(lambda t: '经 pyComBat 批次校正后 full_model 升至 0.622' in t, 'E5 anchor 3.4')
tpl = anchor
new_p = copy.deepcopy(tpl._p)
anchor._p.addnext(new_p)
from docx.text.paragraph import Paragraph
np = Paragraph(new_p, tpl._parent)
for r in np.runs[1:]:
    r._r.getparent().remove(r._r)
np.runs[0].text = ('0.741 与训练集 0.509 的落差本身也是组成读数的一种表现：若通路程序分的样本间变异主要由免疫与基质细胞占比'
                   '决定，它与应答的相关强度就取决于该队列的组成分布——GSE176307 仅 87 例、16 个事件，bootstrap 区间宽达 '
                   '0.612–0.857，组成差异足以把点估计推到 0.74 或 0.46。外部数值的这种不稳定不是对本文主张的反证，而是其预期'
                   '后果：以组成读数作预测输入，跨队列的可迁移性本就不该被期待。')

# ---------- E3/E4 3.3 末尾增补两段 ----------
anchor2 = find_one(lambda t: t.startswith('为检验上述过度自信对临床决策分析的影响'), 'E3 anchor 3.3')
def add_after(anchor_para, text):
    el = copy.deepcopy(anchor_para._p)
    anchor_para._p.addnext(el)
    para = Paragraph(el, anchor_para._parent)
    for r in para.runs[1:]:
        r._r.getparent().remove(r._r)
    para.runs[0].text = text
    return para

p_struct = add_after(anchor2,
    '训练队列的技术结构也需要交代：以表达矩阵前 5 个主成分单独预测应答，5 折交叉验证 AUC 为 0.661（GSE176307 0.358、'
    'GSE328930 0.524），说明表达主轴同时承载免疫浸润等生物信号与技术变异，单队列内无法完全分离。这一结果不改变主结论'
    '——判别力主要来自临床与生物标志物字段（0.764），而通路程序在扣除组成后不再提供增量——但提示训练集内的绝对 AUC '
    '含有一部分结构信息，因此本文只作队列内的相对比较，不把 0.755 当作可迁移的性能水平（补充表 S15）。')

p_resid = add_after(anchor2,
    '程序分与细胞组成的分离程度可以直接检验。在 IMvigor210 上以 8 条谱系 marker 富集评分回归扣除组成成分后取残差重估：'
    '残差单独判别应答的 AUC 为 0.402（低于随机，方向与 OR<1 一致，即残余信号指向非应答），残差与应答的关联为每升高 1 SD '
    'OR=0.67（p=0.008），经 BH 校正后 FDR=0.056，属边缘；把 11 个程序残差并入 28 维临床+生物标志物模型后，OOF AUC 由 '
    '0.764 降至 0.725（ΔAUC −0.039，p=0.120）。程序分中可预测应答的部分因此基本由细胞组成承载，扣除组成后既不改善判别力，'
    '也不再提供稳定的独立信息（补充表 S15）。')

# 顺序：结构段在前、残差段在后
anchor2._p.addnext(p_struct._p)
p_struct._p.addnext(p_resid._p)

# ---------- E6 删除内部备注行 ----------
p = find_one(lambda t: t.startswith('字数与图表'), 'E6 wordcount line')
p._p.getparent().remove(p._p)

# ---------- E7 内部编号式交叉引用 ----------
pat = re.compile(r'4\.5 第 ?[0-9、，]+ ?条')
n_fixed = 0
for para in doc.paragraphs:
    for r in para.runs:
        if pat.search(r.text):
            r.text = pat.sub('4.5', r.text)
            n_fixed += 1
print('crossref runs fixed:', n_fixed)

doc.save(path)
print('OK saved')
