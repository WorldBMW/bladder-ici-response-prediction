# -*- coding: utf-8 -*-
"""Build the English supplementary tables docx from the Chinese source.

Paragraphs are replaced by authored translations; table cells by a term
dictionary plus mechanical cleanup (full-width punctuation, list separators).
Any residual CJK string is reported so nothing is silently left untranslated.
"""
import re
import sys
from docx import Document

SRC = r'G:\predict\bladder-ici-response-prediction\papers\Supplementary_Tables_zh.docx'
OUT = r'G:\predict\bladder-ici-response-prediction\papers\Supplementary_Tables_en.docx'

PARA = {
 '补充材料：补充表 S1–S17': 'Supplementary Material: Supplementary Tables S1-S17',
 '本文件收录主文引用的全部补充表，编号与主文一致；各表源数据文件位于 results/metrics/。':
   'This file collects all supplementary tables cited in the main text; numbering follows the manuscript and the source data of each table are in results/metrics/.',

 '补充表 S1. 形态学主成分与耐药程序分的跨模态关联（前 5 项；对应 results/metrics/cross_modal_correlation.csv、cross_modal_group_diff.csv）':
   'Supplementary Table S1. Cross-modal association between morphological components and the resistance score (top five items; corresponding to results/metrics/cross_modal_correlation.csv and cross_modal_group_diff.csv)',
 '补充表 S2. 单细胞程序的细胞类型定位（fold enrichment，500 次置换；对应 results/metrics/scrna_enrichment_nulltest.csv）':
   'Supplementary Table S2. Cell-type localization of single-cell programs (fold enrichment, 500 permutations; corresponding to results/metrics/scrna_enrichment_nulltest.csv)',
 '注：高 fold 部分源于基因集本身即细胞类型标记（详见正文 3.7）；本重注释未解析出独立的 CAF 与内皮细胞簇，故程序定位列于髓系/平滑肌群；阴性对照 fibroblast_caf 在肿瘤上皮不富集是关键非循环证据。p 为 500 次置换的经验 p，按（k+1）/501 计算。':
   'Note: high fold values partly reflect that the gene sets are themselves cell-type markers (Section 3.7). Re-annotation did not resolve independent CAF or endothelial clusters, so programs are localized to myeloid and smooth-muscle groups; the key non-circular evidence is the negative control that fibroblast_caf is not enriched in tumor epithelium. p is the empirical p from 500 permutations, computed as (k+1)/501.',
 '补充表 S3. 空间程序在 barrier-high vs barrier-low 的差异（描述性；对应 results/metrics/spatial_barrier_specificity_nulltest.csv、spatial_barrier_immune_summary.json）':
   'Supplementary Table S3. Differences in spatial programs between barrier-high and barrier-low spots (descriptive; corresponding to results/metrics/spatial_barrier_specificity_nulltest.csv and spatial_barrier_immune_summary.json)',
 '\\* 注：fibroblast_caf / endothelial / immune_exclusion 三项因 barrier-high 分组由其自身构成，p 值为循环检验结果，仅作描述，不作为机制证据。屏障-免疫 spot 级相关 rho=0.220，p=9×10⁻⁴⁶（n=4,086）。':
   '* Note: barrier-high groups for fibroblast_caf, endothelial and immune_exclusion are defined by those same programs, so their p values come from circular tests and are descriptive only, not mechanistic evidence. The spot-level barrier-immune correlation is rho=0.220, p=9×10⁻⁴⁶ (n=4,086).',
 '补充表 S4. 训练集 OOF 亚组分析（对应 results/metrics/subgroup_all_extended.csv、subgroup_auc_bootstrap_ci.csv）':
   'Supplementary Table S4. Out-of-fold subgroup analysis in the training cohort (corresponding to results/metrics/subgroup_all_extended.csv and subgroup_auc_bootstrap_ci.csv)',
 '注：CI 为 1,000 次分层 Bootstrap 的 2.5–97.5 百分位；各亚组 CI 大幅重叠，未作亚组间检验与多重比较校正，仅作描述性报告。免疫表型三分层仅覆盖 244 例（54 例免疫表型缺失），TMB、既往 BCG 与性别分层覆盖全样本 298 例。':
   'Note: CIs are the 2.5th-97.5th percentiles of 1,000 stratified bootstrap resamples; subgroup CIs overlap widely, no between-subgroup test or multiplicity correction was performed, and the results are descriptive. Immune-phenotype strata cover only 244 patients (54 missing), whereas TMB, prior BCG and sex strata cover all 298.',
 '补充表 S5. GSE135337 每样本×细胞类型计数（由 `adata.obs` 直接统计）':
   'Supplementary Table S5. GSE135337 cell counts per sample and cell type (counted directly from adata.obs)',
 '注：BC4 为原发灶但以中性粒细胞为主（99.9%），SPP1+ 巨噬细胞几乎全部（2,252/2,255）位于配对癌旁组织 BCN；BC4 的 median n_genes=1,343、median total counts=3,769（见补充表 S6），低于其余样本，与中性粒细胞 RNA 含量低的生物学特征一致。':
   'Note: BC4 is a primary tumor yet is dominated by neutrophils (99.9%), and almost all SPP1+ macrophages (2,252/2,255) are in the paired adjacent sample BCN; BC4 has median n_genes=1,343 and median total counts=3,769 (Supplementary Table S6), lower than the other samples and consistent with the low RNA content of neutrophils.',
 '补充表 S6. GSE135337 每样本质控指标':
   'Supplementary Table S6. Per-sample quality-control metrics for GSE135337',
 '补充表 S7. 各模型在 IMvigor210 训练集（n=298，68 事件）的 OOF 校准指标（十箱分箱结果见 results/metrics/calibration_bins_by_model.csv，切点见 calibration_cutpoints_by_model.csv；校准斜率/ECE/HL 的实现与 3.3、scripts/run_deep_dive.py 一致）':
   'Supplementary Table S7. Out-of-fold calibration metrics of each model in the IMvigor210 training cohort (n=298, 68 events; ten-bin results in results/metrics/calibration_bins_by_model.csv and cut points in calibration_cutpoints_by_model.csv; the calibration slope, ECE and HL implementation follows Section 3.3 and scripts/run_deep_dive.py)',
 '注：校准斜率 <1 表示预测概率过度自信；Hosmer–Lemeshow p<0.05 表示拒绝"校准良好"的原假设。生物标志物单模态（biomarkers_only）的校准斜率仅 0.185，反映 7 个生物标志物特征（尤以 TMB 为主）输出的概率高度压缩、不具备直接临床解释性；加入临床特征后（clinical+biomarkers）校准斜率回升至 0.627 且 HL 检验不再拒绝，提示临床特征主要改善的是概率尺度而非排序能力（AUC 0.704→0.764）。ECE 按训练集预测的十分位切点分 10 箱（切点见 calibration_cutpoints_by_model.csv），以各箱样本量加权绝对偏差求和；Hosmer–Lemeshow 按同样 10 箱计算 χ²（df=8）。':
   'Note: a calibration slope below 1 indicates overconfident probabilities; Hosmer-Lemeshow p<0.05 rejects the null of good calibration. The biomarker-only model has a slope of only 0.185, reflecting highly compressed probabilities from the seven biomarker features (dominated by TMB) that carry no direct clinical interpretation; adding clinical features raises the slope to 0.627 and HL no longer rejects, indicating that clinical features mainly improve the probability scale rather than ranking (AUC 0.704 to 0.764). ECE sums absolute deviations over ten bins defined by deciles of the predicted probabilities (cut points in calibration_cutpoints_by_model.csv), weighted by bin size; the Hosmer-Lemeshow chi-square uses the same ten bins (df=8).',
 '补充表 S8. 交叉拟合 Platt 校准前后的决策曲线净获益（对应 results/metrics/dca_net_benefit.csv；校准后列由交叉拟合重采样脚本输出）':
   'Supplementary Table S8. Net benefit of decision curves before and after cross-fitted Platt calibration (corresponding to results/metrics/dca_net_benefit.csv; calibrated columns come from the cross-fitting resampling script)',
 '注：交叉拟合 Platt 校准为 5 折（校准器仅在训练折拟合、留出折预测，随机种子 42）。校准后 full_model 的校准斜率 0.633→0.736、HL p 0.040→0.354、Brier 0.147→0.152、AUC 0.755→0.753；clinical+biomarkers 的校准斜率 0.627→0.869、HL p 0.192→0.862、Brier 0.149→0.151、AUC 0.764→0.762。校准后净获益在 0.05–0.55（full_model）与 0.10–0.45（clinical+biomarkers）阈值区间内均高于"全部治疗"与"不治疗"两条参考策略。净获益均基于训练队列 OOF 预测，属探索性。':
   'Note: cross-fitted Platt calibration used 5 folds (the calibrator is fitted on training folds only and predicts held-out folds; seed 42). After calibration, full_model changed as follows: slope 0.633 to 0.736, HL p 0.040 to 0.354, Brier 0.147 to 0.152, AUC 0.755 to 0.753; clinical+biomarkers: slope 0.627 to 0.869, HL p 0.192 to 0.862, Brier 0.149 to 0.151, AUC 0.764 to 0.762. Calibrated net benefit exceeded both treat-all and treat-none across threshold ranges of 0.05-0.55 (full_model) and 0.10-0.45 (clinical+biomarkers). Net benefit is based on training-cohort out-of-fold predictions and remains exploratory.',
 '补充表 S9. TRIPOD+AI 条目对照（关键条目）（完整清单随投稿附件提交）':
   'Supplementary Table S9. TRIPOD+AI item mapping (key items) (the full checklist is submitted with the manuscript)',
 '补充表 S10. 跨数据集单细胞复现（3 个数据集 × 5 条判据；对应 results/metrics/external_scrna_enrichment.csv、external_replication_summary.csv）':
   'Supplementary Table S10. Cross-dataset single-cell replication (three datasets × five criteria; corresponding to results/metrics/external_scrna_enrichment.csv and external_replication_summary.csv)',
 '注：各数据集独立注释、独立计算 fold 与 500 次表达分位匹配置换，未做跨数据集合并；因 ssGSEA 分数尺度不可跨数据集比较，只比较方向与显著性。"通过"指 fold 方向与预期一致。GSE169379 与 GSE222315 另在 CAF 与平滑肌簇上给出同数据集内正向对照（fibroblast_caf 在 CAF fold 2.25/3.51、在平滑肌 2.39/4.35，p 均 0.002），使 GSE135337 中 n=22 的平滑肌结果不再依赖单一小簇。Monocyte 在三个数据集中均未独立成簇，该条判据不可检验。':
   'Note: each dataset was annotated independently, and fold values and 500 expression-quantile-matched permutations were computed independently with no cross-dataset merging; because ssGSEA scores are not comparable across datasets, only direction and significance are compared. "Pass" means the fold direction matched expectation. GSE169379 and GSE222315 additionally provide within-dataset positive controls on CAF and smooth-muscle clusters (fibroblast_caf fold 2.25/3.51 in CAF and 2.39/4.35 in smooth muscle, both p=0.002), so the n=22 smooth-muscle result in GSE135337 no longer rests on a single small cluster. Monocytes did not form an independent cluster in any of the three datasets and that criterion is not testable.',
 '补充表 S11. 谱系 marker 富集评分的基因清单（对应 results/metrics/lineage_marker_genes.csv）':
   'Supplementary Table S11. Gene lists underlying the lineage marker enrichment scores (corresponding to results/metrics/lineage_marker_genes.csv)',
 '注：谱系评分取该谱系标志基因在 log2(CPM+1) 表达上的均值，不做基因长度校正；8 条谱系共 55 个基因，与 3.7 的谱系富集评分一一对应。':
   'Note: a lineage score is the mean log2(CPM+1) expression of that lineage marker genes without length correction; the eight lineages comprise 55 genes and correspond one-to-one to the lineage enrichment scores in Section 3.7.',
 '补充表 S12. ssGSEA 通路程序与单细胞注释 marker 的基因集清单（对应 results/metrics/Supplementary_Table_S1_gene_sets.csv）':
   'Supplementary Table S12. Gene sets of ssGSEA pathway programs and single-cell annotation markers (corresponding to results/metrics/Supplementary_Table_S1_gene_sets.csv)',
 '注：耐药程序分（resistance_score）取 myeloid、fibroblast_caf、endothelial 与 immune_exclusion 四个程序的均值，再减去 immune_effector 与 apm 的均值；应答程序分（response_score）按方法 2.2 定义。综合分在单基因表中仅登记其衍生关系，不重复列基因。':
   'Note: the resistance score is the mean of myeloid, fibroblast_caf, endothelial and immune_exclusion minus the mean of immune_effector and apm; the response score is defined in Section 2.2. For composite scores only the derivation is registered here, without repeating their genes.',
 '补充表 S13. 病理基础模型形态学嵌入的预后增量与跨模态关联（TCGA-BLCA；对应 results/metrics/trace_model_survival_comparison.csv、tcga_clinical_increment.json、cross_modal_correlation.csv）':
   'Supplementary Table S13. Prognostic increment and cross-modal association of pathology foundation-model morphological embeddings (TCGA-BLCA; corresponding to results/metrics/trace_model_survival_comparison.csv, tcga_clinical_increment.json and cross_modal_correlation.csv)',
 '在 TCGA-BLCA（n=380）中，集成 GigaPath + CHIEF + TiTAN 三个病理基础模型的 slide-level 嵌入，经患者级聚合与 PCA 取 25 个主成分（me_01–me_25）。三模型集成（ensemble_3model）的最高单变量 C-index = 0.611（me_06）。分析脚本中设有 0.60 的单变量参考线，其作用仅是决定哪些主成分写入展示，不是预设的统计显著性判据，也不是多模态集成的入选条件——单模型中 TiTAN 的增量最显著（C-index 0.659→0.751，Δ=+0.093，LRT p=0.0005），但其最高单变量 C-index 仅 0.588、并未越过该线。在临床基线模型（C-index = 0.658）基础上加入 25 个形态学主成分后，集成模型 C-index 提升至 0.736（Δ=+0.078），似然比检验 LRT 统计量=147.5（df=25），p<0.001（下表）。':
   'In TCGA-BLCA (n=380), slide-level embeddings from three pathology foundation models (GigaPath, CHIEF and TiTAN) were aggregated per patient and reduced by PCA to 25 components (me_01 to me_25). The three-model ensemble reached its highest univariate C-index of 0.611 (me_06). The 0.60 univariate reference line in the analysis script only decides which components are displayed; it is neither a prespecified significance criterion nor an inclusion rule for multimodal integration. TiTAN alone showed the largest increment (C-index 0.659 to 0.751, delta +0.093, LRT p=0.0005) although its best univariate C-index was only 0.588 and did not cross that line. Adding the 25 morphological components to the clinical baseline (C-index 0.658) raised the ensemble C-index to 0.736 (delta +0.078), with a likelihood-ratio statistic of 147.5 (df=25), p<0.001 (table below).',
 '† 集成模型一次性加入全部 25 个形态学主成分时的联合似然比检验 p<0.001（df=25）；表中 LRT p 为加入最优单个主成分的检验。0.60 单变量参考线仅为探索性筛选阈值，不作显著性判据。':
   '† The joint likelihood-ratio test for adding all 25 morphological components at once gives p<0.001 (df=25); LRT p values in the table refer to adding the single best component. The 0.60 univariate line is an exploratory screening threshold, not a significance criterion.',
 '须同时披露本分析的选择偏倚：25 个主成分、3 个基础模型及其各种组合中的最优者，都是先在同一队列（TCGA-BLCA，n=380）内按 ΔC-index 与 LRT 挑选、随后又在同一队列内报告 p 值，属数据驱动的同队列评估，p 值必然偏乐观；本研究未设独立验证队列。因此 Δ=+0.078 应解读为形态学嵌入与非 ICI 生存终点存在关联的探索性证据，其幅度与显著性须在独立队列中复现后方可定论（见正文 4.5 第 2、4 条）。':
   'The selection bias of this analysis must be disclosed alongside it: the best of 25 components, three foundation models and their combinations was selected within the same cohort (TCGA-BLCA, n=380) by delta C-index and LRT and then reported with p values from that same cohort, so the p values are necessarily optimistic and no independent validation cohort was used. Delta +0.078 should therefore be read as exploratory evidence that morphological embeddings are associated with a non-ICI survival endpoint, and its magnitude and significance require replication in an independent cohort (Section 4.5, items 2 and 4).',
 '跨模态关联。为检验形态学特征是否捕获了与耐药程序相关的组织学信息，计算 25 个形态学主成分与转录组耐药程序分的 Spearman 相关（TCGA-BLCA，n=382）。me_01 与耐药程序分显著正相关（rho=0.248，FDR=2.3×10⁻⁵），且 me_01 在耐药高分/低分组间存在显著差异（高分组中位 0.741 vs 低分组 −0.016，FDR=0.0002）；me_06 呈显著负相关（rho=−0.157，FDR=0.027）。这一关联提示病理基础模型提取的形态学主成分编码了与转录组耐药程序部分一致的微环境表型信息，但共 25 个主成分中仅 2 个达到显著，不足以支撑“形态学可替代或补充转录组耐药评估”的结论。':
   'Cross-modal association. To test whether morphological features capture histological information related to the resistance program, Spearman correlations between the 25 morphological components and the transcriptomic resistance score were computed (TCGA-BLCA, n=382). me_01 correlated positively (rho=0.248, FDR=2.3×10⁻⁵) and differed between high and low resistance groups (median 0.741 versus -0.016, FDR=0.0002); me_06 correlated negatively (rho=-0.157, FDR=0.027). This suggests that morphological components extracted by pathology foundation models encode microenvironmental information partly consistent with the transcriptomic resistance program, but only 2 of 25 components reached significance, which does not support the claim that morphology can replace or supplement transcriptomic resistance assessment.',
 '补充表 S14. GSE328930（DUTRENEO）外部队列结果（对应 results/metrics/external_validation_combat_comparison.csv）':
   'Supplementary Table S14. Results in the external GSE328930 (DUTRENEO) cohort (corresponding to results/metrics/external_validation_combat_comparison.csv)',
 '注：该队列的应答终点为新辅助治疗后的 pCR，与训练集 RECIST 1.1 的 CR/PR 不可直接比较，应答率（52.4%，33/63）亦远高于训练集（22.8%），故其 AUC 仅作探索性跨终点参照，既不足以支持、也不足以否定模型的应答预测能力。\\* pyComBat 校正后 full_model AUC 仍低于随机水平。':
   'Note: the response endpoint in this cohort is pCR after neoadjuvant therapy, not directly comparable with RECIST 1.1 CR/PR in the training cohort, and the response rate (52.4%, 33/63) is far above that of the training set (22.8%), so its AUC serves only as an exploratory cross-endpoint reference that neither supports nor refutes the model response prediction. * After pyComBat correction the full_model AUC remained below chance.',
 '补充表 S15. 特征块消融、配对 Bootstrap、外部归因与组成校正残差（IMvigor210，n=298，68 例应答；对应 results/metrics/r3_block_ablation.csv、r3_block_paired_bh.csv、r3_combat_attribution.csv、r3_residual_*.csv、r3_global_structure.csv）本题注统辖三张表：依次为 (a) 特征块消融、(b) 配对 Bootstrap 增量、(c) 外部归因与组成校正残差。其中 (c) 来自归因管线（results/metrics/r3_combat_attribution.csv），与正文 3.4 及补充表 S17 的建模管线（results/metrics/external_validation_combat_comparison.csv)不是同一分析，数值不可互换解读。':
   'Supplementary Table S15. Feature-block ablation, paired bootstrap, external attribution and composition-corrected residuals (IMvigor210, n=298, 68 responders; corresponding to results/metrics/r3_block_ablation.csv, r3_block_paired_bh.csv, r3_combat_attribution.csv, r3_residual_*.csv and r3_global_structure.csv). This caption governs the panels in order: (a) feature-block ablation, (b) paired-bootstrap increments, and (c) external attribution with composition-corrected residuals. Panel (c) comes from the attribution pipeline (results/metrics/r3_combat_attribution.csv) and is not the same analysis as the modelling pipeline of Section 3.4 and Supplementary Table S17 (results/metrics/external_validation_combat_comparison.csv); the two sets of numbers are not interchangeable.',
 '（a）单块与组合块的折外判别力（患者级嵌套 5×5 交叉验证）':
   '(a) Out-of-fold discrimination of single and combined feature blocks (patient-level nested 5×5 cross-validation)',
 '（b）增量检验：配对 Bootstrap（5,000 次）与 Benjamini–Hochberg 校正':
   '(b) Increment tests: paired bootstrap (5,000 resamples) with Benjamini-Hochberg correction',
 '（c）外部归因：ComBat 三种设置与残差对照（GSE176307、GSE328930）':
   '(c) External attribution: three ComBat settings and the residual comparison (GSE176307, GSE328930)',
 '（d）组成校正残差：扣除 8 条谱系评分后，各程序残差与应答的关联（IMvigor210）':
   '(d) Composition-corrected residuals: association of each program residual with response after removing the eight lineage scores (IMvigor210)',
 '（e）队列结构检查：文库与技术性主轴对标签的判别力（单独 AUC）':
   '(e) Cohort-structure check: discrimination of library and technical axes for the label (standalone AUC)',
 '补充表 S16. 特征缺失模拟与剂量—反应曲线（IMvigor210，5 折交叉拟合，LightGBM；对应 results/metrics/r3_missingness_sim.csv、r3_missingness_curve.csv）':
   'Supplementary Table S16. Feature-missingness simulation and dose-response curve (IMvigor210, 5-fold cross-fitting, LightGBM; corresponding to results/metrics/r3_missingness_sim.csv and r3_missingness_curve.csv)',
 '（a）按 GSE176307 的实际缺失模式（39 个入模特征中 26 个不可得）模拟三种填充方式':
   '(a) Three imputation schemes simulated under the actual missingness pattern of GSE176307 (26 of 39 model features unavailable)',
 '（b）剂量—反应：随机置零 k 个特征时的判别力（各 5 折交叉拟合，2.5–97.5 百分位）':
   '(b) Dose-response: discrimination when k features are randomly set to zero (5-fold cross-fitting each, 2.5th-97.5th percentiles)',
 '补充表 S17. 外部验证与归因：GSE176307 四种策略的判别力（AUC 及 95% CI；对应 results/metrics/external_validation_combat_comparison.csv）表中 pyComBat 校正均以 response 为结局协变量（cov=response）；不含该协变量的敏感性结果与另一套归因管线数值见补充表 S15(c)，不可与本表互换。':
   'Supplementary Table S17. External validation and attribution: discrimination of four strategies in GSE176307 (AUC and 95% CI; corresponding to results/metrics/external_validation_combat_comparison.csv). All pyComBat corrections in this table use response as the outcome covariate (cov=response); sensitivity results without that covariate, and the numbers from the other attribution pipeline, are given in Supplementary Table S15(c) and are not interchangeable with this table.',
 '注：full_model 的 26 个临床与生物标志物特征在该队列以 0 填充，其 AUC 只作伪影诊断，不作性能估计；common-feature 仅使用两队列共有的 11 个通路特征，不产生 0 填充。本表出自应答模型管线（0 填充基线 + pyComBat 对照），与补充表 S15（c）的 ComBat 设置与残差对照（不含 0 填充基线）属不同管线，两者不可互换解读。':
   'Note: the 26 clinical and biomarker features of full_model are zero-filled in this cohort, so its AUC serves artifact diagnosis only and is not a performance estimate; the common-feature model uses only the 11 pathway features shared by both cohorts and involves no zero filling. This table comes from the response-model pipeline (zero-fill baseline plus pyComBat comparison) and differs from the ComBat settings and residual comparison of Supplementary Table S15(c), which contains no zero-fill baseline; the two are not interchangeable.',
}

