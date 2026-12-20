# -*- coding: utf-8 -*-
"""2.1 润色：调序、去重复列举、修语法与交叉引用写法。docx|md。"""
import sys
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph

PAIRS = [
    # 第一段：来源→汇总→合规，比原顺序更顺；删元话语
    ('本研究为公开数据集的二次分析，数据来自 GEO、TCGA、EGA 与公开 R 数据包，符合各数据集使用协议；'
     '不涉及人类受试者新样本采集，无需额外伦理审批与知情同意。全部队列、样本量、用途与关键字段汇总于表 1，'
     '各队列在具体分析中的取舍与限制随对应方法说明，正文不再单列队列清单。',
     '本研究为公开数据集的二次分析，数据取自 GEO、TCGA、EGA 与已发表的 R 数据包，队列、样本量、用途与'
     '关键字段汇总于表 1，各队列在具体分析中的取舍与限制随对应方法说明。分析不涉及人类受试者新样本采集，'
     '符合各数据集的使用协议，无需额外伦理审批与知情同意。'),
    # 第二段：删与前句重复的“原始尺度差异…由这一步吸收”
    ('按同一顺序处理：基因符号统一大写并按 symbol 去重（重复基因取均值），再换算至 log2(CPM+1)，'
     '以消除 counts、TPM 与 FPKM 等不同定量流程造成的尺度差异；原始尺度差异（IMvigor210 为 RNA-seq counts、'
     'GSE176307 为 salmon 定量 TPM、GSE328930 为 counts）由这一步吸收，使后续通路程序分与建模在同一特征空间内可比。',
     '按同一流程处理：基因符号统一大写、按 symbol 去重（重复基因取均值），再换算为 log2(CPM+1)，'
     '以消除不同定量流程（IMvigor210 为 RNA-seq counts、GSE176307 为 salmon 定量 TPM、GSE328930 为 counts）'
     '造成的尺度差异，使后续通路打分与建模处于同一尺度。'),
    # “按 scanpy”不成话；交叉引用统一写“见 X.Y”
    ('单细胞数据按 scanpy 单独质控与标准化（2.7），空间数据使用 GSE171351 提供的合并 h5ad 对象直接打分（2.8）。',
     '单细胞数据用 scanpy 单独质控与标准化（见 2.7），空间数据直接使用 GSE171351 提供的合并 h5ad 对象打分（见 2.8）。'),
]

if sys.argv[1] == 'md':
    p = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
    t = p.read_text(encoding='utf-8')
    for old, new in PAIRS:
        c = t.count(old)
        print('md', c, old[:18])
        assert c == 1, (old[:18], c)
        t = t.replace(old, new)
    p.write_text(t, encoding='utf-8')
    raise SystemExit

doc = Document(sys.argv[1])
paras = [Paragraph(c, doc) for c in doc.element.body.iterchildren() if c.tag.endswith('}p')]
for old, new in PAIRS:
    hits = [p for p in paras if old in p.text]
    assert len(hits) == 1, (old[:18], len(hits))
    p = hits[0]
    done = False
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new, 1)
            done = True
            break
    if not done:
        full = ''.join(r.text for r in p.runs)
        p.runs[0].text = full.replace(old, new, 1)
        for r in p.runs[1:]:
            r.text = ''
    print('ok', old[:18])
doc.save(sys.argv[1])
print('docx saved')
