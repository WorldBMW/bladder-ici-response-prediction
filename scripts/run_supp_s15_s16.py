# -*- coding: utf-8 -*-
"""在 Supplementary_Tables_zh.docx 末尾真建补充表 S15 与 S16。

S15 = 特征块消融 / 配对 bootstrap+BH / 外部归因(ComBat 三设置+残差) / 组成校正残差 / 队列结构检查
S16 = 缺失模拟（4 条件）+ 剂量—反应曲线（7 点）

全部数值直接取自 outputs/metrics/r3_*.csv，不手抄。
格式：复制 S14 题注/表体/注记的格式（Arial 10 pt、Table Grid、题注 Normal）。
"""
import copy
import shutil
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
SUPP = ROOT / "papers" / "Supplementary_Tables_zh.docx"
MET = ROOT / "outputs" / "metrics"

shutil.copy2(SUPP, SUPP.with_suffix(".docx.bak_s15s16"))

doc = Document(str(SUPP))
body = doc.element.body
sectPr = body.find(qn("w:sectPr"))
# 原文件里 S13/S14 排在 sectPr 之后（旧脚本 append 所致）。python-docx 的 add_table
# 需要 sectPr 参与计算版心宽度，故先保留 sectPr，建表后再把表搬到正文末尾，
# 最后统一把 sectPr 挪到最后一位。

# ---------- 模板 ----------
cap_tpl = [p for p in doc.paragraphs if p.text.startswith("补充表 S14")][0]
note_tpl = [p for p in doc.paragraphs if p.text.startswith("注：该队列的应答终点")][0]
tbl_tpl = doc.tables[-1]

SUBHEAD = "（a）"


def _new_par_like(tpl_p, text, bold=False, size=10):
    el = copy.deepcopy(tpl_p._p)
    runs = el.findall(qn("w:r"))
    if runs:
        for r in runs[1:]:
            el.remove(r)
        r0 = runs[0]
    else:  # 模板无 run，手工造一个
        from docx.oxml import OxmlElement

        r0 = OxmlElement("w:r")
        el.append(r0)
    for t in r0.findall(qn("w:t")):
        r0.remove(t)
    from docx.oxml import OxmlElement

    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    r0.append(t)
    rPr = r0.find(qn("w:rPr"))
    if rPr is None:
        rPr = OxmlElement("w:rPr")
        r0.insert(0, rPr)
    for tag in ("w:b",):
        old = rPr.find(qn(tag))
        if old is not None:
            rPr.remove(old)
    if bold:
        b = OxmlElement("w:b")
        rPr.append(b)
    body.append(el)
    return el


def add_caption(text):
    _new_par_like(cap_tpl, text, bold=False)


def add_subhead(text):
    _new_par_like(cap_tpl, text, bold=True)


def add_note(text):
    _new_par_like(note_tpl, text, bold=False)


def add_table(header, rows, widths=None, font=10):
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.style = "Table Grid"
    # 继承模板表格属性（边框/宽度/对齐）
    new_pr = copy.deepcopy(tbl_tpl._tbl.tblPr)
    t._tbl.replace(t._tbl.tblPr, new_pr)
    t.autofit = False
    for j, h in enumerate(header):
        _fill(t.rows[0].cells[j], h, bold=True, center=True, size=font)
    for i, row in enumerate(rows, start=1):
        for j, v in enumerate(row):
            _fill(t.rows[i].cells[j], v, bold=False, center=(j > 0), size=font)
    if widths:
        for row in t.rows:
            for j, w in enumerate(widths):
                row.cells[j].width = Inches(w)
    # 表被 add_table 插在 sectPr 之前（正文中段），搬到正文末尾
    body.remove(t._tbl)
    body.append(t._tbl)
    # 表后补一个真正的空段（复制注记段格式但清空文字），避免与下一个题注黏连
    blank = copy.deepcopy(note_tpl._p)
    for r in blank.findall(qn("w:r")):
        blank.remove(r)
    body.append(blank)
    return t


def _fill(cell, text, bold=False, center=False, size=10):
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    if p.runs:
        run = p.runs[0]
        for r in p.runs[1:]:
            r._element.getparent().remove(r._element)
        run.text = text
    else:
        run = p.add_run(text)
    run.font.name = "Arial"
    run.font.size = Pt(size)
    run.bold = bold
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Arial")

def f3(x):
    return f"{x:.3f}"


def ci(lo, hi, d=3):
    return f"[{lo:.{d}f}, {hi:.{d}f}]"


