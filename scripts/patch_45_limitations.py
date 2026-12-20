# -*- coding: utf-8 -*-
"""4.5 局限性：12 条压缩为 6 条（合并同源问题，删除冗余表述）。"""
import re
from docx import Document

MD = r"G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md"
DOCX = r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx"

ITEMS = [
    ("外部验证不可评估，且覆盖范围有限",
     "GSE176307（n=87）与 GSE328930（n=63）的 full_model AUC（0.462、0.441）由 26/39 个特征被 0 填充产生，"
     "既非性能下界也不是泛化估计；共有特征模型在 GSE176307 为 0.741，但其训练集 OOF AUC 仅 0.509，在 GSE328930 仅 0.527–0.568，"
     "故本文不主张转录组信号可稳健跨队列迁移。样本量小使置信区间偏宽、亚组精度有限（desert 型 n=69、女性 n=65）；"
     "跨癌种在 GSE78220（n=27）AUC 0.481；PCD4989g 与 IMmotion150 因 EGA 受控访问未获授权而未纳入。"
     "full 模型的真实外部性能只能由具备完整临床与生物标志物数据的大队列评估。"),
    ("形态学模态的证据边界",
     "形态学增量在非 ICI 治疗的 TCGA-BLCA 生存终点上评估，不能外推为 ICI 获益预测；所用特征为病理基础模型的 slide-level 嵌入主成分，"
     "属数据驱动的隐式表征，无法回答“哪类组织学形态”在起作用；图 5 的 C-index 0.60 线只是展示筛选参考，"
     "是否入选多模态集成由似然比检验与 ΔC-index 的置信区间判定（如 TiTAN Δ=+0.093、LRT p=0.0005 却未越线）。"),
    ("机制数据来自非治疗队列，分辨率受限",
     "单细胞（GSE135337）与空间（GSE171351）队列均未接受 ICI 治疗，机制结论基于细胞与空间定位而非治疗应答的纵向验证；"
     "GSE135337 质控后 T 细胞仅 1.3%（528/40,346），res=0.8 下未解析出独立的 CAF 与内皮细胞簇，"
     "提示肿瘤细胞富集与解离偏好，基质相关定位需在更高分辨率或更多数据集中复核。"),
    ("机制关联强度有限，程序之间高度共线",
     "程序分与 ICI 应答的关联经 BH 校正后未达 FDR<0.05，空间邻域检验在 Visium 分辨率下为阴性，"
     "单细胞的高 fold 部分反映标记基因身份；tcell_inflamed 与 immune_effector（ρ=0.87）、fibroblast_caf 与 immune_exclusion（ρ=0.75）"
     "高度相关，说明这些“独立”程序部分捕获同一微环境信号，因此 SHAP 的边际重要性需在共线性背景下解读，不宜视为各自的独立贡献。"),
    ("主模型选择是设计约束，而非性能结论",
     "以 full_model 为主模型是为覆盖全部模态并完成外部归因，但其判别力与校准均未优于更简的 clinical+biomarkers"
     "（AUC 0.764、HL p=0.192），后者更适合作为外部验证与临床转化的候选方案；未将其单独设为主模型，"
     "是因为本研究的全部外部验证都在 full_model 口径上完成（见 2.4）。"),
    ("缺乏预注册与独立留出验证",
     "本研究未进行方案预注册，形态学主成分筛选、亚组划分与部分终点选择均在同一公开队列内完成，存在数据驱动的选择空间；"
     "除训练集交叉验证外未提供独立留出验证，形态学增量、亚组差异与单细胞富集等阳性结果均应视为待外部复现的探索性发现。"),
]

NEW_LINES = ["%d. **%s**：%s" % (i + 1, t, b) for i, (t, b) in enumerate(ITEMS)]


def patch_md():
    with open(MD, "r", encoding="utf-8") as f:
        lines = f.read().split("\n")
    start = next(i for i, ln in enumerate(lines) if ln.strip() == "### 4.5 局限性")
    idx = [i for i, ln in enumerate(lines) if i > start and re.match(r"^\d+\. \*\*", ln)]
    idx = idx[:12]
    assert len(idx) == 12, f"md 条目数 {len(idx)}"
    assert idx == list(range(idx[0], idx[0] + 12)), "md 条目不连续"
    lines[idx[0]:idx[-1] + 1] = NEW_LINES
    with open(MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("MD patched")


def rebuild(par, num, title, body):
    runs = par.runs
    if len(runs) >= 3 and runs[1].bold:
        runs[0].text = "%d. " % num
        runs[1].text = title
        runs[2].text = "：" + body
        for r in runs[3:]:
            r.text = ""
    else:
        runs[0].text = "%d. " % num
        for r in runs[1:]:
            r.text = ""
        r1 = par.add_run(title)
        r1.bold = True
        par.add_run("：" + body)


def patch_docx():
    d = Document(DOCX)
    ps = d.paragraphs
    start = next(i for i, p in enumerate(ps) if p.text.strip() == "4.5 局限性")
    items = [p for p in ps[start:] if re.match(r"^\d+\. ", p.text)]
    # 只取本节条目（到 4.6 之前）
    end = next(i for i, p in enumerate(ps[start:], start) if p.text.strip() == "4.6 未来研究方向")
    items = [p for p in ps[start:end] if re.match(r"^\d+\. ", p.text)]
    assert len(items) == 12, f"docx 条目数 {len(items)}"
    for i, (p, (t, b)) in enumerate(zip(items[:6], ITEMS), 1):
        rebuild(p, i, t, b)
    for p in items[6:]:
        p._element.getparent().remove(p._element)
    d.save(DOCX)
    print("DOCX patched")


if __name__ == "__main__":
    patch_md()
    patch_docx()
