"""统一论文配图风格，重绘主结果图（覆盖原图路径）。
统一：中文字体微软雅黑、统一配色、DPI=300、规范字号、去右上边框、浅色网格。"""
import warnings; warnings.filterwarnings("ignore")
import os, json
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

# ========== 统一风格 ==========
plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "Arial Unicode MS", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "font.size": 11,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.labelsize": 12,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 10,
    "figure.dpi": 100,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.7,
    "grid.alpha": 0.8,
})
PALETTE = ["#2B6CB0", "#DD6B20", "#2F855A", "#C53030", "#805AD5", "#D69E2E", "#319795", "#B83280"]
IN = "#1A202C"

def style_ax(ax):
    ax.set_facecolor("white")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=IN)

def save(fig, path):
    fig.savefig(path, facecolor="white")
    plt.close(fig); print("saved:", path)

OUT = "outputs/figures"
RES = "results/figures"
os.makedirs(OUT, exist_ok=True)
M = "outputs/metrics"

# ========== 图2 训练集 ROC ==========
from sklearn.metrics import roc_curve, auc
oof = pd.read_csv(f"{M}/response_oof.csv")
fpr, tpr, _ = roc_curve(oof.y, oof.prob)
a = auc(fpr, tpr)
fig, ax = plt.subplots(figsize=(6.2, 5.6))
ax.plot(fpr, tpr, color=PALETTE[0], lw=2.4, label=f"full_model  OOF (AUC={a:.3f})")
ax.plot([0, 1], [0, 1], "--", color="#9CA3AF", lw=1.4, label="随机 (AUC=0.500)")
ax.fill_between(fpr, tpr, alpha=0.10, color=PALETTE[0])
ax.set_xlim(-0.01, 1.01); ax.set_ylim(-0.01, 1.01)
ax.set_xlabel("1 - 特异度 (1 - Specificity)"); ax.set_ylabel("敏感度 (Sensitivity)")
ax.set_title("图 2  训练集（IMvigor210）OOF 预测 ROC 曲线")
ax.legend(loc="lower right", frameon=True, fancybox=False)
style_ax(ax)
save(fig, f"{OUT}/roc_oof.png")

# ========== 图3 特征消融 OOF AUC ==========
ab = pd.read_csv(f"{M}/feature_ablation_oof.csv")
order = ["pathway_only", "clinical_only", "biomarkers_only", "clinical+pathway",
         "clinical+biomarkers", "biomarkers+pathway", "full"]
ab["ord"] = ab["tag"].map({t: i for i, t in enumerate(order)}).fillna(99)
ab = ab.sort_values("ord")
fig, ax = plt.subplots(figsize=(9.2, 5.8))
x = np.arange(len(ab))
bars = ax.bar(x, ab.auc, yerr=[ab.auc - ab.auc_lower, ab.auc_upper - ab.auc],
              capsize=4, color=PALETTE[:len(ab)], edgecolor="white", linewidth=1.2)
ax.axhline(0.5, color="#9CA3AF", ls=":", lw=1.2)
for xi, v, lo, hi in zip(x, ab.auc, ab.auc_lower, ab.auc_upper):
    ax.text(xi, v + 0.018, f"{v:.3f}\n({lo:.2f}–{hi:.2f})", ha="center", va="bottom", fontsize=8.5)
ax.set_xticks(x)
labels = {"pathway_only": "通路\n(11)", "clinical_only": "临床\n(24)", "biomarkers_only": "生物标志物\n(7)",
          "clinical+pathway": "临床+通路\n(35)", "clinical+biomarkers": "临床+标志物\n(31)",
          "biomarkers+pathway": "标志物+通路\n(18)", "full": "全模型\n(42)"}
ax.set_xticklabels([labels.get(t, t) for t in ab.tag], fontsize=9)
ax.set_ylabel("OOF AUC (95% CI)"); ax.set_ylim(0.35, 0.88)
ax.set_title("图 3  特征消融：各模态组合的训练集 OOF AUC 比较")
style_ax(ax)
save(fig, f"{OUT}/feature_ablation_oof.png")

