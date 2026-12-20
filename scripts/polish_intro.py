# -*- coding: utf-8 -*-
"""引言润色：修事实表述、病句、超长句，删自夸词。md | docx"""
import json
import re
import sys
from pathlib import Path
from docx import Document

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
MD = ROOT / 'manuscript_zh_revised_v2.md'

P1 = ('尿路上皮癌（urothelial carcinoma, UC）占膀胱癌的 90% 以上，而膀胱癌是全球第十大常见恶性肿瘤。'
      '以 PD-1/PD-L1 抑制剂为代表的免疫检查点抑制剂（immune checkpoint inhibitor, ICI）已改变晚期 UC 的治疗格局：'
      'atezolizumab、pembrolizumab 等先后获批用于铂类化疗失败后的二线治疗，一线单药用于不适合顺铂人群的适应症亦曾获批。'
      '然而即便在 PD-L1 高表达人群中，客观缓解率也仅约 20%–30%（Sharma et al., 2017），多数患者存在原发耐药；'
      '加之免疫相关不良事件与高昂费用，“筛选真正获益人群”始终是未解的临床问题。')

P2 = ('现有可用于 ICI 决策的生物标志物均不充分：PD-L1 免疫组化（immunohistochemistry, IHC）受抗体克隆、'
      '评分阈值与瘤内异质性影响，预测效能有限；肿瘤突变负荷（tumor mutational burden, TMB）虽在 UC 中屡有报道，'
      '但单维度指标难以刻画多细胞参与的耐药机制。近年证据进一步表明，UC 的 ICI 耐药不只由肿瘤细胞内在因素决定，'
      '也与肿瘤微环境（tumor microenvironment, TME）密切相关（Chen and Mellman, 2017; Mariathasan et al., 2018）：'
      '癌相关成纤维细胞（CAF）、内皮细胞与髓系细胞（如 SPP1+ 巨噬细胞）构成的基质屏障被认为参与免疫耐药。'
      '但该屏障是否在空间上物理性排斥效应 T 细胞、形成“免疫排除型（excluded）”微环境，'
      '在常规转录组与 10x Visium 分辨率下尚未确证（Wu et al., 2026）；本研究亦未检出空间排斥（见 3.10）。')

P3 = ('将这类 TME 耐药机制以可计算的通路程序形式纳入临床级预测模型，同时在单细胞与空间分辨率上刻画其细胞来源，'
      '目前仍属空白。技术层面还存在三处缺口：其一，多数模型只在单一队列内构建并交叉验证，'
      '外部队列样本量普遍偏小、临床与生物标志物字段缺失严重，外部 AUC 的置信区间常常跨越 0.5，泛化能力无法被可靠判定；'
      '其二，转录组、临床与病理形态学的整合多停留在特征拼接，缺少各模态增量价值与校准的量化比较；'
      '其三，预测分数与耐药机制相互脱节，缺少细胞类型与空间结构层面的解释，难以指向后续靶点。')

P4 = ('本研究构建一个整合临床、生物标志物、转录组耐药程序与 H&E 全切片形态学的多模态 ICI 应答预测框架，'
      '并对模型所依赖的耐药信号作单细胞与空间层面的机制验证。具体而言：以 IMvigor210 为训练队列，'
      '在患者级嵌套交叉验证下评估判别力与校准；在多个独立外部队列（含前瞻性 II 期 DUTRENEO 试验）中检验泛化，'
      '并对泛化偏差作归因，量化公开队列字段完整度对模型评估的影响；以 TRACE 病理基础模型嵌入检验形态学模态的增量价值；'
      '最后以 GSE135337 与 GSE171351 为载体，用非循环检验（程序分—应答直接关联、单细胞基质细胞定位）'
      '评估耐药信号的机制相关性，避免循环富集论证。')

NEW = [
    ('尿路上皮癌（urothelial carcinoma, UC）', P1),
    ('目前临床实践中用于 ICI 决策的生物标志物', P2),
    ('在技术层面，当前 UC ICI 应答预测研究', P3),
    ('本研究旨在构建一个整合临床', P4),
]


def patch_md():
    lines = MD.read_text(encoding='utf-8').split('\n')
    n = 0
    for i, ln in enumerate(lines):
        for anchor, new in NEW:
            if ln.startswith(anchor):
                lines[i] = new
                n += 1
    assert n == 4, n
    MD.write_text('\n'.join(lines), encoding='utf-8')
    print('md ok', n)


def patch_docx():
    data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
    path = data['data']['document']['content']
    doc = Document(path)
    ps = doc.paragraphs
    for anchor, new in NEW:
        hits = [p for p in ps if p.text.startswith(anchor)]
        assert len(hits) == 1, (anchor, len(hits))
        p = hits[0]
        assert len(p.runs) == 1, (anchor, len(p.runs))
        p.runs[0].text = new
    doc.save(path)

    doc = Document(path)
    ps = doc.paragraphs
    i1 = next(i for i, p in enumerate(ps) if p.style.name.startswith('Heading') and p.text.strip().startswith('1. 引言'))
    tot = 0
    for i in range(i1 + 1, i1 + 5):
        c = len(re.findall(r'[\u4e00-\u9fff]', ps[i].text))
        tot += c
        print(f'[{c}字] {ps[i].text[:30]}…')
    print('引言合计', tot, '汉字')
    bad = re.findall(r'被假说|两张皮|创新性地|高估或低估', ''.join(p.text for p in ps))
    print('问题词残留:', bad)


if sys.argv[1] == 'md':
    patch_md()
else:
    patch_docx()