NOTE41 = ('注：OOF AUC 与 AUPRC 均基于折外预测，AUC 的标准误由配对 Bootstrap 估计；（b）列的 p 为原假设 ΔAUC≤0 的单侧检验'
 '（5,000 次重采样），BH q 在 6 项比较内校正，「残差增量」一行为 LGBM 学习器下 28 特征加入 11 个组成校正残差前后的比较，'
 '与其余行非同一次 BH 家族，故 q 记为「—」；（c）三设置共用同一 9 程序特征与共享基因集，差异只在批次校正策略，'
 '用于核查「外部 AUC 由 ComBat 制造」这一替代解释，残差与原始程序分两行为同一 GSE176307 队列内的对照；'
 '（d）残差为各程序分对 8 条谱系 marker 评分做线性回归后的残差，AUC<0.5 表示残差与应答呈反向关联，11 项中 BH 校正后无一项跨过 0.05；'
 '（e）PC1–5 联合为以 5 个主轴为输入、5 折交叉验证的 logistic 回归，用于检验「队列间差异主要来自技术结构」是否成立。')
NOTE41_EN = ('Note: OOF AUC and AUPRC are based on out-of-fold predictions, and the standard error of AUC is estimated by paired bootstrap. '
 'p in panel (b) is the one-sided test of the null delta AUC <= 0 (5,000 resamples) and BH q is corrected within the six comparisons; '
 'the residual-increment row compares the 28-feature model with and without the 11 composition-corrected residuals under the LGBM learner and '
 'belongs to a different BH family from the other rows, so its q is marked as a dash. In (c) the three settings share the same nine-program features '
 'and gene sets, differing only in the batch-correction strategy, which tests the alternative explanation that the external AUC is manufactured by ComBat; '
 'the residual and raw program-score rows are a within-cohort comparison in GSE176307. In (d) residuals are obtained by regressing each program score on the '
 'eight lineage marker scores; AUC<0.5 means the residual associates inversely with response, and none of the 11 survives BH correction at 0.05. '
 'In (e) PC1-5 joint is a logistic regression on the five axes under 5-fold cross-validation, testing whether between-cohort differences are mainly technical.')

