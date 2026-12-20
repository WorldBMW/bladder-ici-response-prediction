"""生成稿件缺失的图：图11 形态学单变量生存、图12 跨模态相关。
注意：图1 workflow 由 redraw_workflow.py 单独绘制（避免两处文字漂移），本脚本不再生成。"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import _fontsetup  # 运行时注册中文字体，避免缓存导致方框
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

# 图 1 workflow 由 redraw_workflow.py 单独绘制（避免两处文字漂移），此处跳过。
