"""重画图 1：科研级流程总图（简洁描边面板 + 箭头，无文字溢出）。
源宽 7.2in ≈ 双栏 180mm，字号嵌入后 ≥8pt。导出 PNG(300dpi) + PDF(矢量)。"""
from __future__ import annotations
import warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import sys
sys.path.insert(0, str(Path(__file__).parent))
import fig_style as fs
fs.apply()
OI = fs.OKABE_ITO; P = fs.PALETTE

ROOT = Path(r"g:\predict\bladder-ici-response-prediction")
OUT = ROOT / "outputs" / "figures"

# 显式字体可用性（经验：Helvetica 缺失会报 findfont，用 Arial→DejaVu Sans fallback）
from matplotlib import font_manager
avail = {f.name for f in font_manager.fontManager.ttflist}
FONT = "Arial" if "Arial" in avail else "DejaVu Sans"

fig = plt.figure(figsize=(6.27, 3.74))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

cards = [
    dict(x=0.020, w=0.225, y=0.34, h=0.54, color=OI["blue"], title="A  Data Cohorts",
         body=["Response modeling",
               "IMvigor210 (train, n=298)",
               "GSE176307 / GSE328930",
               "GSE78220 (cross-cancer)",
               "Survival:",
               "UC_GENOME, TCGA-BLCA,",
               "GSE32894",
               "Mechanism & imaging:",
               "GSE135337 (scRNA-seq)",
               "GSE171351 (spatial)",
               "TCGA-BLCA (H&E)"]),
    dict(x=0.270, w=0.225, y=0.34, h=0.54, color=OI["orange"], title="B  Modeling",
         body=["11 ssGSEA pathway",
               "programs",
               "21 clinical + 7 biomarker",
               "25 morphology PCs",
               "(GigaPath / CHIEF /",
               "TiTAN)",
               "to 39-feature full model",
               "Nested 5x5 CV; LightGBM",
               "Bootstrap 95% CI",
               "Calibration / DCA / SHAP"]),
    dict(x=0.520, w=0.225, y=0.34, h=0.54, color=OI["green"], title="C  Validation",
         body=["OOF AUC + bootstrap",
               "95% CI",
               "Feature ablation + SHAP",
               "External attribution:",
               "common-feature vs 0-fill",
               "pyComBat correction",
               "Morphology increment (LRT)",
               "Subgroup analysis:",
               "phenotype / TMB / BCG /",
               "sex"]),
    dict(x=0.770, w=0.225, y=0.34, h=0.54, color=OI["pink"], title="D  Mechanism",
         body=["scRNA-seq (GSE135337)",
               "QC -> doublet -> Leiden",
               "500 permutations +",
               "matched-gene null",
               "Spatial (GSE171351)",
               "within-slide",
               "permutation",
               "Negative control:",
               "barrier programs NOT",
               "in tumor epithelium"]),
]

def draw_card(c):
    # 主体：白底 + 彩色细描边（科研风，非潦草填色）
    box = FancyBboxPatch((c["x"], c["y"]), c["w"], c["h"],
                         boxstyle="round,pad=0.004,rounding_size=0.010",
                         linewidth=1.4, edgecolor=c["color"], facecolor="white")
    ax.add_patch(box)
    # 标题条
    head = FancyBboxPatch((c["x"] + 0.003, c["y"] + c["h"] - 0.052), c["w"] - 0.006, 0.046,
                          boxstyle="round,pad=0.003,rounding_size=0.008",
                          linewidth=0, facecolor=c["color"])
    ax.add_patch(head)
    ax.text(c["x"] + c["w"] / 2, c["y"] + c["h"] - 0.029, c["title"],
            ha="center", va="center", fontsize=10.0, color="white",
            fontweight="bold", fontfamily=FONT)
    ty = c["y"] + c["h"] - 0.072
    for line in c["body"]:
        ax.text(c["x"] + 0.016, ty, line, ha="left", va="top",
                fontsize=8.0, color=P["dark"], fontfamily=FONT)
        ty -= 0.040

for c in cards:
    draw_card(c)

# 箭头：在卡片之间的间隙，上方留白处
for i in range(3):
    x0 = cards[i]["x"] + cards[i]["w"] + 0.004
    x1 = cards[i + 1]["x"] - 0.004
    ax.add_patch(FancyArrowPatch((x0, 0.90), (x1, 0.90), arrowstyle="-|>",
                                 mutation_scale=12, linewidth=1.6, color=P["dark"]))

# 底部头条结果带
fbox = FancyBboxPatch((0.020, 0.055), 0.960, 0.190,
                      boxstyle="round,pad=0.004,rounding_size=0.010",
                      linewidth=1.0, edgecolor=P["dark"], facecolor="#F7FAFC")
ax.add_patch(fbox)
ax.text(0.50, 0.205, "Headline results", ha="center", va="center",
        fontsize=10.0, color=P["dark"], fontweight="bold", fontfamily=FONT)
footer1 = ("OOF AUC = 0.755 (95% CI 0.686\u20130.817)        "
           "External common-feature AUC = 0.741")
footer2 = ("Morphology \u0394C-index = +0.078 (LRT)        "
           "Barrier signals: myeloid, not tumor epithelium")
ax.text(0.50, 0.120, footer1, ha="center", va="center",
        fontsize=8, color=P["dark"], fontfamily=FONT)
ax.text(0.50, 0.080, footer2, ha="center", va="center",
        fontsize=8, color=P["dark"], fontfamily=FONT)

for ext in ("png", "pdf"):
    fig.savefig(OUT / f"workflow_overview.{ext}", dpi=300,
                facecolor="white")
print(f"workflow saved (font={FONT})")