NOTE47 = ('注：完整特征下 5 折交叉拟合 AUC 为 0.779；按 GSE176307 模式置 0 为 0.654、以 NaN（中位数）填充为 0.672、'
 '保留 NaN 交由 LightGBM 原生处理为 0.669，三种处理之间的最大差异为 0.018，而相对完整特征的损失约 0.125，'
 '说明「0 填充」本身只解释很小一部分性能下降，主体损失来自特征不可得；（b）的置零特征在每次重复中随机抽取、'
 '并在同一折划分下比较，用于给出缺失比例的剂量—反应关系（k 由 5 增至 35，AUC 由 0.753 单调降至 0.550）。')
NOTE47_EN = ('Note: with complete features the 5-fold cross-fitted AUC is 0.779; zero filling under the GSE176307 pattern gives 0.654, '
 'NaN (median) imputation 0.672, and retaining NaN for native LightGBM handling 0.669, so the largest difference among the three is 0.018 while the '
 'loss relative to complete features is about 0.125, indicating that zero filling itself explains only a small part of the drop and that most of the loss '
 'comes from feature unavailability. In (b) features are zeroed at random in each replicate and compared under the same fold split, giving the '
 'dose-response relation (k rising from 5 to 35, AUC falling monotonically from 0.753 to 0.550).')