# ========== 图4 校准曲线 ==========
cb = pd.read_csv(f"{M}/calibration_bins.csv")
fig, ax = plt.subplots(figsize=(6.2, 5.6))
ax.plot([0, 1], [0, 1], "--", color="#9CA3AF", lw=1.4, label="理想校准")
ax.plot(cb.pred_mean, cb.obs_rate, "-o", color=PALETTE[3], lw=2.2, markersize=7, label="实际观测")
ax.fill_between(cb.pred_mean, cb.obs_rate, cb.pred_mean, alpha=0.12, color=PALETTE[3])
for _, r in cb.iterrows():
    ax.text(r.pred_mean, r.obs_rate + 0.025, f"n={int(r.n)}", ha="center", fontsize=7.5, color="#4A5568")
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
ax.set_xlabel("预测应答概率"); ax.set_ylabel("实际应答率")
ax.set_title("图 4  训练集概率校准曲线")
ax.legend(loc="upper left", frameon=True, fancybox=False)
style_ax(ax)
save(fig, f"{OUT}/calibration_oof.png")

# ========== 图5 校准量化指标汇总（HL p 作为文本标注，不与量纲不同的指标同轴）==========
cal = json.load(open(f"{M}/calibration_dca_metrics.json"))
metrics = [("Brier", cal.get("brier", 0)), ("Brier skill", cal.get("brier_skill_score", 0)),
           ("校准斜率", cal.get("calibration_slope", 0)), ("ECE", cal.get("ece", 0))]
hl_p = cal.get("hosmer_lemeshow_p", 0); hl_df = cal.get("hosmer_lemeshow_df", 8); hl_chi = cal.get("hosmer_lemeshow_chi2", 0)
fig, ax = plt.subplots(figsize=(8, 4.8))
names = [m[0] for m in metrics]; vals = [m[1] for m in metrics]
colors = [PALETTE[0] if v <= 0.2 else (PALETTE[2] if v >= 0.9 else PALETTE[1]) for v in vals]
bars = ax.bar(names, vals, color=colors, edgecolor="white", linewidth=1.2)
for bar, v in zip(bars, vals):
    ax.text(bar.get_x() + bar.get_width()/2, v + 0.012, f"{v:.3f}", ha="center", va="bottom", fontsize=10, fontweight="bold")
ax.axhline(0, color="#9CA3AF", lw=0.8)
ax.set_ylabel("指标值")
ax.set_ylim(0, max(vals) * 1.30)
ax.text(0.5, 0.95, f"Hosmer–Lemeshow 检验：χ²={hl_chi:.2f}, df={hl_df}, p={hl_p:.3f}\n（p>0.05 提示无显著校准不良）",
        transform=ax.transAxes, ha="center", va="top", fontsize=9,
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#F7FAFC", edgecolor="#CBD5E0"))
ax.set_title("图 5  校准量化指标汇总（Brier/ECE 越低越好；Brier skill 越高越好；校准斜率≈1 越好）")
style_ax(ax)
save(fig, f"{OUT}/calibration_dca_quant.png")

# ========== 图7 外部验证 AUC 对比柱状 ==========
cm = pd.read_csv(f"{M}/external_validation_combat_comparison.csv")
ev = pd.read_csv(f"{M}/external_validation.csv")
# 合并 GSE176307 的 combat 对比 + GSE328930
rows = []
for _, r in cm.iterrows():
    rows.append({"label": f"{r.cohort}\n{r.model}", "auc": r.auc, "lo": r.auc_lower, "hi": r.auc_upper})
for _, r in ev.iterrows():
    if r.cohort not in cm.cohort.values or "baseline" not in str(cm[cm.cohort == r.cohort].model):
        rows.append({"label": f"{r.cohort}\nfull_model", "auc": r.auc, "lo": r.auc_lower, "hi": r.auc_upper})
df = pd.DataFrame(rows).drop_duplicates(subset=["label"])
fig, ax = plt.subplots(figsize=(10, 5.6))
x = np.arange(len(df))
colors = [PALETTE[3] if "full" in l.lower() and "combat" not in l.lower() else PALETTE[0] if "combat" in l.lower() else PALETTE[2] for l in df.label]
ax.bar(x, df.auc, yerr=[df.auc - df.lo, df.hi - df.auc], capsize=4, color=colors, edgecolor="white", linewidth=1.2)
ax.axhline(0.5, color="#C53030", ls="--", lw=1.2, label="随机水平 0.5")
for xi, v, lo, hi in zip(x, df.auc, df.lo, df.hi):
    ax.text(xi, v + 0.025, f"{v:.3f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels(df.label, fontsize=8)
ax.set_ylabel("AUC (95% CI)"); ax.set_ylim(0, 1.0)
ax.set_title("图 7  外部验证 AUC 对比：full_model（0 填充）vs 共有特征 vs ComBat 校正")
ax.legend(loc="upper left")
style_ax(ax)
save(fig, f"{OUT}/external_combat_auc_bars.png")

# ========== 图8 外部队列特征覆盖缺口 ==========
gap = pd.read_csv(f"{M}/external_feature_coverage_gap.csv")
gap = gap.sort_values("in_gse176307")
fig, ax = plt.subplots(figsize=(9.5, 7.5))
colors = [PALETTE[2] if v else PALETTE[3] for v in gap.in_gse176307]
y = np.arange(len(gap))
ax.barh(y, gap["std"], color=colors, edgecolor="white")
ax.set_yticks(y); ax.set_yticklabels(gap.feature, fontsize=8)
ax.axvline(0, color="#4A5568", lw=0.8)
n_miss = int((~gap.in_gse176307).sum())
ax.set_xlabel("特征在 GSE176307 中的标准差（0 = 缺失被 0 填充）")
ax.set_title(f"图 8  外部队列 GSE176307 特征覆盖度缺口（{n_miss}/42 个特征缺失，以 0 填充）")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(facecolor=PALETTE[2], label="两队列共有（可用）"),
                   Patch(facecolor=PALETTE[3], label="GSE176307 缺失（0 填充）")], loc="lower right")
