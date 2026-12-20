"""在 manuscript_zh_revised.docx 中：
1) 3.9 末尾（3.10 前）插入：(3) 去卷积正文 + 图9 + 图10 + (4) 三数据集复现正文；
2) 改写 4.5 第 188、189 段局限性，纳入新增证据。
新段落克隆现有正文段落的 pPr 与首 run 的 rPr，保证排版一致。
"""
from copy import deepcopy
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Emu

ROOT = Path(r"g:\predict\bladder-ici-response-prediction")
DOCX = ROOT / "papers" / "manuscript_zh_revised.docx"
FIG_RVF = ROOT / "results" / "figures" / "deconv_resistance_vs_fractions.png"
FIG_ABL = ROOT / "results" / "figures" / "deconv_model_ablation.png"

doc = Document(str(DOCX))
ps = doc.paragraphs

# --- 捕获引用（在任何修改前） ---
ref_body = ps[134]                 # 正文 Normal 段（克隆样式）
p_310 = ps[143]                    # 3.10 标题：所有新内容插在它之前
p_188 = ps[188]                    # 4.5 局限段（机制验证队列不同源）
p_189 = ps[189]                    # 4.5 局限段（机制证据强度有限）

# 现有图宽度（EMU），新图沿用
fig_w = doc.inline_shapes[0].width
print("existing figure width EMU:", fig_w)


def clone_pPr(src_p, dst_p):
    """把 src 段落 pPr 克隆到 dst（覆盖 dst 原有 pPr）。"""
    src_pPr = src_p._p.find(qn("w:pPr"))
    if src_pPr is None:
        return
    old = dst_p._p.find(qn("w:pPr"))
    if old is not None:
        dst_p._p.remove(old)
    dst_p._p.insert(0, deepcopy(src_pPr))


def first_run_rPr(src_p):
    if not src_p.runs:
        return None
    el = src_p.runs[0]._r.find(qn("w:rPr"))
    return deepcopy(el) if el is not None else None


def insert_text_before(target, text, ref_p):
    """在 target 前插入一个正文段，克隆 ref_p 的段落与首 run 格式。"""
    new_p = target.insert_paragraph_before()
    clone_pPr(ref_p, new_p)
    run = new_p.add_run(text)
    rPr = first_run_rPr(ref_p)
    if rPr is not None:
        run._r.insert(0, rPr)
    return new_p


def insert_image_before(target, img_path, width_emu, ref_p):
    """在 target 前插入一个居中图片段。"""
    new_p = target.insert_paragraph_before()
    clone_pPr(ref_p, new_p)
    # 居中
    pPr = new_p._p.find(qn("w:pPr"))
    if pPr is not None:
        jc = pPr.find(qn("w:jc"))
        if jc is None:
            from docx.oxml import OxmlElement
            jc = OxmlElement("w:jc")
            jc.set(qn("w:val"), "center")
            pPr.append(jc)
        else:
            jc.set(qn("w:val"), "center")
    run = new_p.add_run()
    run.add_picture(str(img_path), width=Emu(width_emu))
    return new_p


def set_para_text(p, text, ref_p):
    """重写段落文本，保留 ref_p 首 run 的 rPr 格式。"""
    # 移除所有 run
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    run = p.add_run(text)
    rPr = first_run_rPr(ref_p)
    if rPr is not None:
        run._r.insert(0, rPr)
    return p


