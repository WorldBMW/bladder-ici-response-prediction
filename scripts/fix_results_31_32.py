# -*- coding: utf-8 -*-
"""3.1 / 3.2 校验修复 + 润色。
- 修表 2 full_model 行（误加粗、AUC 空）
- 补表 1 两个单细胞复现队列、修正样本量口径、表注补说明
- 表 3 按表注加粗未达显著的关键比较
- 重写 3.1/3.2 叙述段，段 77 局部收紧
"""
import copy
import sys
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table

PATH = sys.argv[1]
doc = Document(PATH)
body = doc.element.body
children = list(body)


def para(i):
    return Paragraph(children[i], doc)


def set_para_text(p, text, bold_spans=None):
    """整段重写：保留首 run 格式，bold_spans 为需要加粗的子串列表。"""
    runs = p.runs
    if not runs:
        raise SystemExit(f'no run at {p.text[:30]}')
    base = runs[0]
    base.text = ''
    for r in runs[1:]:
        r.text = ''
    # 用首个 run 承载全文，再按 bold_spans 拆分
    if not bold_spans:
        base.text = text
        return
    # 简单实现：依次在 base 写入前段，然后复制 run 加粗写强调段
    cursor = 0
    from docx.oxml.ns import qn
    last_run_el = base._r
    for span in bold_spans:
        pos = text.find(span, cursor)
        if pos < 0:
            continue
        if pos > cursor:
            r = copy.deepcopy(base._r)
            base._r.addprevious(r)
            Paragraph_r = r
            from docx.text.run import Run
            Run(Paragraph_r, p).text = text[cursor:pos]
        r = copy.deepcopy(base._r)
        base._r.addprevious(r)
        from docx.text.run import Run
        run_new = Run(r, p)
        run_new.bold = True
        run_new.text = span
        cursor = pos + len(span)
    if cursor < len(text):
        r = copy.deepcopy(base._r)
        base._r.addprevious(r)
        from docx.text.run import Run
        Run(r, p).text = text[cursor:]
    return


def simple_replace(p, pairs):
    n = 0
    for old, new in pairs:
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                n += 1
    return n


def set_cell_text(cell, text):
    paras = cell.paragraphs
    first = paras[0]
    for extra in paras[1:]:
        extra._p.getparent().remove(extra._p)
    runs = first.runs
    if not runs:
        first.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r.text = ''


def set_row_bold(row, bold):
    for cell in row.cells:
        for p in cell.paragraphs:
            for r in p.runs:
                if r.text.strip():
                    r.bold = bold


# ---------- 1) 正文段落重写 ----------
P55 = (
 '本研究共整合 11 个公开数据集：应答预测训练用 IMvigor210（n=298 可评估）；外部应答验证用 GSE176307 与 GSE328930；'
 '跨癌种验证用 GSE78220；生存终点用 UC_GENOME、TCGA-BLCA 与 GSE32894；机制验证用 GSE135337（单细胞）与 GSE171351（空间），'
 '另以 GSE169379 与 GSE222315 两个单细胞队列对细胞类型定位做跨数据集复现。各队列的样本量、应答者数与用途见表 1。'
 '训练集应答率为 22.8%；外部队列中 GSE176307 为 18.4%（16/87），GSE328930（DUTRENEO 新辅助）为 52.4%（33/63），'
 '两者的差异与治疗线数和方案不同有关。'
)
P62 = (
 '在 IMvigor210 训练集（n=298）上，full_model（39 特征）的 OOF AUC 为 0.755（95% CI 0.686–0.817），'
 '平均精度（average precision，AP）为 0.509，AUC 高于三个单模态模型（图 2、表 2）。三个单模态模型的判别力呈明显梯度：'
)
P66 = (
 '按简约性原则并列报告的最简组合 clinical+biomarkers（28 特征）反而取得本队列最高 AUC'
 '（0.764，95% CI 0.700–0.827；AP 0.478），校准也优于 full_model（斜率 0.627 vs 0.633，ECE 0.052 vs 0.066，'
 'HL p=0.192 vs 0.040；补充表 S7）。也就是说，39 特征主模型额外引入的 11 个通路程序既没有提升判别力，也没有改善概率可靠性（见 3.3）。'
)
P67 = (
 '为量化各模态的增量价值，在相同 298 例样本的配对 OOF 预测上做了 DeLong 检验、净重新分类改善（NRI）与综合判别改善（IDI）分析（表 3）。'
 '增量几乎全部来自生物标志物块：临床模型加入生物标志物后 AUC 由 0.630 升至 0.764'
 '（ΔAUC +0.135，DeLong p=0.048，IDI +0.129，p<0.001）。反之，在已含临床与生物标志物的模型上再加入通路程序，判别力没有改善'
 '（full 0.755 vs clinical+biomarkers 0.764，ΔAUC −0.009，DeLong p=0.880，IDI −0.003，p=0.885，连续 NRI 仅 +0.059）；'
 '通路程序加入临床模型（clinical+pathway vs clinical，ΔAUC −0.015，p=0.841）或加入生物标志物模型'
 '（biomarkers+pathway vs biomarkers，ΔAUC +0.031，p=0.670）同样未达显著。'
 '单个生物标志物中，TMB 的预测 AUC 为 0.728，PD-L1 IC 为 0.618，与既往报道一致。'
 '这些结果说明，转录组通路程序在本队列内提供的互补信息有限，其价值更多体现在机制可解释性与外部共有特征验证（见 3.4），'
 '而非训练集内的增量性能。信号存在却不带来样本级增量，需要一个来源层面的解释：若这些程序在样本间的变异主要由细胞组成差异驱动，'
 '而非肿瘤细胞自身状态，它们在样本级预测中本就不应提供超出细胞组成的信息。3.9 的细胞类型定位直接检验这一解释。'
)