PARA[NOTE41] = NOTE41_EN
PARA[NOTE47] = NOTE47_EN

CELL = {
 '主成分': 'Component', '与耐药分 Spearman rho': 'Spearman rho with resistance score',
 'FDR': 'FDR', '组间差异 FDR（高 vs 低耐药）': 'Group difference FDR (high vs low resistance)',
 '程序': 'Program', '细胞类型': 'Cell type', 'n 细胞': 'n cells', 'fold': 'fold', 'p': 'p',
 'barrier-high 均值': 'barrier-high mean', 'barrier-low 均值': 'barrier-low mean',
 'Δ（高-低）': 'Delta (high-low)',
 '亚组': 'Subgroup', 'n': 'n', '应答者': 'Responders', 'OOF AUC': 'OOF AUC',
 'Bootstrap 95% CI': 'Bootstrap 95% CI', 'AUPRC': 'AUPRC',
 '样本': 'Sample', '肿瘤上皮': 'Tumor epithelium', '中性粒细胞': 'Neutrophils',
 'SPP1+ 巨噬': 'SPP1+ macrophages', '巨噬': 'Macrophages', 'T 细胞': 'T cells',
 '浆细胞': 'Plasma cells', '平滑肌': 'Smooth muscle', '合计': 'Total',
 '细胞数': 'Cells', 'median n_genes': 'median n_genes',
 'median total counts': 'median total counts', 'median % 线粒体': 'median % mito',
 '模型': 'Model', '特征数': 'Features', 'AUC': 'AUC', 'Brier': 'Brier',
 'Brier skill': 'Brier skill', '校准斜率': 'Calibration slope', 'ECE': 'ECE',
 'HL χ²（df=8）': 'HL chi-square (df=8)', 'HL p': 'HL p',
 '阈值概率': 'Threshold probability', '净获益（原始概率）': 'Net benefit (raw probabilities)',
 '净获益（交叉拟合校准后）': 'Net benefit (cross-fitted calibrated)',
 '净获益（全部治疗）': 'Net benefit (treat all)',
 '#': '#', '条目': 'Item', '本文位置 / 说明': 'Location in this paper / note',
 '程序@细胞类型': 'Program@cell type', '预期方向': 'Expected direction',
 'GSE135337 fold（p）': 'GSE135337 fold (p)', 'GSE169379 fold（p）': 'GSE169379 fold (p)',
 'GSE222315 fold（p）': 'GSE222315 fold (p)', '方向一致': 'Concordant',
 '判定': 'Verdict', '谱系': 'Lineage', '基因数': 'Genes', '标志基因': 'Marker genes',
 '类别': 'Category', '名称': 'Name', '基因列表': 'Gene list',
 '最高单变量 C-index': 'Best univariate C-index', '基线 C-index': 'Baseline C-index',
 '加入形态学后 C-index': 'C-index with morphology', 'Δ C-index': 'Delta C-index', 'LRT p': 'LRT p',
 '队列': 'Cohort', '策略': 'Strategy', 'AUC（95% CI）': 'AUC (95% CI)',
 '特征块': 'Feature block', '学习器': 'Learner',
 '比较': 'Comparison', '新模型': 'New model', '参照模型': 'Reference model',
 'AUC（新 / 参照）': 'AUC (new / reference)', 'ΔAUC': 'Delta AUC', '90% CI': '90% CI',
 '95% CI': '95% CI', 'BH q': 'BH q',
 '设置': 'Setting', '应答': 'Response', '95% CI ': '95% CI',
 'OR（每 SD）': 'OR (per SD)', 'Wald p': 'Wald p', '残差单独 AUC': 'Residual standalone AUC',
 'BH FDR': 'BH FDR', 'log2 文库大小': 'log2 library size', '检出基因数': 'Detected genes',
 'mean log2CPM': 'mean log2CPM', 'PC1–5 联合（5 折 CV）': 'PC1-5 joint (5-fold CV)',
 '条件': 'Condition', '重复次数': 'Replicates', 'AUC 均值': 'Mean AUC',
 '最小': 'Min', '最大': 'Max', '置零特征数 k': 'Zeroed features k',
 '占 39 特征比例': 'Share of 39 features', '2.5–97.5 百分位': '2.5th-97.5th percentile',
 '耐药程序分': 'Resistance score', '应答程序分': 'Response score',
 '综合分（由上述程序衍生）': 'Composite score (derived from the programs above)',
 '通路程序（ssGSEA 输入）': 'Pathway program (ssGSEA input)',
 '单细胞注释 marker': 'Single-cell annotation marker',
 '免疫效应': 'Immune effector', '免疫排斥': 'Immune exclusion', '抗原呈递': 'Antigen presentation',
 '检查点': 'Checkpoint', '增殖': 'Proliferation', '髓系': 'Myeloid', '内皮': 'Endothelial',
 'T 细胞炎症': 'T cell-inflamed', '癌相关成纤维细胞（CAF）': 'Cancer-associated fibroblasts (CAF)',
 '上皮（Epithelial）': 'Epithelial', '内皮（Endothelial）': 'Endothelial',
 '髓系（Myeloid）': 'Myeloid', 'T 细胞（T cell）': 'T cell',
 '中性粒细胞（Neutrophil）': 'Neutrophil', 'B/浆细胞（B/plasma）': 'B/plasma',
 'SPP1+ 巨噬细胞': 'SPP1+ macrophages',
 'Epithelial_tumor（阴性对照）': 'Epithelial_tumor (negative control)',
 'fibroblast_caf@肿瘤上皮': 'fibroblast_caf@tumor epithelium',
 'endothelial@肿瘤上皮': 'endothelial@tumor epithelium',
 'immune_exclusion@肿瘤上皮': 'immune_exclusion@tumor epithelium',
 'myeloid@巨噬细胞': 'myeloid@macrophages', 'myeloid@SPP1+ 巨噬细胞': 'myeloid@SPP1+ macrophages',
 'myeloid@单核细胞': 'myeloid@monocytes',
 '富集': 'Enriched', '不富集': 'Not enriched', '通过': 'Pass', '不可检验': 'Not testable',
 '未独立成簇': 'No independent cluster',
 '男性': 'Male', '女性': 'Female', '免疫表型 inflamed': 'Immune phenotype: inflamed',
 '免疫表型 excluded': 'Immune phenotype: excluded', '免疫表型 desert': 'Immune phenotype: desert',
 '有既往 BCG': 'Prior BCG: yes', '无既往 BCG': 'Prior BCG: no',
 '三模型集成': 'Three-model ensemble',
 '无缺失（完整 39 特征）': 'No missingness (complete 39 features)',
 '置 0 填充': 'Zero filling', 'NaN（管线内中位数填充）': 'NaN (pipeline median imputation)',
 'NaN（LightGBM 原生缺失）': 'NaN (native LightGBM missing)',
 'full_model（26 列 0 填充）': 'full_model (26 columns zero-filled)',
 'pathway_only（无 0 填充）': 'pathway_only (no zero filling)',
 'pathway_only / common-feature（无 0 填充）': 'pathway_only / common-feature (no zero filling)',
 '不做 ComBat': 'No ComBat', 'ComBat（cov=None）': 'ComBat (cov=None)',
 'ComBat（cov=应答标签）': 'ComBat (cov=response label)',
 '原始程序分（logit）': 'Raw program score (logit)', '残差（logit）': 'Residual (logit)',
 '28 特征': '28 features', '28 特征 + 11 残差': '28 features + 11 residuals',
 '临床+标志物 vs 仅通路': 'Clinical+biomarkers vs pathway only',
 '通路程序增量（无表型基线）': 'Pathway increment (no phenotype baseline)',
 '通路程序增量（原口径）': 'Pathway increment (original definition)',
 '残差增量（组成校正后）': 'Residual increment (composition-corrected)',
 '标志物增量（在临床之上）': 'Biomarker increment (over clinical)',
 '免疫表型增量': 'Immune-phenotype increment',
 '免疫表型增量（同学习器）': 'Immune-phenotype increment (same learner)',
 # TRIPOD rows
 '数据来源与研究对象': 'Data source and participants', '研究注册': 'Study registration',
 '数据与代码可得性': 'Data and code availability', '预测因子': 'Predictors',
 '结局定义': 'Outcome definition', '样本量与事件数': 'Sample size and events',
 '缺失数据': 'Missing data', '模型开发与超参数': 'Model development and hyperparameters',
 '模型比较与简约性': 'Model comparison and parsimony', '过拟合与乐观度': 'Overfitting and optimism',
 '模型可解释性': 'Model interpretability', '校准': 'Calibration', '判别力': 'Discrimination',
 '临床效用': 'Clinical utility', '外部验证': 'External validation',
 '亚组与公平性': 'Subgroups and fairness', '模型输出与使用方式': 'Model output and intended use',
 '研究目的：模型开发 + 外部验证 + 偏差归因': 'Objective: model development, external validation and bias attribution',
 '未注册（公开数据二次分析），见 4.5 第 4 条': 'Not registered (secondary analysis of public data); Section 4.5, item 4',
 '数据可得性声明（GitHub + Zenodo，DOI 待补）': 'Data availability statement (GitHub and Zenodo; DOI to be added)',
 '标题与摘要：明确为使用回归或机器学习方法的预测模型研究':
   'Title and abstract: identified as a prediction-model study using regression or machine learning',
 '标题；摘要"方法/结果"': 'Title; abstract Methods/Results',
 '1 引言末段': 'Section 1, last paragraph',
 '2.1、表 1（11 个数据集）': 'Section 2.1, Table 1 (11 datasets)',
 '2.3、2.5（21 临床 + 7 生物标志物 + 11 通路程序；25 形态学主成分）':
   'Sections 2.3 and 2.5 (21 clinical + 7 biomarker + 11 pathway features; 25 morphological components)',
 '2.4（n=298，68 事件，EPV≈1.7；未做事前样本量计算，见 4.5）':
   'Section 2.4 (n=298, 68 events, EPV about 1.7; no a priori sample-size calculation, Section 4.5)',
 '2.4（LightGBM / 逻辑回归；患者级嵌套 5×5 交叉验证）':
   'Section 2.4 (LightGBM and logistic regression; patient-level nested 5×5 cross-validation)',
 '2.4（CR/PR vs SD/PD）；外部队列终点差异见 3.4':
   'Section 2.4 (CR/PR vs SD/PD); external endpoint differences in Section 3.4',
 '2.4、3.4（外部队列 26/39 特征缺失；0 填充仅作伪影诊断，明确其不可评估性）':
   'Sections 2.4 and 3.4 (26/39 features missing externally; zero filling used for artifact diagnosis only, with evaluability explicitly denied)',
 '2.4、3.7、4.5（EPV、校准斜率<1、同队列数据驱动筛选）':
   'Sections 2.4, 3.7 and 4.5 (EPV, calibration slope below 1, data-driven screening within one cohort)',
 '2.9、3.10、表 5（SHAP）': 'Sections 2.9 and 3.10, Table 5 (SHAP)',
 '3.2、表 3（DeLong/NRI/IDI；并列报告最简模型 clinical+biomarkers）':
   'Section 3.2, Table 3 (DeLong/NRI/IDI; the simplest clinical+biomarkers model reported alongside)',
 '3.2、3.4、3.5；表 2、表 4（AUC/AP 及 Bootstrap 95% CI）':
   'Sections 3.2, 3.4 and 3.5; Tables 2 and 4 (AUC/AP with bootstrap 95% CI)',
 '3.3；补充表 S7（斜率、截距、ECE、HL、Brier、Brier skill）':
   'Section 3.3; Supplementary Table S7 (slope, intercept, ECE, HL, Brier, Brier skill)',
 '3.3；补充表 S8（原始与交叉拟合校准后 DCA）':
   'Section 3.3; Supplementary Table S8 (DCA with raw and cross-fitted calibrated probabilities)',
 '3.3（输出 0–1 应答概率；阈值按净获益确定）':
   'Section 3.3 (outputs a response probability in 0-1; thresholds set by net benefit)',
 '3.4、3.5（GSE176307、GSE328930、GSE78220）':
   'Sections 3.4 and 3.5 (GSE176307, GSE328930, GSE78220)',
 '3.9、补充表 S4（免疫表型、TMB、BCG、性别；描述性，含 Bootstrap CI）':
   'Section 3.9, Supplementary Table S4 (immune phenotype, TMB, BCG, sex; descriptive, with bootstrap CI)',
 '4.5（5 条）': 'Section 4.5 (five items)',
 '资金与利益冲突': 'Funding and conflicts of interest',
 '声明': 'Statements', '局限性': 'Limitations',
 '取 myeloid、fibroblast_caf、endothelial、immune_exclusion 四个程序的均值，再减去 immune_effector 与 apm 的均值（mean 合成，见 configs/config.yaml）':
   'Mean of the myeloid, fibroblast_caf, endothelial and immune_exclusion programs minus the mean of immune_effector and apm (mean composite; configs/config.yaml)',
 '取 immune_effector、apm、tcell_inflamed 三个程序的均值':
   'Mean of the immune_effector, apm and tcell_inflamed programs',
}