# ============================================================
# (3) 去卷积正文
# ============================================================
P3 = ("(3) IMvigor210 内 bulk 去卷积：通路程序分是细胞组成的读数。为检验模型所用通路程序分是否"
      "本质上反映肿瘤微环境的细胞组成，本研究以 GSE135337 单细胞计数矩阵为参考（log2(CPM+1)，"
      "选取跨谱系变异系数最高的 1500 个基因），对 IMvigor210 的 347 例 bulk RNA-seq 原始计数"
      "（log2(CPM+1)）按样本做非负最小二乘（NNLS）去卷积，估计每例的髓系、上皮与淋巴系比例"
      "（运行环境无 R，故以纯 Python NNLS 实现，其优化目标与 CIBERSORT/MuSiC 核心一致）。"
      "去卷积有效性经谱系标记基因校验：估计的淋巴系比例与 CD3E（ρ=0.888）、CD8A（ρ=0.817）"
      "表达高度相关，上皮与 KRT19（ρ=0.523）、髓系与 SPP1（ρ=0.387）显著相关，表明比例估计"
      "捕获了真实的细胞组成信号。在此基础上做三项检验：①Spearman 相关显示 resistance_score "
      "与上皮比例显著负相关（ρ=−0.579，p=1.6×10⁻³²）、与淋巴系比例显著正相关（ρ=+0.480，"
      "p=2.0×10⁻²¹），程序层面 fibroblast_caf（ρ=+0.705）、immune_exclusion（ρ=+0.627）与"
      "基质/髓系比例同向、immune_effector（ρ=−0.601）反向，均与耐药程序的生物学预期一致"
      "（图 9）；②偏相关分析中，resistance_score 与髓系比例的原始相关（r=−0.137，p=0.011）"
      "在控制上皮比例后仍存在，但进一步控制淋巴系比例后消失（r=+0.011，p=0.84），提示"
      "髓系—resistance 关联由淋巴系组成所中介或与之共线；③模型增量消融（n=298 配对 OOF，"
      "DeLong 检验）显示，将任一细胞组成变量（髓系/上皮/淋巴系/全部组成）加入基线临床模型均"
      "不产生显著增量（ΔAUC −0.010～−0.028，p>0.4），通路程序在任一组成变量之上亦仅保留"
      "正向但不显著的增量，髓系在通路程序之上的增量近乎为零（ΔAUC +0.0004，p=0.99）（图 10）。"
      "综合三项检验：通路程序分与去卷积估计的细胞组成高度耦合，二者在预测 IMvigor210 应答时"
      "提供的是高度重叠的信息——这既支持“程序分是细胞组成读数”的机制解读，也解释了为何单一"
      "程序的独立判别力有限（见 3.2 与 3.9(1)）。")

insert_text_before(p_310, P3, ref_body)

# 图 9 图片 + 题注
insert_image_before(p_310, FIG_RVF, fig_w, ref_body)
insert_text_before(p_310,
    "图 9. IMvigor210 内 bulk 去卷积验证：resistance_score 及各通路程序分与去卷积估计的"
    "细胞类型比例（髓系、上皮、淋巴系）的 Spearman 相关（n=347）。上皮比例与 resistance_score "
    "显著负相关、淋巴系比例显著正相关，屏障/耐药程序与基质比例同向、immune_effector 反向。",
    ref_body)

# 图 10 图片 + 题注
insert_image_before(p_310, FIG_ABL, fig_w, ref_body)
insert_text_before(p_310,
    "图 10. 模型增量消融（n=298 配对 OOF，DeLong 检验）。在基线临床模型之上分别加入细胞组成"
    "变量、通路程序及其组合，任一细胞组成变量均不带来显著增量（ΔAUC −0.010～−0.028，p>0.4），"
    "提示通路程序与细胞组成提供高度重叠的预测信息。",
    ref_body)

