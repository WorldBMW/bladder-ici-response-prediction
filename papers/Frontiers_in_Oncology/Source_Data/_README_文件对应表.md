# Source Data 文件对应表

本目录为投稿用 Source Data，文件名与正文/补充表的题注一一对应。正文题注中直接写作
`results/metrics/xxx.csv`，投稿时对应该目录下的同名文件。

旧的 `Table1_`–`Table9_` 前缀副本（早期表号体系）已移入 `_superseded/`，与当前稿件表号不符，请勿上传。

## 主表（表 1–7）

| 正文表 | 内容 | 文件 |
|---|---|---|
| 表 1 | 研究队列一览 | `cohort_manifest.csv`、`cohort_summary.csv` |
| 表 2 | 特征消融 OOF 性能 | `feature_ablation_oof.csv` |
| 表 3 | 配对 OOF 增量检验（DeLong/NRI/IDI） | `model_comparison_stats.csv` |
| 表 4 | 与已发表方法的同队列对比（含 AUC 95% CI） | `published_comparison_ci.csv`、`published_comparison.csv`、`response_model_comparison.csv` |
| 表 5 | 外部验证与归因分析 | `external_validation.csv`、`external_validation_combat_comparison.csv`、`external_validation_combat_no_response.csv`、`external_attribution_auc_comparison.csv`、`external_feature_coverage_gap.csv` |
| 表 6 | 形态学特征的预后增量 | `tcga_clinical_increment.json`、`tcga_univariate_survival.csv`、`trace_model_survival_comparison.csv`、`trace_pca_variance.csv` |
| 表 7 | SHAP 特征重要性 | `feature_importance_shap.csv` |

## 补充表（S1–S12）

| 补充表 | 内容 | 文件 |
|---|---|---|
| S1 | 形态学主成分与耐药程序分的跨模态关联 | `cross_modal_correlation.csv`、`cross_modal_group_diff.csv` |
| S2 | 单细胞程序的细胞类型定位 | `scrna_enrichment_nulltest.csv` |
| S3 | 空间程序 barrier-high vs low 差异 | `spatial_barrier_specificity_nulltest.csv` |
| S4 | 训练集 OOF 亚组分析 | `subgroup_all_extended.csv`、`subgroup_auc_bootstrap_ci.csv` |
| S5 | 样本 × 细胞类型计数 | `scrna_sample_celltype_counts.csv` |
| S6 | 每样本质控指标 | `scrna_sample_qc.csv` |
| S7 | 各模型 OOF 校准指标 | `calibration_bins_by_model.csv`、`calibration_cutpoints_by_model.csv`、`calibration_dca_metrics.json`、`calibration_bins.csv` |
| S8 | 交叉拟合 Platt 校准前后 DCA | `dca_net_benefit.csv` |
| S9 | TRIPOD+AI 条目对照 | 无数据文件（纯索引表） |
| S10 | 跨数据集单细胞复现 | `external_scrna_enrichment.csv`、`external_replication_summary.csv`、`external_replication_consistency.json` |
| S11 | 谱系 marker 富集评分基因清单 | `lineage_marker_genes.csv`、`lineage_marker_scores.csv`、`lineage_program_correlation.csv` |
| S12 | ssGSEA 通路与注释 marker 基因集 | `Supplementary_Table_S1_gene_sets.csv` |

## 补充图（S1–S5）的数据来源

| 补充图 | 文件 |
|---|---|
| S1 校准曲线与校准/DCA 量化 | `calibration_bins.csv`、`calibration_dca_metrics.json` |
| S2 外部特征覆盖度缺口 | `external_feature_coverage_gap.csv` |
| S3 各队列耐药程序分分布 | `resistance_score_cohort_consistency.csv` |
| S4 形态学主成分与耐药程序分相关 | `cross_modal_correlation.csv`、`cross_modal_group_diff.csv` |
| S5 亚组 AUC 森林图 | `subgroup_auc_bootstrap_ci.csv`、`subgroup_all_extended.csv` |

## 其他分析产出（正文以文字或脚注引用，未单独成表）

- 单细胞：`scrna_sample_celltype_counts.csv`、`scrna_celltype_composition.csv`、`scrna_cluster_marker_expression.csv`、`scrna_program_by_celltype_mean.csv`、`scrna_qc_doublet_summary.csv`、`sc_signature_enrichment_nulltest.csv`
- 空间：`spatial_program_correlation.csv`、`spatial_niche_colocalization.csv`、`spatial_barrier_immune_summary.json`、`spatial_spot_scores.csv`
- bulk 谱系：`lineage_marker_scores.csv`、`tcga_lineage_correlation.csv`、`tcga_lineage_scores.csv`、`gse176307_lineage_response.csv`、`fig7_lineage_rho.csv`
- 生存与形态学：`external_survival_ucgenome.json`、`gse32894_survival.json`、`trace_model_survival_comparison.csv`
- 机制关联：`mechanism_program_vs_response.csv`、`mechanism_spatial_neighborhood.csv`、`pathway_shift_ks.csv`
- 预测与校准：`paired_oof_predictions.csv`（298 例 × 8 模型 OOF 概率，为表 2/3/4、补充表 S4/S7/S8 的共同基础）、`response_oof.csv`
- EGA 验证：`ega_supplementary_validation.csv`、`ega_supplementary_summary.json`
- 去卷积（负结果，正文明确不报告绝对比例）：`deconv_*.csv`、`deconvolution_fractions.csv`