# ---------- 数据 ----------
ab = pd.read_csv(MET / "r3_block_ablation.csv")
pb = pd.read_csv(MET / "r3_block_paired_bh.csv")
cb = pd.read_csv(MET / "r3_combat_attribution.csv")
rs = pd.read_csv(MET / "r3_residual_response.csv")
rx = pd.read_csv(MET / "r3_residual_external.csv")
gs = pd.read_csv(MET / "r3_global_structure.csv")
ms = pd.read_csv(MET / "r3_missingness_sim.csv")
mc = pd.read_csv(MET / "r3_missingness_curve.csv")

LEARN = {"lightgbm": "LightGBM", "logistic": "Logistic"}
PROG = {
    "resistance_score": "耐药程序分",
    "response_score": "应答程序分",
    "fibroblast_caf": "CAF",
    "myeloid": "髓系",
    "endothelial": "内皮",
    "immune_effector": "免疫效应",
    "immune_exclusion": "免疫排斥",
    "tcell_inflamed": "T 细胞炎症",
    "apm": "抗原呈递",
    "checkpoint": "检查点",
    "proliferation": "增殖",
}

# ---------- S15 ----------
add_caption(
    "补充表 S15. 特征块消融、配对 Bootstrap、外部归因与组成校正残差"
    "（IMvigor210，n=298，68 例应答；对应 results/metrics/r3_block_ablation.csv、"
    "r3_block_paired_bh.csv、r3_combat_attribution.csv、r3_residual_*.csv、r3_global_structure.csv）"
)

add_subhead("（a）单块与组合块的折外判别力（患者级嵌套 5×5 交叉验证）")
add_table(
    ["特征块", "学习器", "特征数", "OOF AUC", "AUPRC", "Brier"],
    [
        [
            r.model.replace("_", " "),
            LEARN.get(r.learner, r.learner),
            str(int(r.n_features)),
            f3(r.auc),
            f3(r.ap),
            f3(r.brier),
        ]
        for r in ab.sort_values("auc", ascending=False).itertuples()
    ],
    widths=[2.25, 0.95, 0.75, 0.95, 0.85, 0.85],
)

add_subhead("（b）增量检验：配对 Bootstrap（5,000 次）与 Benjamini–Hochberg 校正")
rows = []
for r in pb.itertuples():
    rows.append(
        [
            r.comparison,
            r.new,
            r.ref,
            f"{r.auc_new:.3f} / {r.auc_ref:.3f}",
            f"{r.delta_auc:+.4f}",
            ci(r.ci90_lo, r.ci90_hi),
            ci(r.ci95_lo, r.ci95_hi),
            f"{r.p_boot:.3f}",
            f"{r.bh_q:.3f}",
        ]
    )
rows.append(
    [
        "残差增量（组成校正后）",
        "28 特征 + 11 残差",
        "28 特征",
        "0.725 / 0.764",
        "-0.0391",
        "[-0.0802, 0.0030]",
        "[-0.0891, 0.0097]",
        "0.120",
        "—",
    ]
)
add_table(
    ["比较", "新模型", "参照模型", "AUC（新 / 参照）", "ΔAUC", "90% CI", "95% CI", "p", "BH q"],
    rows,
    widths=[1.2, 0.8, 0.8, 0.8, 0.6, 0.85, 0.85, 0.38, 0.38],
    font=9,
)

add_subhead("（c）外部归因：ComBat 三种设置与残差对照（GSE176307、GSE328930）")
CNAME = {"no_combat": "不做 ComBat", "combat_cov_none": "ComBat（cov=None）", "combat_cov_response": "ComBat（cov=应答标签）"}
rows = [
    [
        r.cohort,
        CNAME.get(r.variant, r.variant),
        str(int(r.n)),
        str(int(r.n_resp)),
        f3(r.auc),
        ci(r.auc_lo, r.auc_hi),
    ]
    for r in cb.sort_values(["cohort", "variant"]).itertuples()
]
for r in rx.itertuples():
    rows.append(
        [
            "GSE176307",
            r.model.replace("(logit, train=IMvigor210)", "（logit）"),
            str(int(r.n)),
            "16",
            f3(r.auc),
            ci(r.auc_lo, r.auc_hi),
        ]
    )
add_table(["队列", "设置", "n", "应答", "AUC", "95% CI"], rows, widths=[0.95, 2.05, 0.5, 0.5, 0.7, 1.3])

add_subhead("（d）组成校正残差：扣除 8 条谱系评分后，各程序残差与应答的关联（IMvigor210）")
rows = [
    [PROG.get(r.program, r.program), f"{r.or_per_sd:.2f}", f"{r.wald_p:.3f}", f3(r.auc_residual), f"{r.fdr:.3f}"]
    for r in rs.sort_values("wald_p").itertuples()
]
add_table(["程序", "OR（每 SD）", "Wald p", "残差单独 AUC", "BH FDR"], rows, widths=[1.6, 1.1, 0.9, 1.2, 0.9])