style_ax(ax)
save(fig, f"{OUT}/external_feature_coverage.png")

# ========== 图21 SHAP 平均绝对重要性（TOP15） ==========
sh = pd.read_csv(f"{M}/feature_importance_shap.csv").head(15)
fig, ax = plt.subplots(figsize=(8, 6))
y = np.arange(len(sh))
ax.barh(y, sh.mean_abs_shap, color=PALETTE[0], edgecolor="white")
ax.set_yticks(y); ax.set_yticklabels(sh.feature, fontsize=9)
ax.invert_yaxis()
for yi, v in zip(y, sh.mean_abs_shap):
    ax.text(v + 0.01, yi, f"{v:.3f}", va="center", fontsize=8.5)
ax.set_xlabel("mean(|SHAP value|)")
ax.set_title("图 21  SHAP 特征重要性 TOP15（full_model，IMvigor210）")
style_ax(ax)
save(fig, f"{OUT}/feature_importance_bar.png")

# ========== 图19 亚组 AUC 森林图（用 subgroup_all_extended，无CI则用点估计） ==========
sg = pd.read_csv(f"{M}/subgroup_all_extended.csv")
# 按 stratification 分组着色
strats = list(sg.stratification.unique())
fig, ax = plt.subplots(figsize=(9, 5.5))
y = np.arange(len(sg))
for i, (_, r) in enumerate(sg.iterrows()):
    c = PALETTE[strats.index(r.stratification) % len(PALETTE)]
    ax.errorbar(r.auc, i, xerr=[[0], [0]], fmt="o", color=c, markersize=10, capsize=5)
    ax.text(r.auc + 0.012, i, f"{r.auc:.3f} (n={r.n})", va="center", fontsize=8.5)
ax.axvline(0.5, color="#C53030", ls="--", lw=1.2, label="随机水平 0.5")
ax.set_yticks(y); ax.set_yticklabels([f"{r.stratification}: {r.subgroup}" for _, r in sg.iterrows()], fontsize=9)
ax.invert_yaxis()
ax.set_xlabel("OOF AUC"); ax.set_xlim(0.4, 0.95)
ax.set_title("图 19  亚组分析：模型在各临床亚组的 OOF AUC")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(facecolor=PALETTE[strats.index(s) % len(PALETTE)], label=s) for s in strats] +
           [plt.Line2D([0],[0], color="#C53030", ls="--", label="随机水平")], fontsize=8.5, loc="lower right")
style_ax(ax)
save(fig, f"{OUT}/subgroup_auc_forest.png")

print("\n=== 重绘完成，同步到 results/figures ===")