def fix(s):
    s = s.replace('（', ' (').replace('）', ')').replace('、', ', ')
    s = s.replace('，', ', ').replace('；', '; ').replace('：', ': ')
    s = s.replace('×10⁻⁴⁶', '×10⁻⁴⁶').replace('≤', '<=')
    s = s.replace('≤', '<=').replace('≥', '>=').replace('≈', 'about ')
    return s


# ---------- S18 增补与 S17/S15/封面改写（第四轮 F/H/G） ----------
PARA['补充材料：补充表 S1–S18'] = 'Supplementary Material: Supplementary Tables S1-S18'
PARA['补充表 S15. 特征块消融、配对 Bootstrap、外部归因与组成校正残差（IMvigor210，n=298，68 例应答；对应 results/metrics/r3_block_ablation.csv、r3_block_paired_bh.csv、r3_combat_attribution.csv、r3_residual_*.csv、r3_global_structure.csv）本题注统辖三张表：依次为 (a) 特征块消融、(b) 配对 Bootstrap 增量、(c) 外部归因与组成校正残差。其中 (c) 来自归因管线（results/metrics/r3_combat_attribution.csv），与正文 3.4、补充表 S17 与 S18 的建模管线（results/metrics/external_validation_combat_comparison.csv、FH_transport_matrix.csv）不是同一分析，数值不可互换解读。'] = (
    'Supplementary Table S15. Feature-block ablation, paired bootstrap, external attribution and composition-corrected residuals '
    '(IMvigor210, n=298, 68 responders; corresponding to results/metrics/r3_block_ablation.csv, r3_block_paired_bh.csv, '
    'r3_combat_attribution.csv, r3_residual_*.csv and r3_global_structure.csv). This caption governs the panels in order: '
    '(a) feature-block ablation, (b) paired-bootstrap increments, and (c) external attribution with composition-corrected residuals. '
    'Panel (c) comes from the attribution pipeline (results/metrics/r3_combat_attribution.csv) and is not the same analysis as the '
    'modelling pipeline of Section 3.4 and Supplementary Tables S17 and S18 (results/metrics/external_validation_combat_comparison.csv '
    'and FH_transport_matrix.csv); the two sets of numbers are not interchangeable.')
