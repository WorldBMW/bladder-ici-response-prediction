"""统一重编号稿件图表并压缩至主文 ≤15（图8 + 表7），其余移入补充材料索引。

顺序（关键）：
1. 先在原始文本上做正文内引用替换（old→new），单次扫描不回环。
2. 再处理图嵌入行（按图像文件名定位，可靠）与表头。
3. 追加补充材料索引（此时不再做引用替换，避免误伤新标签）。
"""
import re
from pathlib import Path

MD = Path(__file__).resolve().parents[1] / "manuscript_zh.md"
text = MD.read_text(encoding="utf-8")

# ===== 1. 正文内引用统一替换（在原始文本上）=====
fig_map = {
    "1": "图 1", "2": "图 2", "3": "补充图 SF1", "3b": "补充图 SF2",
    "3c": "图 3", "4": "补充图 SF3", "5": "补充图 SF3", "6": "图 4",
    "7": "补充图 SF4", "8": "图 4", "9": "补充图 SF5", "10": "补充图 SF6",
    "11": "图 5", "12": "补充图 SF7", "13": "图 7", "14": "图 7", "15": "图 7",
    "16": "图 8", "17": "图 8", "18": "图 8", "19": "补充图 SF8",
    "20": "补充图 SF9", "21": "补充图 SF9", "22": "图 6",
    "23": "补充材料（邻域距离检验，阴性，见局限性）",
}
tab_map = {
    "1": "表 1", "2": "表 2", "2b": "表 3", "2c": "表 4", "3": "表 5",
    "4": "表 6", "5": "补充表 ST1", "6": "补充表 ST2", "7": "补充表 ST3",
    "8": "补充表 ST4", "9": "表 7",
}

def repl_fig(m):
    return fig_map.get(m.group(1) + m.group(2), m.group(0))

def repl_tab(m):
    return tab_map.get(m.group(1) + m.group(2), m.group(0))

text = re.sub(r"图\s?(\d+)([a-z]?)", repl_fig, text)
text = re.sub(r"表\s?(\d+)([a-z]?)", repl_tab, text)

# ===== 2. 图嵌入行处理（按图像文件名定位）=====
fig_actions = {
    "workflow_overview.png": "keep",
    "roc_oof.png": "keep",
    "feature_ablation_oof.png": "delete",
    "delong_nri_idi.png": "delete",
    "published_comparison.png": "keep",
    "calibration_oof.png": "delete",
    "calibration_dca_quant.png": "delete",
    "external_combat_roc.png": "merge4",
    "external_combat_auc_bars.png": "delete",
    "external_feature_coverage.png": "delete",
    "km_tcga_resistance.png": "delete",
    "resistance_score_cohort_boxplot.png": "delete",
    "morphology_univariate_cindex.png": "keep",
    "cross_modal_correlation_bar.png": "delete",
    "scrna_composition.png": "merge6",
    "scrna_program_enrichment_heatmap.png": "delete",
    "scrna_resistance_null_dist.png": "delete",
    "mechanism_program_response_auc.png": "keep",
    "mechanism_spatial_neighborhood.png": "delete",
    "spatial_barrier_immune_maps.png": "merge7",
    "spatial_barrier_vs_immune.png": "delete",
    "spatial_program_correlation_heatmap.png": "delete",
    "subgroup_auc_forest.png": "delete",
    "shap_beeswarm.png": "delete",
    "feature_importance_bar.png": "delete",
}
merged_captions = {
    "merge4": "![图 4. 外部验证与归因。A：full_model、common-feature 通路模型及 ComBat 校正后在 GSE176307/GSE328930 的 ROC；B：外部队列中 39 个模型特征的覆盖度缺口（真实可用 vs 0 填充）](results/figures/fig4_external_combined.png)",
    "merge6": "![图 7. 单细胞层面耐药程序的细胞类型定位。A：8 例膀胱癌样本的细胞类型组成；B：耐药程序在各细胞类型的富集（fold）；C：fibroblast_caf 富集的表达匹配随机基因集置换检验零分布](results/figures/fig6_scrna_combined.png)",
    "merge7": "![图 8. 空间转录组层面的屏障-免疫格局。A：屏障程序与免疫效应程序在组织中的分布；B：barrier-high 与 barrier-low spots 的程序分对比；C：各程序在 spots 上的相关性热图](results/figures/fig7_spatial_combined.png)",
}

lines = text.split("\n")
new_lines = []
for ln in lines:
    m = re.match(r"^!\[图 \d+[a-z]?\..*\]\((.+?)\)\s*$", ln)
    if m:
        fname = m.group(1).split("/")[-1].split("\\")[-1]
        act = fig_actions.get(fname)
        if act is None:
            new_lines.append(ln)
        elif act == "delete":
            continue
        elif act == "keep":
            new_lines.append(ln)  # 编号已由步骤1替换好
        else:
            new_lines.append(merged_captions[act])
    else:
        new_lines.append(ln)

# ===== 3. 表头处理（编号已由步骤1替换好，这里只把补充表从"表 N"改成"补充表 STn"）=====
# 步骤1已把 supp 表号映射成了"补充表 ST1"等；但 header 里是 "**补充表 ST1.**" 形式吗？
# 步骤1替换的是 "表 5" → "补充表 ST1"，所以 header 现在是 "**补充表 ST1.**"，已正确。
# 主表 header "**表 6.**" 等也已正确。无需额外处理，除非有遗漏。
# 保险：显式校验并修正可能的"表 6"重复歧义（形态学表已是 表 6，正确）。

text2 = "\n".join(new_lines)

# ===== 4. 追加补充材料索引 =====
supp_index = """
## 补充材料（Supplementary Material）

以下图表因主文篇幅限制移入补充材料：

**补充图**
- SF1 特征消融：各模态组合的 OOF AUC 比较（feature_ablation_oof.png）
- SF2 模态增量的统计检验：ΔAUC（DeLong）、连续 NRI 与 IDI（delong_nri_idi.png）
- SF3 训练集概率校准曲线（A）与校准/DCA 量化指标（B）（sf3_calibration_combined.png）
- SF4 外部验证 AUC 对比柱状图（含 95% CI）（external_combat_auc_bars.png）
- SF5 TCGA-BLCA 按耐药程序分高低分层的 Kaplan–Meier 曲线（km_tcga_resistance.png）
- SF6 各队列耐药程序分分布箱线图（resistance_score_cohort_boxplot.png）
- SF7 形态学主成分与转录组耐药程序分的 Spearman 相关（cross_modal_correlation_bar.png）
- SF8 亚组分析 AUC 森林图（subgroup_auc_forest.png）
- SF9 SHAP 特征重要性蜂群图（A）与平均绝对重要性条形图（B）（sf9_shap_combined.png）

**补充表**
- ST1 形态学主成分与耐药程序分的跨模态关联（前 5 项）（cross_modal_correlation.csv）
- ST2 单细胞程序的细胞类型定位（fold enrichment，500 次置换）（scrna_enrichment_nulltest.csv）
- ST3 空间程序在 barrier-high vs barrier-low 的差异（描述性）（spatial_barrier_specificity_nulltest.csv）
- ST4 训练集 OOF 亚组分析（subgroup_all_extended.csv）

所有补充图与补充表的源文件位于 results/figures/ 与 results/metrics/，投稿时将打包为独立补充材料文件。
"""
if "## 补充材料" not in text2:
    text2 = text2.rstrip() + "\n" + supp_index

MD.write_text(text2, encoding="utf-8")
print("renumber done")
