import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)

BODY = {
    '1.': '外部队列只能单口径评估：GSE176307（n=87）与 GSE328930（n=63）缺失 26/39 个特征，0 填充下的 AUC 既不是性能下界也不是泛化估计，共有特征模型的训练集 OOF AUC 仅 0.509，本文因此不主张转录组信号可稳健跨队列迁移。clinical+biomarkers（AUC 0.764、HL p=0.192）在本队列内更优，但未做外部验证；PCD4989g 与 IMmotion150 需受控访问而未纳入，样本量也使亚组精度有限。',
    '2.': '形态学只在非 ICI 终点上受检验：增量在 TCGA-BLCA 的生存终点评估，不能外推为 ICI 获益预测；特征为病理基础模型的 slide-level 嵌入主成分，属数据驱动的隐式表征，无法回答哪类组织学形态在起作用（补充表 S13）。',
    '3.': '机制证据来自非治疗队列：三个单细胞队列与空间队列均未接受 ICI 治疗，复现的是信号来源方向，而非应答预测；GSE135337 质控后 T 细胞仅 1.3%，无独立 CAF 与内皮簇，且仅 1 例配对癌旁样本，SPP1+ 巨噬细胞的富集部分由该样本驱动。程序分与应答的关联经 BH 校正未达 FDR<0.05，空间邻域在 Visium 分辨率下为阴性；两对程序高度共线（ρ=0.87、0.75），SHAP 的边际重要性不宜视为各程序的独立贡献。',
    '4.': '无预注册与独立留出验证：形态学主成分筛选、亚组划分与部分终点选择均在同一公开队列内完成，形态学增量、亚组差异与单细胞富集等阳性结果应视为待外部复现的探索性发现。',
    '5.': 'bulk 谱系证据止于相对富集：没有同平台、同组织的配对单细胞—bulk 样本，snRNA 参考谱与 bulk 尺度不可比[39]，故只报告 marker 富集评分及其方向性关联，不报告细胞比例；评分与程序分同源于转录组，二者相关不能排除肿瘤纯度、RNA 完整性等共同技术波动。',
}

paras = list(doc.paragraphs)
start = None
for i, p in enumerate(paras):
    if p.text.strip() == '4.5 局限性':
        start = i
        break
if start is None:
    print('ABORT: heading not found')
    sys.exit(1)

end = len(paras)
for j in range(start + 1, len(paras)):
    if paras[j].text.strip().startswith('4.6'):
        end = j
        break
section = paras[start + 1:end]

lead_hit = 0
hit = {k: 0 for k in BODY}

for p in section:
    t = p.text.strip()
    if t == '本研究存在以下五方面局限：':
        p._p.getparent().remove(p._p)
        lead_hit += 1
        continue
    for k, body in BODY.items():
        if t.startswith(k + ' ') or t.startswith(k):
            runs = p.runs
            if not runs:
                continue
            runs[0].text = k + ' ' + body
            for r in runs[1:]:
                r._r.getparent().remove(r._r)
            hit[k] += 1
            break

bad = [k for k, v in hit.items() if v != 1]
if lead_hit != 1 or bad:
    print('ABORT lead=%d hits=%s' % (lead_hit, hit))
    sys.exit(1)

doc.save(path)
print('OK lead=%d hits=%s' % (lead_hit, hit))