PARA['补充表 S17. 外部验证伪影对照：GSE176307 中 0 填充与 ComBat 的 full_model 判别力（AUC 及 95% CI；对应 results/metrics/external_validation_combat_comparison.csv）表中 pyComBat 校正以 response 为结局协变量（cov=response）；不含该协变量的敏感性结果与另一套归因管线数值见补充表 S15(c)，不可与本表互换；共有特征模型的三种批次设置见补充表 S18。'] = (
    'Supplementary Table S17. External-validation artifact control: discrimination of full_model with zero filling and with ComBat in '
    'GSE176307 (AUC and 95% CI; corresponding to results/metrics/external_validation_combat_comparison.csv). pyComBat correction in this '
    'table uses response as the outcome covariate (cov=response); sensitivity results without that covariate, and the numbers from the '
    'other attribution pipeline, are given in Supplementary Table S15(c) and are not interchangeable with this table. The three batch '
    'settings of the common-feature model are given in Supplementary Table S18.')
PARA['注：full_model 的 26 个临床与生物标志物特征在该队列以 0 填充，其 AUC 只作伪影诊断，不作性能估计，也不作泛化能力的下界或迁移失败的证据；本表已不含 common-feature 行，该模型的迁移结果见补充表 S18。本表出自应答模型管线（0 填充基线 + pyComBat 对照），与补充表 S15（c）的 ComBat 设置与残差对照（不含 0 填充基线）属不同管线，两者不可互换解读。'] = (
    'Note: the 26 clinical and biomarker features of full_model are zero-filled in this cohort, so its AUC serves only as an artifact '
    'diagnosis, not as a performance estimate, and not as a lower bound on generalization or as evidence of transport failure. This table '
    'no longer contains common-feature rows; transport results for that model are given in Supplementary Table S18. The table comes from '
    'the response-model pipeline (zero-fill baseline plus pyComBat control) and belongs to a different pipeline from the ComBat settings '
    'and residual controls of Supplementary Table S15(c) (no zero-fill baseline); the two are not interchangeable.')
