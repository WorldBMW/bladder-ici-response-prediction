# 稿件图件目录（与 manuscript_zh.docx 正文逐字节一致）

导出时间：2026-12-20。导出脚本：`scripts/collect_manuscript_figures.py`（从 docx 的 inline shape 直接取 blob，未经任何重编码）。

**约定：以后改图只改本文件夹里的这 8 个 PNG。** 改法二选一——
1. 在 `code/` 里改脚本，重新导出到本目录并覆盖同名文件；
2. 直接对 PNG 做后处理（标注、字号、配色），保存为同名文件。
主稿更新时按同名替换，图号与文件名一一对应，不再产生 `_v2`/`_final` 之类分身。

## 图件清单

| 图号 | 文件 | 像素 | 内容 | 生成脚本 | 源数据 |
|---|---|---|---|---|---|
| 图 1 | `Figure1_study_design.png` | 2127×2070 | 5 面板研究设计：a 数据队列 11 数据集 / b 11 个程序打分 / c 建模与内部验证 / d 外部验证与偏差归因 / e 机制定位（含 CAF 阴性对照） | `code/draw_fig1_v2.py` → `workflow_overview_v2.png` | cohorts 表、`external_validation_combat_comparison.csv`、`r3_variance_decomposition.csv` |
| 图 2 | `Figure2_calibration.png` | 2070×915 | A 校准曲线（10 等频分箱）+ 指标框（Brier 0.147 / slope 0.633 / ECE 0.066 / HL p 0.040）/ B 决策曲线分析 | `code/fix_fig2_4_8_20261220.py`（原三面板版见 `code/redraw_problem_figures.py` `draw_sf3`） | `calibration_bins.csv`、`dca_net_benefit.csv`、`calibration_dca_metrics.json` |
| 图 3 | `Figure3_feature_availability.png` | 2127×2055 | 39 个入模特征按 mean(|SHAP|) 排序，蓝=GSE176307 可直接计算 12 个，橙=0 填充 26 个；合计占比 63.4%/36.6% | `code/redraw_figures_unified.py`、`code/redraw_problem_figures.py`（`external_feature_coverage.png`） | `external_feature_coverage_gap.csv` |
| 图 4 | `Figure4_survival.png` | 2220×1050 | A 三队列 C-index（0.533 / 0.554 / 0.551）/ B 每单位 HR（对数轴，标注统一 3 位有效数字：0.437 p=0.458、4.17 p=0.345、0.618 p=0.586） | `code/fix_fig2_4_8_20261220.py` | `resistance_score_cohort_consistency.csv`、`tcga_univariate_survival.csv` |
| 图 5 | `Figure5_single_cell.png` | 2125×2031 | A 8 样本细胞组成 / B 程序×细胞类型 fold 热图 / C CAF 程序置换零分布 | `code/draw_fig5_scrna.py`、`code/montage_figures.py`（`fig6_scrna_combined.png`） | `scrna_enrichment_nulltest.csv`、`scrna_celltype_composition.csv` |
| 图 6 | `Figure6_cross_modal.png` | 2125×1748 | A 8 条谱系评分与耐药程序分 Spearman ρ / B–D CAF、髓系、上皮散点 | `code/make_missing_figures.py`、`code/redraw_all_figures.py` | `cross_modal_correlation.csv` |
| 图 7 | `Figure7_spatial.png` | 2125×2314 | A 4 张 Visium 切片程序分布 / B barrier-high vs low / C 9 程序相关矩阵 | `code/montage_figures.py`、`code/run_deep_dive.py`（`fig7_spatial_combined.png`） | `spatial_*.csv` |
| 图 8 | `Figure8_subgroup_forest.png` | 1980×1320 | 亚组 AUC 森林图（TMB、免疫表型、prior BCG、性别），数值直接取 CSV、图例移至左下避开 TMB<8 的 CI | `code/fix_fig2_4_8_20261220.py`（原版 `code/redraw_all_figures.py` `redraw_sf8` 每次重算 bootstrap CI，会与正文 CI 漂移） | `subgroup_with_ci.csv` |

`00_overview_contact_sheet.png`：8 张图的缩略对照，用于快速验收，不进正文。

## 备注

- **2026-12-20 核对后的改动**（见 `papers/Figure_Number_Audit_20261220.md`）：图 2 由三面板（A 大校准曲线／B 同曲线＋指标框／C DCA）改为两面板（A 校准曲线＋指标框／B DCA），消除重复面板；图 4 的 HR／p 标注统一为 3 位有效数字，与正文 0.437／4.17／0.618、p=0.458／0.345／0.586 对齐；图 8 图例移至左下，不再压住 TMB<8 组的 CI。三张图已写回 `manuscript_zh.docx`，题注同步改为「A：…；B：…」。旧版位图在 `_backup_20261220/`。图 1／3／5／6／7 未动。
- **图 1 不是** `outputs/figures/workflow_overview.png`。后者是早期的英文四框工作流（headline 还写着 "Barrier signals: myeloid" 与 "External common-feature AUC 0.741"），已废弃，仅保留在 `outputs/figures/` 备查。当前图 1 是 `draw_fig1_v2.py` 生成的 5 面板版，其 d 面板已写 "train-internal CV 5-fold AUROC 0.50 (0.43–0.58)" 与 "external common-feature AUROC 0.74 (0.61–0.86)"，e 面板已写 "CAF/fibroblast fold 1.2–7.2, NOT in tumour epithelium"、carcinoma-cell control CAF 0.005。
- 图 2–8 为位图（300 dpi 导出后嵌入）。若期刊要求矢量，`outputs/figures/` 下 `feature_importance_bar.pdf`、`resistance_score_cohort_boxplot.pdf`、`shap_beeswarm.pdf`、`workflow_overview.pdf` 等有部分 PDF 版本，但**与当前嵌入版本不是同一稿**，投稿前如需矢量稿，应改 `code/` 内脚本以 `pdf` 后端重出。
- 备选图 9（`code/run_fig9_pub.py` → `outputs/figures/fig9_composition_attribution.png`）：方差分解 + 增量森林图 + 缺失剂量—反应，暂未进正文（图 8 + 表 7 已占满 Frontiers 15 张上限）。

## code/ 目录说明

`code/` 是 `scripts/` 中与出图相关的脚本副本（分析脚本仍在 `scripts/`，含第三轮 `_r3_common.py`、`run_review_round3_*`）。脚本内的输入/输出路径仍指向 `outputs/metrics` 与 `outputs/figures`，改完图后需手动复制到本目录覆盖同名文件，或把脚本里的 `OUT` 改成本目录。
