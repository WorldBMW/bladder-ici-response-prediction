# -*- coding: utf-8 -*-
"""摘要润色：拆句、修跨癌种表述、给形态学加终点限定、换关键词。md | docx"""
import json
import re
import sys
from pathlib import Path
from docx import Document

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
MD = ROOT / 'manuscript_zh_revised_v2.md'

BG = ('免疫检查点抑制剂（ICI）仅使不足 25% 的晚期尿路上皮癌患者获益。bulk 转录组导出的免疫与耐药通路程序'
      '被广泛用作应答预测标志物，但这些程序由哪类细胞表达、其变异是否只反映细胞组成，尚缺乏直接检验。')

ME = ('以 IMvigor210（n=298，应答率 22.8%）为训练队列，整合临床、生物标志物与 11 项通路程序共 39 维特征'
      '构建 LightGBM 模型，患者级嵌套交叉验证；在 GSE176307、GSE328930 与黑色素瘤队列 GSE78220 上做外部检验；'
      '以 GSE135337 单细胞定位信号来源并在 GSE169379、GSE222315 重复，辅以 GSE171351 空间转录组、'
      'TCGA-BLCA 形态学嵌入与 bulk 谱系 marker 评分。')

RE_ = ('训练集折外 AUC 0.755（95% CI 0.686–0.817）；28 维临床+生物标志物模型判别力相当（0.764）而校准更好'
       '（Hosmer–Lemeshow p=0.192 vs 0.040），加入通路程序未提升判别力（DeLong p=0.880），单独建模仅 0.509。'
       '细胞定位上，myeloid 程序在巨噬细胞富集（fold=13.5，p=0.006），fibroblast_caf 在 31,886 个肿瘤上皮细胞中'
       '不富集（fold=0.033，p=1.000），5 条判据在 3 个单细胞队列方向一致；bulk 层面耐药程序分与 CAF、髓系评分'
       '正相关（ρ=0.69、0.48），与上皮负相关（ρ=−0.23），控制上皮后仍成立，TCGA-BLCA 同向。'
       '外部队列缺失 26/39 个特征，full 模型 0.462 为 0 填充产物；形态学嵌入使非 ICI 队列 TCGA-BLCA 的'
       '生存模型 C-index 由 0.658 升至 0.736。')

CO = ('膀胱癌 ICI 耐药程序的信号主要由髓系与基质细胞承载，肿瘤上皮几乎不承载；样本间程序分差异更多反映'
      '细胞组成而非肿瘤细胞状态，这解释了通路程序为何不带来样本级判别力增量。bulk 耐药标志物的解读与建模'
      '应限于这一细胞来源边界。')

KW = '关键词： 膀胱癌，免疫检查点抑制剂，耐药程序，髓系细胞，单细胞转录组，肿瘤微环境'

NEW = {'背景：': BG, '方法：': ME, '结果：': RE_, '结论：': CO}


def patch_md():
    lines = MD.read_text(encoding='utf-8').split('\n')
    n = 0
    for i, ln in enumerate(lines):
        for k, v in NEW.items():
            if ln.startswith(k) and len(ln) > 40:
                assert ln.startswith(k + ' '), ln[:20]
                lines[i] = k + ' ' + v
                n += 1
        if ln.startswith('关键词'):
            lines[i] = KW
            n += 1
    assert n == 5, n
    MD.write_text('\n'.join(lines), encoding='utf-8')
    print('md ok')


def patch_docx():
    data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
    path = data['data']['document']['content']
    doc = Document(path)
    ps = doc.paragraphs
    for k, v in NEW.items():
        hits = [p for p in ps if p.text.startswith(k) and len(p.text) > 40]
        assert len(hits) == 1, (k, len(hits))
        p = hits[0]
        assert len(p.runs) >= 2, (k, len(p.runs))
        p.runs[0].text = k
        p.runs[1].text = ' ' + v
        for r in p.runs[2:]:
            r._r.getparent().remove(r._r)
    kw = [p for p in ps if p.text.startswith('关键词')]
    assert len(kw) == 1, len(kw)
    p = kw[0]
    if len(p.runs) >= 2:
        p.runs[1].text = KW.split('：', 1)[1]
        for r in p.runs[2:]:
            r._r.getparent().remove(r._r)
    else:
        p.runs[0].text = KW
    doc.save(path)

    doc = Document(path)
    tot = 0
    for p in doc.paragraphs:
        if p.text[:3] in NEW and len(p.text) > 40:
            tot += len(re.findall(r'[\u4e00-\u9fff]', p.text))
            print(f'[{len(re.findall(chr(91)+chr(92)+"u4e00-"+chr(92)+"u9fff"+chr(93), p.text))}字] {p.text[:36]}…')
    print(f'摘要合计 {tot} 汉字 ≈ {tot*0.62:.0f}–{tot*0.65:.0f} 英文词（限 350）')
    print([p.text for p in doc.paragraphs if p.text.startswith('关键词')])


if sys.argv[1] == 'md':
    patch_md()
else:
    patch_docx()