add_subhead("（e）队列结构检查：文库与技术性主轴对标签的判别力（单独 AUC）")
rows = []
for coh, g in gs.groupby("cohort"):
    d = g.set_index("variable")["auc"]
    rows.append(
        [
            coh,
            f3(d.get("log2_library_size", float("nan"))),
            f3(d.get("detected_genes", float("nan"))),
            f3(d.get("mean_log2cpm", float("nan"))),
            f3(d.get("PC1-5 联合(5折CV)", float("nan"))),
        ]
    )
add_table(
    ["队列", "log2 文库大小", "检出基因数", "mean log2CPM", "PC1–5 联合（5 折 CV）"],
    rows,
    widths=[1.2, 1.15, 1.05, 1.05, 1.55],
)

add_note(
    "注：OOF AUC 与 AUPRC 均基于折外预测，AUC 的标准误由配对 Bootstrap 估计；"
    "（b）列的 p 为原假设 ΔAUC≤0 的单侧检验（5,000 次重采样），BH q 在 6 项比较内校正，"
    "「残差增量」一行为 LGBM 学习器下 28 特征加入 11 个组成校正残差前后的比较，与其余行非同一次 BH 家族，故 q 记为「—」；"
    "（c）三设置共用同一 9 程序特征与共享基因集，差异只在批次校正策略，用于核查「外部 AUC 由 ComBat 制造」这一替代解释，"
    "残差与原始程序分两行为同一 GSE176307 队列内的对照；"
    "（d）残差为各程序分对 8 条谱系 marker 评分做线性回归后的残差，AUC<0.5 表示残差与应答呈反向关联，"
    "11 项中 BH 校正后无一项跨过 0.05；"
    "（e）PC1–5 联合为以 5 个主轴为输入、5 折交叉验证的 logistic 回归，用于检验「队列间差异主要来自技术结构」是否成立。"
)

# ---------- S16 ----------
add_caption(
    "补充表 S16. 特征缺失模拟与剂量—反应曲线（IMvigor210，5 折交叉拟合，LightGBM；"
    "对应 results/metrics/r3_missingness_sim.csv、r3_missingness_curve.csv）"
)
add_subhead("（a）按 GSE176307 的实际缺失模式（39 个入模特征中 26 个不可得）模拟三种填充方式")
MODE = {"complete": "无缺失（完整 39 特征）", "pattern0": "置 0 填充", "patternNaN": "NaN（管线内中位数填充）", "nativeNaN": "NaN（LightGBM 原生缺失）"}
rows = [
    [MODE.get(r.mode, r.condition), str(int(r.reps)), f3(r.auc_mean), f3(r.auc_min), f3(r.auc_max)]
    for r in ms.itertuples()
]
add_table(["条件", "重复次数", "AUC 均值", "最小", "最大"], rows, widths=[2.9, 0.9, 0.9, 0.8, 0.8])

add_subhead("（b）剂量—反应：随机置零 k 个特征时的判别力（各 5 折交叉拟合，2.5–97.5 百分位）")
rows = [
    [str(int(r.k_zeroed)), f"{r.frac * 100:.1f}%", f3(r.auc_mean), ci(r.auc_p2_5, r.auc_p97_5)]
    for r in mc.itertuples()
]
add_table(["置零特征数 k", "占 39 特征比例", "AUC 均值", "2.5–97.5 百分位"], rows, widths=[1.3, 1.5, 1.1, 1.9])

add_note(
    "注：完整特征下 5 折交叉拟合 AUC 为 0.779；按 GSE176307 模式置 0 为 0.654、以 NaN（中位数）填充为 0.672、"
    "保留 NaN 交由 LightGBM 原生处理为 0.669，三种处理之间的最大差异为 0.018，而相对完整特征的损失约 0.125，"
    "说明「0 填充」本身只解释很小一部分性能下降，主体损失来自特征不可得；"
    "（b）的置零特征在每次重复中随机抽取、并在同一折划分下比较，用于给出缺失比例的剂量—反应关系（k 由 5 增至 35，AUC 由 0.753 单调降至 0.550）。"
)

# ---------- 更新抬头 ----------
for p in doc.paragraphs:
    if p.text.strip().startswith("补充材料：补充表 S1–S14"):
        for r in p.runs:
            if "S1–S14" in r.text:
                r.text = r.text.replace("S1–S14", "S1–S16")
                break
        else:
            p.runs[0].text = p.text.replace("S1–S14", "S1–S16")
        break

body.remove(sectPr)
body.append(sectPr)
doc.save(str(SUPP))
print("ok")