PARA['补充表 S18. 共同特征模型的跨队列迁移与留一队列训练：训练队列 IMvigor210 与三个外部队列的两两互训（AUC 及 95% CI；对应 results/metrics/FH_transport_matrix.csv）'] = (
    'Supplementary Table S18. Cross-cohort transport of the common-feature model and leave-one-cohort-out training: IMvigor210 as '
    'training cohort and pairwise training between the three external cohorts (AUC and 95% CI; corresponding to '
    'results/metrics/FH_transport_matrix.csv)')
PARA['（a）训练队列为 IMvigor210，三个外部队列 × 三种批次设置（9 行）；不校正与 ComBat（cov=None）为主分析，ComBat（cov=response）仅作乐观上界'] = (
    '(a) Training cohort IMvigor210, three external cohorts × three batch settings (9 rows); no correction and ComBat (cov=None) are the '
    'main analysis, and ComBat (cov=response) serves only as an optimistic upper bound')
PARA['（b）留一队列训练：三个外部队列两两互为训练与测试 × 三种批次设置（18 行）'] = (
    '(b) Leave-one-cohort-out training: the three external cohorts serve pairwise as training and test cohorts × three batch settings (18 rows)')
PARA['注：判别力为在训练队列全部样本上拟合、原样迁移至测试队列所得的 AUC，未在训练队列内做交叉验证；95% CI 为 1,000 次病人级分层 Bootstrap 的 2.5–97.5 百分位。特征为两队列共有的 11 个 ssGSEA 通路程序，不产生 0 填充；三种批次设置分别为不做校正、ComBat（cov=None）与 ComBat（cov=response），后者把测试队列的结局标签带入特征变换，只作乐观上界，不参与结论。（b）中 18 个区间全部包含 0.5，其中 GSE328930 → GSE176307（ComBat cov=None）的下界恰为 0.500。（a）中 GSE78220 为黑色素瘤队列，仅用于跨癌种对照。'] = (
    'Note: discrimination is the AUC obtained by fitting on all samples of the training cohort and transporting the model unchanged to '
    'the test cohort, with no cross-validation inside the training cohort; 95% CIs are 2.5–97.5 percentiles of 1,000 patient-level '
    'stratified bootstrap resamples. Features are the 11 ssGSEA pathway programs shared by the two cohorts, so no zero filling occurs. '
    'The three batch settings are no correction, ComBat (cov=None) and ComBat (cov=response); the last brings test-cohort outcome labels '
    'into the feature transform and serves only as an optimistic upper bound that does not enter any conclusion. All 18 intervals in (b) '
    'include 0.5, and the lower bound for GSE328930 → GSE176307 under ComBat (cov=None) is exactly 0.500. In (a), GSE78220 is a melanoma '
    'cohort used only as a cross-cancer control.')