# ============================================================
# (4) 三数据集复现正文
# ============================================================
P4 = ("(4) 独立外部单细胞数据集的方向复现（GSE169379、GSE222315）。为检验 3.9(2) 中"
      "程序—细胞类型富集方向是否为 GSE135337 单数据集的偶然结果，本研究在两个独立外部单细胞"
      "数据集上以完全相同的判据独立复现：GSE169379（snRNA-seq，含配对癌旁 non_tumor 与 MIBC "
      "肿瘤两部分，合并后 67,988 细胞，其中 59,770 为肿瘤上皮）与 GSE222315（10x，9 例膀胱癌"
      " + 4 例配对癌旁，合并后约 13 万细胞）。两数据集均按统一 marker 面板独立注释（以保证细胞"
      "类型命名与判据严格对齐）、统一 log1p CPM 归一化，并以 500 次表达分位匹配置换计算 fold "
      "enrichment 与经验 p；判据与 3.9(2) 一致——阴性：fibroblast_caf/endothelial/"
      "immune_exclusion 在 Epithelial_tumor 中 fold<1 且 p>0.05；阳性：myeloid 在 Macrophage/"
      "SPP1_macrophage 中 fold>1 且 p<0.05；预设门槛为方向在 ≥2 个独立数据集一致。结果"
      "（完整数值见 results/metrics/external_scrna_enrichment.csv 与 "
      "external_replication_consistency.json）：全部 5 条可检验判据在 3 个数据集（GSE135337、"
      "GSE169379、GSE222315）上 3/3 方向完全一致——阴性端 fibroblast_caf 在 Epithelial 的 fold "
      "分别为 0.033/0.451/0.221（p 均=1.0 或 >0.5），endothelial 为 0.868/0.651/0.149，"
      "immune_exclusion 为 0.179/0.985/0.638（p 均>0.5），均在上皮中不富集；阳性端 myeloid 在 "
      "Macrophage 的 fold 为 13.5/3.09/9.40（p≤0.006）、在 SPP1_macrophage 为 4.34/2.57/9.98"
      "（p≤0.046），均在髓系细胞富集。需如实说明：myeloid 在 Monocyte 的判据在三个数据集中均无"
      "可检验行（marker 注释未分出独立单核细胞簇，为 N/A 而非失败）；且 GSE169379 与 GSE222315 "
      "均无 ICI 治疗标签，故本复现仅验证“信号来源方向”的跨数据集稳健性，不构成对应答预测的"
      "独立验证。尽管如此，在 3 个独立数据集、合计逾 20 万细胞上方向完全一致，显著加强了"
      "“屏障/耐药程序信号由髓系/基质细胞而非肿瘤上皮驱动”这一机制结论的普适性，回应了局限中"
      "原先提出的“需在更多单细胞数据集交叉验证”。")
insert_text_before(p_310, P4, ref_body)

# ============================================================
# 4.5 局限性改写
# ============================================================
L188 = ("机制验证队列与训练队列不同源：单细胞（GSE135337）与空间（GSE171351）队列未接受 ICI "
        "治疗，机制结论基于耐药程序的细胞/空间定位，而非治疗应答的直接纵向验证。GSE135337 经"
        "严格质控与去双细胞后 T 细胞仅占 1.3%（528/40,346），且在 Leiden res=0.8 下未解析出"
        "独立的 CAF 与内皮细胞簇，提示该数据集存在肿瘤细胞富集与解离偏好、稀有基质细胞分辨率"
        "有限。为回应这一局限，本研究补充在两个独立外部单细胞数据集（GSE169379、GSE222315）上"
        "以统一判据复现程序—细胞类型富集方向，结果 5 条可检验判据在 GSE135337、GSE169379、"
        "GSE222315 三个数据集上 3/3 方向一致（详见 3.9(4)），显著加强了机制结论的跨数据集"
        "稳健性；但仍需如实说明，这两个外部数据集均无 ICI 治疗标签，仅验证信号来源方向而非"
        "应答预测，且三个数据集中均未解析出独立的单核细胞簇（myeloid@Monocyte 判据为 N/A），"
        "故 CAF/内皮/单核细胞的精细定位仍需更高分辨率数据进一步确认。")
set_para_text(p_188, L188, ref_body)

L189 = ("机制证据强度有限：单一通路程序与 ICI 应答的关联经 BH 多重检验校正后未达 FDR<0.05，"
        "空间邻域距离检验在 Visium 分辨率下为阴性，且单细胞高 fold 部分反映标记基因身份，故"
        "机制结论应视为方向性提示而非确证。值得注意的是，本研究新增的三数据集方向复现"
        "（3.9(4)，3/3 一致）与 bulk 去卷积耦合检验（3.9(3)）从独立角度一致支持"
        "“屏障/耐药程序信号由髓系/基质细胞而非肿瘤上皮驱动”，提升了方向性结论的可信度；但这些"
        "证据仍非治疗应答的因果确证，需在治疗配对队列中以更高分辨率（如单细胞空间转录组）"
        "进一步验证。")
set_para_text(p_189, L189, ref_body)

# 保存
doc.save(str(DOCX))
print("SAVED:", DOCX)
print("inline images now:", len(Document(str(DOCX)).inline_shapes))
print("DONE")
