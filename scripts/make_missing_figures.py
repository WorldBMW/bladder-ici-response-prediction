"""生成稿件缺失的3张图：图1 workflow、图11 形态学单变量生存、图12 跨模态相关。"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
OUT = "outputs/figures"

# ---------- 图 11 ----------
df = pd.read_csv("outputs/metrics/trace_model_survival_comparison.csv")
df = df.sort_values("best_univariate_cindex").reset_index(drop=True)
label_map = {"gigapath_slide_20x": "GigaPath (20x)", "chief_10x": "CHIEF (10x)",
             "titan_20x": "TiTAN (20x)", "ensemble_3model": "三模型集成"}
labels = [label_map.get(m, m) for m in df.model]
fig, ax = plt.subplots(figsize=(8, 4.5))
colors = ["#9ecae1" if v < 0.60 else "#31a354" for v in df.best_univariate_cindex]
bars = ax.barh(labels, df.best_univariate_cindex.values, color=colors, edgecolor="gray")
ax.axvline(0.60, color="red", ls="--", lw=1.4, label="达标线 C-index = 0.60")
ax.axvline(0.50, color="#C53030", ls=":", lw=1.2, alpha=0.8, label="随机水平 0.50")
for bar, v in zip(bars, df.best_univariate_cindex.values):
    ax.text(v + 0.004, bar.get_y() + bar.get_height()/2, f"{v:.3f}", va="center", fontsize=9)
ax.set_xlim(0, 0.70)
ax.set_xlabel("最高单变量 C-index")
ax.set_title("图 11  病理基础模型嵌入在 TCGA-BLCA 的单变量生存预测能力（n=380）")
ax.legend(loc="lower right", fontsize=9)
fig.tight_layout(); fig.savefig(f"{OUT}/morphology_univariate_cindex.png", dpi=300); plt.close(fig)
print("fig11 done")

# ---------- 图 12 ----------
cor = pd.read_csv("outputs/metrics/cross_modal_correlation.csv")
cor = cor.sort_values("rho")
fig, ax = plt.subplots(figsize=(9, 4.5))
colors = ["#31a354" if f < 0.05 else ("#fdae6b" if f < 0.1 else "#cccccc") for f in cor.fdr]
bars = ax.bar(range(len(cor)), cor.rho.values, color=colors, edgecolor="gray")
ax.set_xticks(range(len(cor)))
ax.set_xticklabels(cor.feature.values, rotation=60, ha="right", fontsize=8)
ax.axhline(0, color="black", lw=0.7)
ax.set_ylabel("Spearman ρ（与耐药程序分）")
ax.set_title("图 12  形态学主成分与转录组耐药程序分的跨模态关联（TCGA-BLCA，n=382）")
# 标注显著
for i, (bar, f, r) in enumerate(zip(bars, cor.fdr.values, cor.rho.values)):
    if f < 0.05:
        ax.text(i, r + (0.008 if r >= 0 else -0.022), f"{r:.2f}", ha="center", fontsize=7, color="#006d2c", fontweight="bold")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(facecolor="#31a354", label="FDR<0.05"),
                   Patch(facecolor="#fdae6b", label="FDR<0.10"),
                   Patch(facecolor="#cccccc", label="FDR≥0.10")], fontsize=8, loc="upper left")
fig.tight_layout(); fig.savefig(f"{OUT}/cross_modal_correlation_bar.png", dpi=300); plt.close(fig)
print("fig12 done")

# ---------- 图 1 workflow ----------
fig, ax = plt.subplots(figsize=(13, 6.5))
ax.set_xlim(0, 13); ax.set_ylim(0, 7); ax.axis("off")
def box(x, y, w, h, text, fc, fontsize=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04",
                 linewidth=1.2, edgecolor="gray", facecolor=fc))
    ax.text(x + w/2, y + h/2, text, ha="center", va="center", fontsize=fontsize, wrap=True)
def arrow(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="->", mutation_scale=14, color="#555", lw=1.3))

# 标题
ax.text(6.5, 6.7, "图 1  研究设计与多模态分析流程概览", ha="center", fontsize=13, fontweight="bold")
# 列 1 数据
box(0.3, 4.6, 2.4, 1.5, "数据队列\nIMvigor210 (训练)\nGSE176307 / GSE328930 (外部)\nGSE78220 (跨癌种)\nUC_GENOME / TCGA / GSE32894 (生存)\nGSE135337 (单细胞) / GSE171351 (空间)", "#deebf7", 8)
box(0.3, 2.5, 2.4, 1.5, "H&E 全切片\nTRACE 数据集\nGigaPath + CHIEF + TiTAN\nslide-level 嵌入", "#e5f5e0", 8.5)
# 列 2 特征与建模
box(3.4, 4.6, 2.6, 1.5, "特征构建\nssGSEA 通路程序分 (×11)\n+ 临床 (×24) + 生物标志物 (×7)\n= full_model (42 维)", "#fff7bc", 8.5)
box(3.4, 2.5, 2.6, 1.5, "建模\n患者级嵌套 5×5 CV\nBootstrap 1000 × 95% CI\nLightGBM + 概率校准\nSHAP 可解释性", "#ffe0b2", 8.5)
box(3.4, 0.4, 2.6, 1.5, "形态学模态\n三模型嵌入集成\nPCA 25 主成分\nCox 增量 / LRT", "#e5f5e0", 8.5)
# 列 3 验证归因
box(6.8, 4.6, 2.7, 1.5, "外部验证 + 归因\nfull_model (0 填充)\nvs common-feature (无 0 填充)\nvs pyComBat 校正\n→ 量化数据完整度偏差", "#fde0dd", 8.5)
box(6.8, 2.5, 2.7, 1.5, "机制验证 (单细胞)\nGSE135337, 42,823 细胞\nCELL_MARKERS 注释\n表达匹配 500× 置换阴性对照\n→ 耐药程序细胞特异性", "#dadaeb", 8.5)
box(6.8, 0.4, 2.7, 1.5, "机制验证 (空间)\nGSE171351, 4,086 spots\ntoroidal 置换检验\n→ 屏障程序空间富集\n→ 屏障-免疫共定位", "#dadaeb", 8.5)
# 列 4 结论
box(10.2, 2.5, 2.6, 3.0, "结论\n多模态模型训练 AUC 0.75\n外部偏差源于数据缺失\n(共有特征恢复至 0.74)\n形态学增量 C-index +0.079\n耐药程序由 CAF/内皮/\n髓系细胞特异驱动\n并形成空间免疫屏障", "#c6dbef", 8.5)
# arrows
arrow(2.7, 5.3, 3.4, 5.3)
arrow(2.7, 3.2, 3.4, 3.2)
arrow(2.7, 3.2, 3.4, 1.1)
arrow(6.0, 5.3, 6.8, 5.3)
arrow(6.0, 3.2, 6.8, 3.2)
arrow(6.0, 1.1, 6.8, 1.1)
arrow(9.5, 5.3, 10.2, 4.7)
arrow(9.5, 3.2, 10.2, 3.6)
arrow(9.5, 1.1, 10.2, 3.2)
fig.tight_layout(); fig.savefig(f"{OUT}/workflow_overview.png", dpi=300, bbox_inches="tight"); plt.close(fig)
print("fig1 done")