CELL['训练队列'] = 'Training cohort'
CELL['测试队列'] = 'Test cohort'
CELL['n / 应答'] = 'n / responders'
CELL['批次设置'] = 'Batch setting'
CELL['不校正'] = 'No correction'

PARA['注：判别力为在训练队列全部样本上拟合、原样迁移至测试队列所得的 AUC，未在训练队列内做交叉验证；95% CI 为 1,000 次病人级分层 Bootstrap 的 2.5–97.5 百分位。特征为两队列共有的 11 个 ssGSEA 通路程序，不产生 0 填充；三种批次设置分别为不做校正、ComBat（cov=None）与 ComBat（cov=response），后者把测试队列的结局标签带入特征变换，只作乐观上界，不参与结论。（b）中 18 个区间全部包含 0.5，其中 GSE328930 → GSE176307（ComBat cov=None）的下界恰为 0.500。（a）中 GSE78220 为黑色素瘤队列，仅用于跨癌种对照。（a）与主文表 4 为同一组数值，正文表 4 另设“读法”列区分主分析与乐观上界；（b）仅在本表给出。'] = (
    'Note: discrimination is the AUC obtained by fitting on all samples of the training cohort and transporting the model unchanged to '
    'the test cohort, with no cross-validation inside the training cohort; 95% CIs are 2.5–97.5 percentiles of 1,000 patient-level '
    'stratified bootstrap resamples. Features are the 11 ssGSEA pathway programs shared by the two cohorts, so no zero filling occurs. '
    'The three batch settings are no correction, ComBat (cov=None) and ComBat (cov=response); the last brings test-cohort outcome labels '
    'into the feature transform and serves only as an optimistic upper bound that does not enter any conclusion. All 18 intervals in (b) '
    'include 0.5, and the lower bound for GSE328930 → GSE176307 under ComBat (cov=None) is exactly 0.500. In (a), GSE78220 is a melanoma '
    'cohort used only as a cross-cancer control. Panel (a) repeats the values of Table 4 in the main text, where an additional reading '
    'column marks the main analysis versus the optimistic upper bound; panel (b) is given only here.')

doc = Document(SRC)


def has_cjk(s):
    return any(ord(c) > 0x2E80 for c in s)


left_p, left_c = [], []

for p in doc.paragraphs:
    t = p.text
    s = t.strip()
    if not s:
        continue
    if s in PARA:
        tr = PARA[s]
    else:
        tr = CELL.get(s, fix(s))
        if has_cjk(tr):
            left_p.append(s)
    for i, r in enumerate(p.runs):
        r.text = tr if i == 0 else ''
    if not p.runs:
        p.add_run(tr)

for t in doc.tables:
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                s = p.text.strip()
                if not s:
                    continue
                tr = CELL.get(s)
                if tr is None:
                    tr = fix(s)
                if has_cjk(tr):
                    left_c.append(s)
                for i, r in enumerate(p.runs):
                    r.text = tr if i == 0 else ''
                if not p.runs:
                    p.add_run(tr)

doc.save(OUT)
print('saved', OUT)
print('paras left with CJK:', len(left_p))
for s in sorted(set(left_p)):
    print('  P:', s[:120])
print('cells left with CJK:', len(left_c))
for s in sorted(set(left_c)):
    print('  C:', s[:120])