GUARD = {55: '公开数据集', 62: 'full_model', 66: 'clinical+biomarkers', 67: 'DeLong'}
for i, txt in ((55, P55), (62, P62), (66, P66)):
    p = para(i)
    assert GUARD[i] in p.text, (i, p.text[:40])
    set_para_text(p, txt)
    print(i, 'rewritten', len(p.text))

p = para(67)
assert GUARD[67] in p.text
set_para_text(p, P67, bold_spans=['生物标志物块'])
print(67, 'rewritten with bold span', len(p.text))

# ---------- 2) 段 77 局部收紧 ----------
p77 = para(77)
pairs = [
 ('为回应本领域常规要求，在完全相同的 298 例 IMvigor210 可评估样本与相同应答标签上，将本模型与已发表的 ICI 应答预测指标进行配对对比（表 4）。',
  '在完全相同的 298 例 IMvigor210 可评估样本与相同应答标签上，将本模型与已发表的 ICI 应答预测指标做配对对比（表 4）。'),
 ('本研究 full_model 的 OOF AUC=0.755，数值上略高于其余对比方法',
  'full_model 的 OOF AUC 为 0.755，数值上略高于其余对比方法'),
 ('需如实说明四点：', '需说明四点：'),
 ('故本文将通路程序明确定位为', '故本文将通路程序定位为'),
]
n = simple_replace(p77, pairs)
print('77 replaced', n)
if n < 4:
    print('WARN: 段 77 替换不完全，请人工检查')

# ---------- 3) 表 2（tables[1]）修 full_model 行 ----------
t2 = doc.tables[1]
full_row = None
for row in t2.rows:
    if row.cells[0].text.strip().startswith('full_model'):
        full_row = row
        break
assert full_row is not None
set_row_bold(full_row, False)
set_cell_text(full_row.cells[3], '0.755（0.686–0.817）')
print('table2 full_model row fixed:', [c.text for c in full_row.cells])

# ---------- 4) 表 3（tables[2]）加粗未达显著的关键比较 ----------
t3 = doc.tables[2]
BOLD_TARGETS = ('full vs clinical+biomarkers', 'clinical+pathway vs clinical', 'biomarkers+pathway vs biomarkers')
done = []
for row in t3.rows[1:]:
    key = row.cells[0].text.strip()
    if key in BOLD_TARGETS:
        set_row_bold(row, True)
        done.append(key)
print('table3 bolded:', done)

# ---------- 5) 表 1（tables[0]）：加两行 + 改样本量 + 表注补充 ----------
t1 = doc.tables[0]
rows = {r.cells[0].text.strip(): r for r in t1.rows[1:]}

# GSE176307 / GSE328930 样本量口径
if 'GSE176307' in rows:
    set_cell_text(rows['GSE176307'].cells[3], '88')
    set_cell_text(rows['GSE176307'].cells[4], '87 / 16')
for k in rows:
    if k.startswith('GSE328930'):
        set_cell_text(rows[k].cells[3], '66')
        set_cell_text(rows[k].cells[4], '63 / 33')

NEW_ROWS = [
    ['GSE169379', '单细胞复现', '膀胱癌', '26 份样本', '—', 'scRNA-seq'],
    ['GSE222315', '单细胞复现', '膀胱癌', '9 例肿瘤 + 4 例正常', '—', 'scRNA-seq'],
]
tmpl_tr = t1.rows[-1]._tr
for vals in NEW_ROWS:
    new_tr = copy.deepcopy(tmpl_tr)
    tmpl_tr.addprevious(new_tr)
    new_row = t1.rows[len(t1.rows) - 2]
    for ci, v in enumerate(vals):
        set_cell_text(new_row.cells[ci], v)
    print('added row', vals[0])

# 表注补充
p60 = para(60)
tail = ('；GSE169379 与 GSE222315 为单细胞外部复现队列（分别为 26 份样本与 9 例肿瘤加 4 例正常组织），'
        '仅用于核对细胞类型定位的方向一致性（见 2.7、3.9）。另需说明：GSE176307 与 GSE328930 的表达矩阵分别含 88 与 66 例，'
        '其中具可评估应答标签者为 87 与 63 例，正文的 n 均指后者。')
# 去掉表注末尾句号后追加
last_run = None
for r in p60.runs:
    if r.text.strip():
        last_run = r
assert last_run is not None
if last_run.text.rstrip().endswith('。'):
    last_run.text = last_run.text.rstrip()[:-1] + tail + '。'
else:
    last_run.text = last_run.text + tail + '。'
print('table1 note extended')

doc.save(PATH)
print('saved')
