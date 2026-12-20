# -*- coding: utf-8 -*-
"""把稿件里实际嵌入的 8 张图集中到 papers/Manuscript_Figures/，并生成对照图与清单。

约定（用户要求）：以后改图只改这个文件夹里的文件；改完由 code/ 下的脚本重新导出同名 PNG。
"""
import os
import shutil
from pathlib import Path

from docx import Document
from PIL import Image, ImageDraw

ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
DOCX = ROOT / "papers" / "manuscript_zh.docx"
DST = ROOT / "papers" / "Manuscript_Figures"
CODE = DST / "code"
DST.mkdir(parents=True, exist_ok=True)
CODE.mkdir(parents=True, exist_ok=True)

NAMES = [
    ("Figure1_study_design.png", "图 1 研究设计与多模态流程（a 数据队列 / b 程序打分 / c 建模与内部验证 / d 外部验证与偏差归因 / e 机制定位）"),
    ("Figure2_calibration.png", "图 2 训练集概率校准（A 校准曲线 / B 观测-预测分箱 / C 决策曲线）"),
    ("Figure3_feature_availability.png", "图 3 入模特征在外部队列中的可得性与 SHAP 重要性"),
    ("Figure4_survival.png", "图 4 耐药程序分在三个生存队列的 C-index 与 HR"),
    ("Figure5_single_cell.png", "图 5 单细胞层面程序定位（A 细胞组成 / B fold 热图 / C 置换零分布）"),
    ("Figure6_cross_modal.png", "图 6 bulk 谱系评分与耐药程序分（A Spearman ρ / B–D 散点）"),
    ("Figure7_spatial.png", "图 7 空间转录组屏障-免疫格局（A 切片 / B 组间比较 / C 相关矩阵）"),
    ("Figure8_subgroup_forest.png", "图 8 亚组分析 AUC 森林图"),
]

d = Document(str(DOCX))
blobs = []
for sh in d.inline_shapes:
    rid = sh._inline.graphic.graphicData.pic.blipFill.blip.embed
    blobs.append(d.part.related_parts[rid].blob)
assert len(blobs) == 8, len(blobs)

saved = []
for (name, desc), blob in zip(NAMES, blobs):
    fp = DST / name
    fp.write_bytes(blob)
    with Image.open(fp) as im:
        saved.append((name, im.size))
    print("saved", name, fp.stat().st_size)

# ---- 对照图 ----
W, H = 900, 900
sheet = Image.new("RGB", (W * 2 + 30, (H + 60) * 4), "white")
dr = ImageDraw.Draw(sheet)
for k, (name, desc) in enumerate(NAMES):
    with Image.open(DST / name) as im:
        im = im.convert("RGB")
        im.thumbnail((W - 20, H - 20))
    x = (k % 2) * (W + 10) + 10
    y = (k // 2) * (H + 60) + 40
    sheet.paste(im, (x, y))
    dr.text((x, y - 28), name.replace(".png", "").replace("_", " "), fill="black")
sheet.save(DST / "00_overview_contact_sheet.png")
print("sheet", sheet.size)

# ---- 代码副本 ----
SRC = ROOT / "scripts"
CODES = [
    ("draw_fig1_v2.py", "图 1（5 面板研究设计）；输出 workflow_overview_v2.png"),
    ("redraw_workflow_en.py", "图 1 早期英文方框版（参考）"),
    ("redraw_all_figures.py", "图 2/3/4/6 等主图统一重绘入口"),
    ("redraw_figures_unified.py", "图 3 外部特征可得性等（统一风格）"),
    ("redraw_problem_figures.py", "图 3 可得性条形图重绘"),
    ("make_missing_figures.py", "图 6 跨模态相关条形图等"),
    ("draw_fig5_scrna.py", "图 5 单细胞面板（fig5_scrna_programs.png）"),
    ("montage_figures.py", "把 A/B/C 面板拼成 fig6_scrna_combined / fig7_spatial_combined / fig4_external_combined"),
    ("run_deep_dive.py", "空间与机制面板数据"),
    ("run_external_attribution.py", "图 3 底层数据 external_feature_coverage_gap.csv 与图件"),
    ("run_fig9_pub.py", "备选图 9：方差分解+增量森林+缺失曲线（出版版）"),
    ("run_fig1_pub.py", "早期 workflow 方框版（已被 draw_fig1_v2 取代，保留备查）"),
    ("_r3_common.py", "第三轮分析公共函数（特征重建、谱系评分）"),
]
for src, note in CODES:
    p = SRC / src
    if p.exists():
        shutil.copy2(p, CODE / src)
        print("code", src)

# ---- 清理临时 ----
tmp = ROOT / "papers" / "_extract"
if tmp.exists():
    shutil.rmtree(tmp)
print("done")
