# Multimodal Integration Predicts Immune Checkpoint Inhibitor Response in Bladder Cancer and Identifies a Prognostically Relevant Morphological Phenotype, with Single-Cell and Spatial Transcriptomic Delineation of Resistance-Associated Cell Origins

**Running title:** Bladder ICI response prediction

Mingwei Bai¹, Zhengmin Gu², Ye Zhang², Zhiping Ni¹, Lang Guo³*

¹ Jimei Technology Group Co., Ltd., Shenyang 110002, China
² Medical Records Management Center, The First Affiliated Hospital of China Medical University, Shenyang 110002, China
³ School of Pharmacy, Shenyang Medical College, Shenyang 110034, China

*Corresponding author: Lang Guo (guolang1016@symc.edu.cn)

## Abstract

**Background:** Immune checkpoint inhibitors (ICIs) benefit some advanced urothelial carcinoma (UC), but response rates remain below 25%, with response-prediction tools lacking. Single biomarkers (e.g., PD-L1, tumor mutational burden [TMB]) perform poorly, and stromal/immune resistance features in the tumor microenvironment (TME) remain unintegrated into multimodal prediction or validation.

**Methods:** IMvigor210 (atezolizumab, advanced UC; n=298, 22.8% response) trained a LightGBM on 39 features (21 clinical, 7 biomarkers, 11 pathway scores), with nested 5×5 cross-validation, 1000-bootstrap 95% CIs and calibration. External validation: GSE176307 (atezolizumab, n=87), GSE328930 DUTRENEO (neoadjuvant ICI, muscle-invasive bladder cancer, n=63) and GSE78220 (melanoma anti-PD-1, n=27); pyComBat and a common-feature model attributed bias. Morphology used GigaPath/CHIEF/TiTAN embeddings (TRACE), aggregated and PCA-reduced to 25 components, evaluated in TCGA-BLCA (C-index, likelihood ratio test). GSE135337 (42,823 cells/8 samples) was quality-controlled and re-annotated (40,346 cells), with 500 matched permutations localizing resistance-program origins; non-circular tests linked program scores to ICI response in IMvigor210/GSE176307, and GSE171351 (4,086 spots/4 Visium) assessed barrier–immune spatial patterns.

**Results:** Full-model out-of-fold AUC was 0.755 (95% CI 0.686–0.817), average precision 0.509, Brier 0.147, Brier skill 0.168, calibration slope 0.633, ECE 0.066, Hosmer–Lemeshow p=0.040. Clinical+biomarkers (AUC 0.764) was best, beating clinical (ΔAUC +0.135, DeLong p=0.048); adding pathways (full 0.755) gave no gain (p=0.880). External full_model showed 0-fill artifacts from missing data (GSE176307 AUC 0.462, CI crossing 0.5), but the 11 shared transcriptomic features (no 0-fill) recovered to 0.741 (CI 0.612–0.857); pyComBat raised it to 0.622. Morphology raised TCGA-BLCA C-index from 0.658 to 0.736 (Δ+0.078, LRT p<0.001); me_01 correlated with resistance score (rho=0.248, FDR=2.3×10⁻⁵). Resistance/barrier programs localized to myeloid/stromal cells (myeloid→macrophage fold=13.5; SPP1+ macrophage fold=4.33; fibroblast_caf→SPP1+ macrophage fold=7.24) but not tumor epithelium (fold=0.033, p=1.000, n=31,886). Resistance_score (IMvigor210) and fibroblast_caf (GSE176307) linked to lower response (nominal p<0.05, not reaching FDR<0.05); spatial neighborhood test was negative.

**Conclusions:** A multimodal model predicts ICI response in bladder cancer; external bias reflects missing clinical data, not lost transcriptomic signal. Resistance programs are stromal/immune-derived and their higher scores associate with lower response, providing a methodological and mechanistic basis for validation in large cohorts with complete clinical data.

**Keywords:** bladder cancer; urothelial carcinoma; immune checkpoint inhibitor; response prediction; multimodal integration; single-cell RNA sequencing; spatial transcriptomics; pathological morphology

---

## 1. Introduction

Urothelial carcinoma (UC) is the tenth most common malignancy worldwide, with the bladder accounting for more than 90% of cases. Immune checkpoint inhibitors (ICIs), represented by PD-1/PD-L1 inhibitors, have transformed the treatment landscape of advanced UC: atezolizumab and pembrolizumab have been approved for second-line therapy after platinum-based chemotherapy failure and for some first-line cisplatin-ineligible patients. However, even in highly PD-L1–selected populations, objective response rates are only approximately 20%–30%, most patients exhibit primary resistance [4], and treatment-related immune adverse events together with high medical costs make "precision selection of patients who benefit" an urgent clinical need.

Biomarkers currently used in clinical practice for ICI decision-making have clear limitations. PD-L1 immunohistochemistry (IHC) is affected by detection antibodies, scoring thresholds and intratumoral heterogeneity, giving limited predictive performance. Although the predictive value of tumor mutational burden (TMB) in UC has been reported by multiple studies, its single dimension is insufficient to capture complex immune resistance mechanisms. In recent years, accumulating evidence indicates that ICI resistance in UC is determined not only by tumor-cell-intrinsic factors but also closely relates to immune-exclusion barriers in the tumor microenvironment (TME)—a stromal barrier formed by cancer-associated fibroblasts (CAFs), endothelial cells and myeloid cells (e.g., SPP1+ macrophages) can physically and functionally exclude effector T cells, generating an "immune-excluded" microenvironment [2,3,16]. However, studies that integrate such TME resistance mechanisms into clinical-grade prediction models in the form of computable pathway programs and validate them at single-cell and spatial resolution remain insufficient.

At the technical level, current UC ICI response-prediction studies generally have three methodological gaps. First, most models are built and cross-validated within a single cohort; external validation cohorts usually have small sample sizes (n<90) and severe missingness in clinical/biomarker data, so that the confidence intervals of external AUCs frequently cross 0.5, and the true generalization ability of the model is over- or underestimated. Second, integration of multimodal information such as transcriptomics, clinical features and pathological morphology mostly stops at feature concatenation, lacking quantitative comparison of the incremental value of each modality and calibration assessment. Third, there is often a "disconnect" between prediction models and resistance mechanisms—the prediction scores produced by models lack mechanistic explanation at the cell-type and spatial-structure levels, making it difficult to guide subsequent target discovery.

This study aims to build a multimodal ICI response-prediction framework integrating clinical features, biomarkers, transcriptomic resistance programs and H&E whole-slide morphology, and to mechanistically validate the resistance signals on which the model relies through single-cell and spatial transcriptomics. We used IMvigor210 as the training cohort and evaluated model performance and calibration under strict patient-level nested cross-validation; we assessed generalization in multiple independent external cohorts (including the prospective phase II DUTRENEO trial) and, innovatively, performed attribution analysis of external generalization bias to quantify the impact of data completeness in public cohorts on model evaluation; we incorporated TRACE pathology foundation-model embeddings to validate the clinical incremental value of the morphology modality; finally, using GSE135337 and GSE171351, we assessed the mechanistic relevance of resistance signals at the cellular and spatial levels with non-circular tests (direct program-score–response association and single-cell stromal-cell localization), avoiding circular enrichment arguments.

---

## 2. Materials and Methods

### 2.1 Study Cohorts and Data Sources

This study is a secondary analysis based on public datasets; all data were obtained from public repositories (GEO, TCGA, EGA and public R data packages), in compliance with the data-use agreements of each dataset. The study did not involve collection of new human-subject samples, and no additional ethics approval or informed consent was required. The included cohorts were divided into five categories by purpose (see Table 1):

**(1) Response-prediction training cohort**
- **IMvigor210**: a phase II clinical trial cohort of atezolizumab for locally advanced or metastatic UC (n=348), of whom 298 had evaluable response labels (CR/PR defined as responders, SD/PD as non-responders), with a response rate of 22.8%. Expression data came from the IMvigor210CoreBiologies R package [1,2] (count matrix); clinical and biomarker data (TMB, PD-L1 IC/TC, neoantigen load, etc.) came from the accompanying clinical table.

**(2) External response-validation cohorts**
- **GSE176307**: a cohort of atezolizumab for advanced UC [15] (n=87, 16 responders); RNA-seq quantified to TPM by salmon.
- **GSE328930 (DUTRENEO)**: a prospective phase II trial of neoadjuvant durvalumab+tremelimumab in MIBC [31] (n=63, 33 responders); RNA-seq count matrix and clinical table from GEO [21].

**(3) Cross-cancer validation cohort**
- **GSE78220**: a melanoma anti-PD-1 [14] (pembrolizumab) cohort (n=27), used to assess the cross-cancer generalization ability of the bladder-cancer model.

**(4) Survival-endpoint validation cohorts (for exploratory prognostic analysis of the resistance program score)**
- **UC_GENOME** (n=176, 153 evaluable for survival), **TCGA-BLCA** (n=408, non-ICI cohort [23], used only as a transcriptomic prognostic reference), **GSE32894** [30] (n=308, 224 evaluable for survival).

**(5) Mechanism-validation cohorts**
- **GSE135337** [28]: bladder-cancer single-cell RNA sequencing (42,823 cells / 8 samples from 7 patients: 7 primary tumors BC1–BC7 and 1 paired adjacent normal tissue BCN).
- **GSE171351** [29]: bladder-cancer spatial transcriptomics (10x Visium, 4,086 spots / 4 patients).

Cohorts that could not be included due to restricted access (see Limitations): PCD4989g and IMmotion150, whose raw data are under controlled access at EGA and for which this study did not obtain authorization.

### 2.2 Expression Matrix Unification and Preprocessing

Expression matrices from all cohorts were processed uniformly: gene symbols were upper-cased and de-duplicated (averaged for duplicate genes); all were converted to the log2(CPM+1) scale to eliminate scale differences across quantification pipelines (counts/TPM/FPKM). For single-cell data, scanpy was used for quality control, normalization and highly variable gene selection; spatial data were scored subsequently based on the merged h5ad object provided by GSE171351.

### 2.3 Immune/Resistance Pathway Program Scoring

9 base pathway programs were constructed based on the literature (immune_effector, apm, checkpoint, myeloid, fibroblast_caf, endothelial, immune_exclusion, tcell_inflamed, proliferation; full gene lists in Supplementary Table S1), from which two composite scores, resistance_score and response_score, were further derived, giving 11 pathway features in total. Single-sample gene set enrichment analysis (ssGSEA) [5-7] was used to compute pathway enrichment scores for each sample/cell/spot; the score reflects the relative activation level of the program in the sample. The "barrier/resistance programs" composed of fibroblast_caf, endothelial, immune_exclusion, etc., were used to build the resistance program composite score (resistance_score).

### 2.4 Response-Prediction Modeling and Cross-Validation

Using IMvigor210 as the training set, four model types were built and feature ablation was performed:
- **clinical_only** (21 features): age, sex, ECOG, smoking history, prior BCG, prior platinum, metastatic sites, immune phenotype, etc.;
- **biomarkers_only** (7 features): TMB, PD-L1 IC, PD-L1 TC, neoantigen load, etc.;
- **pathway_only** (11 features): ssGSEA pathway program scores;
- **full_model** (39 features): concatenation of the above three modalities.

LightGBM [8] (for the full model and bi-modal combinations) and logistic regression (for single modalities, as an interpretable baseline) were used, both implemented in scikit-learn [12]. For the class imbalance at a response rate of 22.8%, `class_weight=balanced` was set. To prevent leakage of multiple samples from the same patient into different folds, **patient-level nested 5×5 cross-validation** (outer 5-fold evaluation, inner 5-fold tuning) was applied, outputting out-of-fold (OOF) predicted probabilities. All 95% confidence intervals for AUC and AP were estimated by **1000 Bootstrap** resamples. Probability calibration used Platt/isotonic calibration, and Brier score, Brier skill score, calibration slope, expected calibration error (ECE) and Hosmer–Lemeshow test were reported.

### 2.5 Batch Correction and Attribution of External Generalization Bias

Platform and batch effects exist across external cohorts. **pyComBat** [10] (with cohort as batch and response as a covariate to preserve biological signal) was used for batch correction. To quantify the impact of missing public-cohort data on model evaluation, an attribution analysis was designed: in GSE176307, four strategies were compared—(1) direct prediction by full_model (the 26 missing clinical/biomarker features 0-filled, "0-fill artifact"); (2) pathway_only / common-feature model (using only the 11 transcriptomic pathway features shared by the two cohorts, no 0-fill); (3) full_model + pyComBat correction; (4) common-feature + pyComBat correction. The source of external generalization bias was attributed through AUC differences.

### 2.6 H&E Morphological Feature Extraction (TRACE)

The morphology branch used slide-level TCGA-BLCA H&E whole-slide embeddings from the public dataset **TRACE** [34] (IUCompPath/TRACE, no authorization required). Embeddings from three pathology foundation models were integrated: **GigaPath** [19] (slide-level, 20x), **CHIEF** [33] (10x) and **TiTAN** [32] (20x) (all public self-supervised pathology foundation models whose pan-cancer diagnostic performance was evaluated by an independent benchmark [20]). For each patient, embeddings of multiple slides were averaged into a patient-level representation; after standardization, the concatenated matrix of the three-model embeddings was subjected to PCA, and the top 25 principal components (denoted me_01–me_25) were taken as morphological features. In TCGA-BLCA (n=380 with morphology and survival data), features passing a preset threshold (C-index≥0.60 predefined as the threshold for inclusion in the main text) were selected by univariate C-index, and Cox regression was used to evaluate the incremental value of morphological features over the clinical baseline model (C-index change Δ and likelihood ratio test [LRT]).

### 2.7 Survival Analysis

Cox proportional-hazards regression [13] was used to evaluate the association between the resistance program score (resistance_score, dichotomized by cohort-internal median into high/low groups) and overall survival, reporting C-index, hazard ratio (HR) and log-rank p value. Clinical incremental value was evaluated by comparing C-index and LRT p value between the "clinical baseline model" and the nested "clinical baseline + morphology/pathway" model; **covariates of the clinical baseline model included age, pathological stage and grade** (all available in TCGA-BLCA clinical data and included in the baseline), to rule out the possibility that the morphological increment merely substitutes for stage/grade information. TCGA-BLCA is a non-ICI-treated cohort; its survival outcomes serve only as a transcriptomic prognostic reference and are not used for extrapolation of ICI response conclusions.

### 2.8 Single-Cell RNA Sequencing Analysis

GSE135337 [28] (8 samples from 7 patients: 7 primary tumors BC1–BC7 and 1 paired adjacent normal tissue BCN, 42,823 cells in total) was re-annotated following the standard scanpy [11] workflow: after quality control (n_genes∈[200,6000], mitochondrial fraction pct_counts_mt<20%, genes expressed in at least 3 cells, retaining 21,793 genes), 42,455 cells remained; Scrublet (expected_doublet_rate=0.06, removing the top 5% by doublet score) removed 2,109 doublets (5.0%), leaving 40,346 cells; then normalization (log1p-CPM) → 2,000 highly variable genes → PCA(50) → neighbors(15) → UMAP → Leiden clustering (resolution=0.8, 19 clusters). Cell-type annotation was based on mean log1p expression of canonical lineage markers within clusters and cross-cluster z-score, using hierarchical assignment: strongly positive immune lineages (z≥2 and absolute mean≥0.2) took priority; otherwise, EPCAM/KRT8/KRT18 mean≥0.5 was assigned to epithelium; the rest took the highest z among qualified candidates. Final cell populations were Epithelial_tumor (31,886, 79.0%), Neutrophil (5,094), SPP1_macrophage (2,255), T_cell (528, 1.3%), Macrophage (475), Plasma (86) and Smooth_muscle (22); marker expression of each cluster is detailed in results/metrics/scrna_cluster_marker_expression.csv. ssGSEA scores of the 11 pathway programs were computed on each cell. To test the cell-type specificity of resistance programs, **expression-quantile-matched random gene-set null controls** were constructed: for each program, an equal number of random gene sets matching its gene expression distribution were drawn from the whole genome, repeated **500 permutations**, to compute fold enrichment and empirical p value of the observed score relative to the random null distribution (p=(number of more extreme permutations+1)/(total permutations+1)). Of note: this null control cannot fully eliminate the structural bias that "the gene set itself is cell-type specific"; therefore the relevant high folds are interpreted in the main text as "cell-type expression localization". What truly establishes the signal origin is the negative control that fibroblast_caf is not enriched in tumor epithelium (n=31,886).

### 2.9 Spatial Transcriptomics Analysis

For GSE171351 (4,086 spots / 4 Visium sections), ssGSEA scores of barrier programs (fibroblast_caf, endothelial, immune_exclusion) and immune/effector programs (immune_effector, tcell_inflamed, apm, etc.) were computed on each spot. Spot-level **Spearman correlation** between the barrier composite score and the immune-effector composite score was computed, and significance was assessed by permutation test. A **non-circular spatial neighborhood test** was additionally set up: barrier-high spots were defined by the upper quartile of the barrier score, and tcell-high spots by the upper quartile of immune_effector + tcell_inflamed (the two groups defined by different program composites to avoid circularity); the median distance from each barrier-high spot to its nearest tcell-high spot was computed and compared with a null distribution of 1,000 permutations that randomly shuffled tcell-high labels within each section. Of note: grouping by the median of the barrier composite score and then testing enrichment of the barrier program in barrier-high is circular (the grouping variable is composed of the program under test); its result is only described in the main text and not used as mechanistic evidence.

### 2.10 Model Interpretability

**SHAP** (SHapley Additive exPlanations) [9] was used to attribute feature importance in full_model, outputting a ranking of mean(|SHAP value|) for each feature to identify key drivers of response prediction.

### 2.11 Statistical Analysis

Between-group comparisons of continuous variables used the Mann–Whitney U test; correlations used Spearman rank correlation; multiple testing used Benjamini–Hochberg FDR correction [22]. All statistical tests were two-sided, with p<0.05 (or FDR<0.05) considered significant. Survival analysis was implemented with lifelines. Empirical p values of permutation tests were computed as (number of more extreme permutations+1)/(total permutations+1). Discrimination comparison of paired ROC curves used the **DeLong test** [26] (midrank variance–covariance estimation); model incremental value used **net reclassification improvement** (NRI, reporting continuous NRI and categorical NRI with prevalence as threshold) and **integrated discrimination improvement** (IDI, approximate normal test) [27], both computed from paired OOF predicted probabilities on the same samples. To avoid circular enrichment arguments, univariate logistic regression was run for each pathway program on IMvigor210 and GSE176307 to test the association between its per-sample ssGSEA score and ICI response, reporting AUC, odds ratio (OR) per 1-standard-deviation increase and Wald p value, with BH correction for multiple testing.

### 2.12 Software and Reproducibility

All analyses were based on Python 3.12, with key dependencies including lightgbm, scikit-learn, lifelines, pycombat, scanpy, anndata, numpy and pandas. All code and configuration files are publicly available in the GitHub repository (https://github.com/worldbmw/bladder-ici-response-prediction) and archived at Zenodo for a persistent identifier (DOI) to ensure full reproducibility; random seeds were fixed.

---

## 3. Results

### 3.1 Cohort Overview

This study integrated 9 public datasets, covering response-prediction training (IMvigor210, n=298 evaluable), external response validation (GSE176307, GSE328930), cross-cancer validation (GSE78220), survival endpoints (UC_GENOME, TCGA-BLCA, GSE32894) and mechanism validation (GSE135337 single-cell, GSE171351 spatial). Sample sizes, responder counts and purposes of each cohort are detailed in Table 1. The training-set response rate was 22.8%; among external cohorts, GSE176307 had a response rate of 18.4% (16/87), and GSE328930 (DUTRENEO neoadjuvant) had 52.4% (33/63), reflecting real differences in response rates across treatment lines and regimens.

![Figure 1. Study design and multimodal analysis workflow overview](outputs/figures/workflow_overview.png)

**Figure 1. Study design and multimodal analysis workflow.** The top band states the study objective: to integrate clinical features, biomarkers, transcriptomic resistance programs and H&E morphological features to build a multimodal prediction framework for ICI response in bladder cancer, delineate the cell origins of resistance programs via single-cell and spatial transcriptomics, and simultaneously quantify generalization bias caused by missing external-cohort data. The main body is divided into four progressive stages by analytical logic: (A) **Data cohorts**, covering six classes of public datasets for response modeling and validation, survival endpoints, single-cell/spatial and H&E imaging; (B) **Multimodal features and modeling**, building 39-dimensional features from ssGSEA pathway program scores (×11), clinical (×21) and biomarkers (×7), incorporating TRACE pathology foundation-model embeddings reduced by PCA to 25 morphological principal components, evaluated by patient-level nested 5×5 cross-validation and 1000 Bootstrap, with calibration and SHAP interpretability analysis; (C) **Validation and attribution**, comparing full-model direct prediction (missing features 0-filled) with the common-feature model (no 0-fill) to quantify the source of external generalization bias, and evaluating the prognostic increment of morphology over the clinical model (Cox regression + likelihood ratio test) as well as cross-modal association; (D) **Cell-origin localization of resistance signals**, testing cell-type specificity of resistance programs with 500 expression-matched permutation null controls at single-cell resolution (40,346 cells, re-annotated after QC and doublet removal), and testing the spatial distribution of barrier programs and barrier–immune relationships with within-section random permutation on spatial transcriptomics (4,086 spots). Arrows A→D indicate the progressive flow of analysis. The bottom band summarizes four core conclusions: training OOF AUC 0.755, common-feature external AUC 0.741, morphological C-index increment +0.078, and resistance programs specifically driven by myeloid/stromal cells while negative in tumor epithelium.

**Table 1. Overview of study cohorts** (corresponding to results/metrics/cohort_manifest.csv, cohort_summary.csv)

| Cohort | Purpose | Treatment/Background | Sample size | Evaluable / Responders | Data type |
|------|------|-----------|--------|----------------|----------|
| IMvigor210 | Training | atezolizumab (advanced UC) | 348 | 298 / 68 (22.8%) | RNA-seq + clinical + biomarkers |
| GSE176307 | External response validation | atezolizumab (advanced UC) | 87 | 87 / 16 | RNA-seq (clinical missing) |
| GSE328930 (DUTRENEO) | External response validation | neoadjuvant durvalumab+tremelimumab (MIBC) | 63 | 63 / 33 | RNA-seq + clinical |
| GSE78220 | Cross-cancer validation | anti-PD-1 (melanoma) | 27 | 27 / 15 | RNA-seq |
| UC_GENOME | Survival endpoint | bladder cancer cohort | 176 | 153 | RNA-seq + survival |
| TCGA-BLCA | Survival/morphology | non-ICI cohort (prognostic reference) | 408 | 382 (morphology)/380 (survival) | RNA-seq + H&E + survival |
| GSE32894 | Survival endpoint | bladder cancer cohort | 308 | 224 | expression + survival |
| GSE135337 | Single-cell mechanism | bladder cancer | 8 samples / 42,823 cells | — | scRNA-seq |
| GSE171351 | Spatial mechanism | bladder cancer | 4 cases / 4,086 spots | — | 10x Visium |

### 3.2 Training-Set Performance and Feature Ablation of the Multimodal Response Model

On the IMvigor210 training set (n=298), full_model (39 features) achieved OOF AUC = 0.755 (95% CI 0.686–0.817) and average precision (AP) = 0.509, outperforming any single-modality ablation model in AUC (Figure 2, Table 2). Feature ablation revealed a clear gradient of modality contribution:
- **biomarkers_only** (7 features): AUC 0.704 (CI 0.630–0.774);
- **clinical_only** (21 features): AUC 0.630 (CI 0.556–0.707);
- **pathway_only** (11 features): AUC 0.509 (CI 0.434–0.584).

Notably, the pathway program score alone had limited ability to predict response (AUC≈0.51). To quantify the incremental value of each modality, we performed DeLong test, net reclassification improvement (NRI) and integrated discrimination improvement (IDI) analysis on paired OOF predictions of each model on the same 298 samples (Table 3, Supplementary Figure SF2). The results showed that the main driver of performance improvement was the **biomarker block**: adding biomarkers to the clinical model raised AUC from 0.630 to 0.764 (ΔAUC +0.135, DeLong p=0.048, IDI +0.129, p<0.001). However, adding pathway programs to a model already containing clinical and biomarker features did not significantly improve discrimination (full 0.755 vs clinical+biomarkers 0.764, ΔAUC −0.009, DeLong p=0.880, IDI −0.003, p=0.885; continuous NRI only +0.059); adding pathway programs to the clinical model (clinical+pathway vs clinical, ΔAUC −0.015, p=0.841) or to the biomarker model (biomarkers+pathway vs biomarkers, ΔAUC +0.031, p=0.670) also did not reach significance. Among individual biomarkers, the predictive AUC of TMB was 0.728 and of PD-L1 IC was 0.618, consistent with previous reports. These results suggest that transcriptomic pathway programs provide limited complementary information within this training cohort and cannot significantly improve the discrimination of a model already containing clinical and biomarker features; their value lies more in mechanistic interpretability and external common-feature validation (see 3.4) than in incremental performance within the training set.

![Figure 2. OOF ROC curve of full_model on the training set](results/figures/roc_oof.png)
![Supplementary Figure SF1. Feature ablation: OOF AUC comparison of modality combinations](results/figures/feature_ablation_oof.png)

**Table 2. OOF performance of feature ablation on the IMvigor210 training set** (corresponding to results/metrics/feature_ablation_oof.csv)

| Model | Algorithm | No. features | AUC (95% CI) | AP |
|------|------|--------|----------------|-----|
| pathway_only | Logistic | 11 | 0.509 (0.434–0.584) | 0.235 |
| clinical_only | Logistic | 21 | 0.630 (0.556–0.707) | 0.322 |
| biomarkers_only | Logistic | 7 | 0.704 (0.630–0.774) | 0.439 |
| clinical+biomarkers | LightGBM | 28 | 0.764 (0.700–0.827) | 0.478 |
| biomarkers+pathway | LightGBM | 18 | 0.735 (0.666–0.801) | 0.442 |
| clinical+pathway | LightGBM | 32 | 0.615 (0.542–0.683) | 0.315 |
| **full_model** | **LightGBM** | **39** | **0.755 (0.686–0.817)** | **0.509** |

![Supplementary Figure SF2. Statistical tests of modality increment: ΔAUC (DeLong), continuous NRI and IDI](results/figures/delong_nri_idi.png)

**Table 3. Paired OOF increment statistical tests for modality combinations (DeLong / NRI / IDI)** (corresponding to results/metrics/model_comparison_stats.csv; n=298 paired samples, response rate 22.8%; NRI threshold taken as prevalence 0.228)

| Comparison (a vs b) | AUC_a | AUC_b | ΔAUC | DeLong p | NRI (continuous) | IDI | IDI p |
|----------------|-------|-------|------|----------|-------------|-----|-------|
| full vs clinical+biomarkers | 0.755 | 0.764 | −0.009 | 0.880 | +0.059 | −0.003 | 0.885 |
| full vs clinical | 0.755 | 0.630 | +0.125 | 0.118 | +0.664 | +0.125 | <0.001 |
| full vs biomarkers | 0.755 | 0.704 | +0.051 | 0.501 | +0.289 | +0.026 | 0.406 |
| clinical+biomarkers vs clinical | 0.764 | 0.630 | +0.135 | 0.048 | +0.661 | +0.129 | <0.001 |
| clinical+pathway vs clinical | 0.615 | 0.630 | −0.015 | 0.841 | −0.082 | −0.010 | 0.533 |
| biomarkers+pathway vs biomarkers | 0.735 | 0.704 | +0.031 | 0.670 | +0.047 | −0.025 | 0.395 |
| full vs pathway_only | 0.755 | 0.509 | +0.246 | <0.001 | +0.822 | +0.177 | <0.001 |
| clinical+biomarkers vs biomarkers | 0.764 | 0.704 | +0.060 | 0.331 | +0.321 | +0.029 | 0.305 |

Note: ΔAUC = AUC_a − AUC_b; DeLong p<0.05 indicates a significant discrimination difference; IDI is integrated discrimination improvement (approximate normal test). Bold highlights key non-significant comparisons indicating that pathway programs provide no incremental discrimination.

**Same-cohort comparison with published ICI response-prediction methods.** To meet the conventional requirement in this field, we paired our model against published ICI response-prediction indicators on exactly the same 298 evaluable IMvigor210 samples and the same response labels (Table 4, Figure 3). The OOF AUC of our full_model was 0.755, numerically slightly higher than the other comparison methods, but the gap with the strongest single indicator TMB (AUC 0.728) was only 0.027; the 95% CI of full_model (0.686–0.817) overlapped substantially with the point estimates of TMB and other comparison indicators, so this study does not claim statistical superiority over these methods: among single biomarkers, TMB was strongest (AUC 0.728) and PD-L1 IC was 0.618; at the transcriptomic level, the published TIDE immune-exclusion signature (TIDE-exclusion, ssGSEA; [25]) had AUC=0.530, the IMvigor210-derived T-effector (Teff) signature ([2]) was 0.495, and the IMPRES 15-gene-pair signature ([24]) was 0.501. Four points should be stated honestly: (1) all comparisons were computed on the same samples and same labels to avoid sample-selection differences; (2) IMPRES was computed in log2-normalized expression space following the published 15-gene-pair rule (mean of gene expression ratios) to eliminate the effect of gene length and library size on ranking; Figure 3 additionally shows IMPRES computed in linear raw expression space (AUC 0.434) as a robustness control, and Table 4 reports only the more robust log-space version; (3) **at the imbalanced response rate of 22.8%, average precision (AP) is more informative than AUC, and TMB's AP=0.526 was slightly higher than full_model's AP=0.509**—indicating that TMB is the strongest single indicator for discriminating response in this cohort, and the advantage of our model lies mainly in AUC (overall discrimination) rather than AP; (4) **our model is an OOF estimate on the training cohort, whereas the comparison methods are fixed signatures/single indicators not trained on that cohort, so the two are not fully equivalent**—a more rigorous comparison should be performed in an external cohort with complete clinical features, but limited by feature missingness in public external cohorts (see 3.4), this comparison can currently only be done internally within IMvigor210. Taken together with Table 3: the clinical+biomarker block (AUC 0.764) is the most discriminative combination in the training set, and adding pathway programs (full_model, AUC 0.755) did not significantly improve discrimination (DeLong p=0.880); therefore this study explicitly positions pathway programs as an **interpretability and mechanism-characterization module** (see 3.12 SHAP: checkpoint and immune_exclusion entered the top feature-importance ranks), rather than a performance driver; performance improvement is mainly driven by integration of clinical features and biomarkers.

![Figure 3. Comparison of our model with published ICI response-prediction methods on the same 298 IMvigor210 samples (AUC; AP see Table 4)](results/figures/published_comparison.png)

**Table 4. Same-cohort comparison of our model with published ICI response-prediction methods** (n=298 IMvigor210 evaluable samples, paired; AUC/AP computed on the same response labels)

| Method | Type | AUC | AP |
|------|------|-----|-----|
| Our full_model (OOF) | multimodal (39 features, LightGBM) | 0.755 | 0.509 |
| TMB | single biomarker | 0.728 | 0.526 |
| PD-L1 IC | single biomarker | 0.618 | 0.296 |
| TIDE-exclusion signature (ssGSEA) | transcriptomic signature [25] | 0.530 | 0.242 |
| IMPRES (15 gene pairs, log space) | transcriptomic signature [24] | 0.501 | 0.263 |
| Teff (T-effector) signature (ssGSEA) | transcriptomic signature [2] | 0.495 | 0.226 |

Note: The official TIDE total score requires calculation via its online tool; what is compared here is its published immune-exclusion signature component (CAF/M2/MDSC gene sets); IMPRES is computed as the mean of gene expression ratios in log2-normalized expression space.

### 3.3 Probability Calibration and Clinical Decision Curve

After calibration of full_model's OOF probabilities, Brier score = 0.147 (lower than the constant-model reference of 0.176), Brier skill score = 0.168; calibration slope = 0.633 (<1, indicating overconfidence), ECE = 0.066; Hosmer–Lemeshow test χ²=16.19 (df=8), p=0.040, indicating statistically significant miscalibration on the training set. The slope <1 together with the significant HL test indicate that, under the small sample of 68 events / 39 features (EPV≈1.7), the model is overfitted and predicted probabilities tend to be overconfident. Decision curve analysis (DCA, see supplementary figure) shows that the model still provides positive net benefit within a reasonable threshold-probability range, but its probability output requires further calibration on external data (e.g., Platt scaling / isotonic regression) before clinical usability is assessed.

![Supplementary Figure SF3. Training-set probability calibration curve (A) and calibration/DCA quantitative metrics (B)](results/figures/sf3_calibration_combined.png)

### 3.4 External Validation and Attribution of External Generalization Bias

In external response-validation cohorts, full_model performed markedly weaker than on the training set: GSE176307 AUC = 0.462 (95% CI 0.300–0.632, CI crossing 0.5), GSE328930 AUC = 0.441 (CI 0.309–0.587). We further attributed this generalization bias and found that its main cause was not failure of transcriptomic signal, but the **0-fill artifact caused by missing clinical/biomarker data in public cohorts**: in GSE176307, 26 of the 39 features of full_model were 0-filled because the cohort did not report the corresponding clinical/biomarker values, severely distorting model input.

To strip this artifact, we re-evaluated using only the 11 transcriptomic pathway features shared between the training and external cohorts (common-feature model, no 0-fill): in GSE176307, the common-feature model AUC recovered to **0.741** (95% CI 0.612–0.857), AUPRC 0.349, significantly better than full_model's 0.462 (Figure 4, Table 5). After pyComBat batch correction, full_model AUC rose to 0.622 (CI 0.474–0.760), and common-feature+ComBat was likewise 0.741, indicating that batch correction can partially alleviate but cannot fundamentally eliminate the information loss from 0-fill. This attribution result suggests that, given complete data, transcriptomic pathway signals have cross-cohort generalization potential; but this conclusion is supported only in GSE176307, and the negative result on GSE328930 (see below) indicates that its robustness still requires validation in larger cohorts with unified endpoints.

In GSE328930 (DUTRENEO, relatively complete data), full_model AUC = 0.441 (CI 0.309–0.587), common-feature AUC = 0.568 (CI 0.421–0.713), pathway_only AUC = 0.527, all close to random level, and after pyComBat correction full_model was still 0.410 (Table 5). This result is inconsistent with GSE176307, indicating that "transcriptomic signal generalization" is supported in only 1 of 2 external cohorts and must not be over-claimed. It should be emphasized that DUTRENEO defined response as pathological complete response (pCR) after neoadjuvant therapy, whereas the training set IMvigor210 used CR/PR assessed by RECIST 1.1; the response scales and treatment backgrounds are not directly comparable, and the DUTRENEO response rate (52.4%) was markedly higher than IMvigor210 (22.8%). Therefore the near-random performance on GSE328930 may reflect either a true generalization limitation of the model or differences in endpoint definition and treatment line, and must be further validated in larger cohorts with unified endpoints.

![Figure 4. External validation and attribution. A: ROC of full_model, common-feature pathway model and after ComBat correction on GSE176307/GSE328930; B: coverage gap of the 39 model features in external cohorts (actually available vs 0-filled)](results/figures/fig4_external_combined.png)
![Supplementary Figure SF4. External validation AUC comparison bar chart (with 95% CI)](results/figures/external_combat_auc_bars.png)

**Table 5. External validation and attribution analysis (AUC and 95% CI)** (corresponding to results/metrics/external_validation_combat_comparison.csv)

| Cohort | Strategy | n | Responders | AUC (95% CI) | AUPRC |
|------|------|---|--------|----------------|-------|
| GSE176307 | full_model (26 columns 0-filled) | 87 | 16 | 0.462 (0.300–0.632) | 0.189 |
| GSE176307 | pathway_only / common-feature (no 0-fill) | 87 | 16 | **0.741** (0.612–0.857) | 0.349 |
| GSE176307 | full_model + pyComBat | 87 | 16 | 0.622 (0.474–0.760) | 0.241 |
| GSE176307 | common-feature + pyComBat | 87 | 16 | 0.741 (0.610–0.864) | 0.358 |
| GSE328930 | full_model | 63 | 33 | 0.441 (0.309–0.587) | 0.501 |
| GSE328930 | pathway_only (no 0-fill) | 63 | 33 | 0.527 (0.381–0.667) | 0.559 |
| GSE328930 | full_model + pyComBat | 63 | 33 | 0.410 (0.268–0.550)\* | 0.464 |
| GSE328930 | common-feature + pyComBat | 63 | 33 | 0.568 (0.421–0.713) | 0.573 |

\* After pyComBat correction in GSE328930, full_model AUC remained below random (0.410), indicating that batch correction failed to improve generalization in this cohort; see Section 3.4 discussion for details.

### 3.5 Cross-Cancer Generalization Assessment

To test the transferability of the bladder-cancer model across cancer types, full_model was applied to the melanoma anti-PD-1 cohort GSE78220 (n=27), yielding AUC = 0.481 (95% CI 0.264–0.717), close to random. This result honestly indicates that the model trained on bladder cancer has weak cross-cancer generalization, as expected—immune microenvironments and resistance mechanisms differ fundamentally across cancer types, and the model should not be applied across cancer types directly. This negative result also emphasizes the need for cancer-type-specific training or domain-adaptive transfer for future pan-cancer ICI response prediction.

### 3.6 Exploratory Prognostic Analysis of the Resistance Program Score at Survival Endpoints

The prognostic value of the resistance program score (resistance_score, Cox regression on continuous score) was evaluated in three independent bladder-cancer survival cohorts:
- **UC_GENOME** (n=153, ICI-treated cohort): C-index = 0.533, HR per +1 unit of continuous score = 0.437, log-rank p = 0.458;
- **TCGA-BLCA** (n=408, non-ICI cohort): C-index = 0.554;
- **GSE32894** (n=224): C-index = 0.551, HR per +1 unit of continuous score = 0.618.

The C-index of all three cohorts was slightly above 0.50 (0.53–0.55), suggesting that the resistance program score has weak discrimination for overall survival, but **none of the associations reached statistical significance (p > 0.05)**, and the directions were not fully consistent across cohorts—higher scores tended toward longer survival in UC_GENOME and GSE32894 but toward shorter survival in TCGA-BLCA, which may relate to treatment background (ICI vs non-ICI), sample size and event-count limitations of each cohort. Therefore this study does not claim that the resistance program score is a stable OS prognostic marker; survival-endpoint analysis serves only as exploratory validation of the transcriptomic signal, and the main conclusions remain based on response prediction and mechanism validation. TCGA-BLCA is a non-ICI cohort, and its results are not used for extrapolation of ICI benefit prediction.

![Supplementary Figure SF5. Kaplan–Meier curves of TCGA-BLCA stratified by high/low resistance program score](results/figures/km_tcga_resistance.png)
![Supplementary Figure SF6. Box plots of resistance program score distribution across cohorts](results/figures/resistance_score_cohort_boxplot.png)

### 3.7 Prognostic Increment Value of Pathological Morphological Features over the Clinical Model

In TCGA-BLCA (n=380), slide-level embeddings of three pathology foundation models—GigaPath + CHIEF + TiTAN—were integrated, aggregated at the patient level and reduced by PCA to 25 principal components (me_01–me_25). The highest univariate C-index of the three-model ensemble (ensemble_3model) was 0.611 (me_06), crossing the predefined 0.60 threshold for inclusion in the main text (among single models, TiTAN had the most significant increment, with C-index rising from 0.659 to 0.751, Δ=+0.093, LRT p=0.0005).

Adding the 25 morphological principal components to the clinical baseline model (C-index = 0.658) raised the **ensemble model C-index to 0.736 (Δ=+0.078), with likelihood ratio test LRT statistic = 147.5 (df=25), p<0.001**, indicating that the morphology modality provides highly significant incremental prognostic information beyond clinical variables.

![Figure 5. Highest univariate C-index of each pathology foundation-model embedding in TCGA-BLCA (red dashed line is the 0.60 threshold, n=380)](outputs/figures/morphology_univariate_cindex.png)

**Table 6. Prognostic increment of pathology foundation-model embeddings over the clinical model (TCGA-BLCA, n=380)** (corresponding to results/metrics/trace_model_survival_comparison.csv, tcga_clinical_increment.json)

| Model | Highest univariate C-index | Baseline C-index | C-index after adding morphology | Δ C-index | LRT p | Passed (≥0.60) |
|------|---------------------|---------------|------------------------|-----------|-------|---------------|
| GigaPath (20x) | 0.587 | 0.659 | 0.709 | +0.050 | 0.418 | No |
| CHIEF (10x) | 0.568 | 0.659 | 0.713 | +0.054 | 0.378 | No |
| TiTAN (20x) | 0.588 | 0.659 | 0.751 | +0.093 | 0.0005 | No |
| **Three-model ensemble** | **0.611** | **0.659** | **0.736** | **+0.078** | **0.012 (ensemble) / <0.001 (with all 25 PCs, df=25)** | **Yes** |

### 3.8 Cross-Modal Association between Morphology and Transcriptomics

To verify whether morphological features captured histological information related to resistance programs, Spearman correlations between the 25 morphological principal components and the transcriptomic resistance program score were computed (TCGA-BLCA, n=382). The results showed that **me_01 was significantly positively correlated with the resistance program score (rho=0.248, FDR=2.3×10⁻⁵)**, and me_01 differed significantly between the high/low resistance-score groups (high-group median 0.741 vs low-group -0.016, FDR=0.0002). In addition, me_06 showed a significant negative correlation (rho=-0.157, FDR=0.027). This cross-modal association indicates that the morphological principal components extracted by the pathology foundation model do encode microenvironmental phenotypic information consistent with the transcriptomic resistance programs, providing biological support for "morphology–transcriptome" modality complementarity.

![Supplementary Figure SF7. Spearman correlation between morphological principal components and transcriptomic resistance program score (green FDR<0.05, orange FDR<0.10, n=382)](outputs/figures/cross_modal_correlation_bar.png)

**Supplementary Table ST1. Cross-modal association between morphological principal components and resistance program score (top 5)** (corresponding to results/metrics/cross_modal_correlation.csv, cross_modal_group_diff.csv)

| Principal component | Spearman rho vs resistance score | FDR | Between-group difference FDR (high vs low resistance) |
|--------|------------------------|-----|------------------------------|
| me_01 | 0.248 | 2.3×10⁻⁵ | 0.0002 |
| me_06 | -0.157 | 0.027 | 0.117 |
| me_08 | -0.130 | 0.092 | 0.117 |
| me_10 | 0.109 | 0.187 | 0.278 |
| me_14 | -0.099 | 0.187 | 0.117 |

### 3.9 Mechanistic Validation: Association of Pathway Program Scores with ICI Response and Cell-Type Localization

To address the circular-argument concern of "defining groups by a program itself and then testing enrichment of that program", this section uses two non-circular tests to assess mechanistic relevance from independent angles.

**(1) Direct association of program scores with ICI response (non-circular test).** On the training cohort IMvigor210 (n=298) and the external cohort GSE176307 (n=87), univariate logistic regression was run on the per-sample ssGSEA score of each pathway/immune program to directly test its association with ICI response (Figure 6). Results (full values in results/metrics/mechanism_program_vs_response.csv): at nominal p<0.05, **resistance_score was significantly negatively associated with response in IMvigor210 (OR=0.72 per 1 SD increase, p=0.023), and fibroblast_caf was significantly negatively associated with response in GSE176307 (OR=0.60, p=0.048)**; immune_exclusion showed a consistent negative trend in both cohorts (IMvigor210 OR=0.78, p=0.076; GSE176307 OR=0.65, p=0.101); apm showed a positive trend in GSE176307 (OR=2.39, p=0.077). Higher scores of barrier-related programs (fibroblast_caf, endothelial, immune_exclusion) corresponded to lower response probability, with consistent direction across the two cohorts; note that immune_effector and myeloid did not show consistent direction across the two cohorts (Figure 6), so consistency is limited to barrier/resistance-related programs, supporting their mechanistic relevance at the clinical-endpoint level (rather than circular enrichment). It should be stated honestly that after BH multiple-testing correction, none of the above associations reached FDR<0.05, indicating that **the independent discrimination of a single program is limited**—which is precisely why clinical and biomarker features need to be integrated to build a multimodal model, and also mutually corroborates the conclusion in 3.2 that pathway programs modeled alone give AUC≈0.509.

![Figure 6. Non-circular mechanism test: AUC of each program's ssGSEA score predicting ICI response (IMvigor210 and GSE176307; n=298 / n=87)](results/figures/mechanism_program_response_auc.png)

**(2) Single-cell cell-type localization (GSE135337).** To address concerns about single-cell annotation reliability, this study re-annotated GSE135337 following the standard scanpy workflow: 42,455 cells after QC (n_genes∈[200,6000], pct_counts_mt<20%), Scrublet removed 2,109 doublets (5.0%) leaving 40,346 cells, Leiden (resolution=0.8) clustered into 19 clusters then annotated hierarchically by cross-cluster z-score of lineage markers (Methods 2.8). Final composition: tumor epithelium 31,886 (79.0%), neutrophils 5,094 (12.6%), SPP1+ macrophages 2,255 (5.6%), T cells 528 (1.3%), macrophages 475, plasma cells 86, smooth muscle 22 (Figure 7A, Supplementary Table ST2). Of note: among the 8 samples, BCN was paired adjacent normal tissue (immune-enriched, containing all T cells), BC1–BC7 were primary tumors (dominated by tumor epithelium), and BC4 primary tumor was already dominated by SPP1+ macrophages in the original data—the above compositional differences come from the GSE135337 dataset itself [28], not from annotation errors in this study. It should be stated honestly that the T-cell proportion in this dataset was only 1.3% (a single cluster clearly positive for CD3D/TRAC, 528 cells), and no independent CAF or endothelial cell clusters were resolved—possibly related to sample dissociation bias, high tumor-cell proportion and failure of rare stromal cells to form independent clusters at res=0.8; therefore mechanistic localization mainly falls on myeloid and smooth-muscle/stromal cell populations. Using expression-quantile-matched random gene sets for 500 permutations to test enrichment of each program in cell types (Figure 7B, Supplementary Table ST2): the myeloid program was enriched in macrophages (fold=13.5, p=0.006) and SPP1+ macrophages (fold=4.33, p=0.046); tcell_inflamed was enriched in macrophages (fold=14.2, p=0.006); fibroblast_caf was enriched in SPP1+ macrophages (fold=7.24, p=0.018) and smooth muscle (fold=33.1, p=0.002, but n=22 requires caution). The known limitation of this test should be stated first: these high folds partly reflect that the gene sets are themselves cell-type marker genes, and the expression-quantile-matched null control cannot fully eliminate the structural bias that "gene sets are intrinsically cell-type specific"; therefore they should be understood as **cell-type expression localization** rather than strong independent evidence. What is truly informative is the negative control: **the fibroblast_caf program had fold=0.033, p=1.000 in tumor epithelial cells (n=31,886), showing no enrichment at all** (Figure 7C), proving that the barrier signal on which the model relies is driven by myeloid/stromal cells rather than tumor epithelium, establishing the specificity of the signal origin at the cellular level.

![Figure 7. Cell-type localization of resistance programs at the single-cell level. A: cell-type composition of the 8 samples (BC1–BC7 primary tumors, BCN paired adjacent normal tissue); B: fold enrichment of each program in each cell type (values cross-checkable with Supplementary Table ST2); C: null distribution of the expression-matched random gene-set permutation test for enrichment of the fibroblast_caf program in tumor epithelial cells (n=31,886) (red vertical line is the observed value, fold=0.033, empirical p=1.000)](results/figures/fig6_scrna_combined.png)

**Supplementary Table ST2. Cell-type localization of single-cell programs (fold enrichment, 500 permutations; corresponding to results/metrics/scrna_enrichment_nulltest.csv)**

| Program | Cell type | n cells | fold | p |
|------|---------|--------|------|---|
| myeloid | Macrophage | 475 | 13.5 | 0.006 |
| myeloid | SPP1_macrophage | 2,255 | 4.33 | 0.046 |
| tcell_inflamed | Macrophage | 475 | 14.2 | 0.006 |
| fibroblast_caf | SPP1_macrophage | 2,255 | 7.24 | 0.018 |
| fibroblast_caf | Smooth_muscle | 22 | 33.1 | 0.002 |
| immune_exclusion | SPP1_macrophage | 2,255 | 2.98 | 0.066 |
| fibroblast_caf | **Epithelial_tumor (negative control)** | 31,886 | **0.033** | **1.000** |

Note: High folds partly arise because the gene sets are themselves cell-type markers (see main text 3.9); this re-annotation did not resolve independent CAF or endothelial cell clusters, so program localization is listed under myeloid/smooth-muscle populations; the negative control of fibroblast_caf not being enriched in tumor epithelium is the key non-circular evidence. p is the empirical p from 500 permutations ((k+1)/(501)).

### 3.10 Spatial Transcriptomics: Spatial Pattern of Barrier–Immune Relationships

The spatial relationship between barrier and immune programs was analyzed in GSE171351 (4,086 spots / 4 Visium sections). It should first be clarified that the previous practice of "dividing barrier-high/low by the median of the barrier composite score and then testing enrichment of the barrier program in barrier-high" is circular—the grouping variable is composed of the program under test, and its p<0.002 does not constitute mechanistic evidence but is only a descriptive sanity check. Therefore this section reports the spatial pattern from a non-circular perspective:

- **Non-circular spatial signals are inconsistent and do not support the simplified narrative of "barrier excluding T cells"**: in the barrier-high vs barrier-low comparison, three immune-related programs not involved in defining the barrier grouping (non-circular) showed inconsistent directions—immune_effector Δ=+0.231 (p=0.060, not significant), **tcell_inflamed Δ=+0.349 (p=0.017, higher in barrier-high regions)**, apm Δ=+0.275 (p=0.107). tcell_inflamed being higher in barrier-high regions is opposite to the "immune exclusion" narrative, indicating that at Visium (~55 µm) resolution the spatial pattern is complex and cannot be simplified as barrier excluding T cells (Supplementary Table ST3, Figure 8).
- **Spot-level barrier–immune correlation is weakly positive**: Spearman **rho=0.220** (p=9×10⁻⁴⁶, n=4,086) between the barrier composite score (fibroblast_caf + endothelial + immune_exclusion) and the immune-effector composite score (immune_effector + tcell_inflamed + apm). At Visium (~55 µm spot) resolution, this more likely reflects co-expression of programs in the same tissue region rather than spatial mutual exclusion; the spatial relationship of "barrier excluding T cells" needs validation at higher resolution (e.g., single-cell spatial transcriptomics), so no strong inference is drawn here.
- **Non-circular spatial neighborhood test (negative result, transparently reported)**: two independent spot groups were defined by *different* program composites—barrier-high (upper quartile of barrier score) and tcell-high (upper quartile of immune_effector + tcell_inflamed); the median distance from each barrier-high spot to its nearest tcell-high spot was computed and compared with a null distribution of 1,000 permutations randomly shuffling tcell-high labels within each section. Pooled across the 4 sections, the ratio of the observed median distance to the null-distribution mean was 1.00 (p≈1.0), with no significant spatial isolation observed (this figure was removed from the main text because the Visium regular grid makes nearest-neighbor distance nearly constant and the test has limited power; values in results/metrics/mechanism_spatial_neighborhood.csv; negative conclusion recorded in Limitation item 8).

Taken together, the spatial data support that "barrier programs and immune-effector programs are not universally co-upregulated", but fail to confirm spatial exclusion at Visium resolution; mechanistic relevance is mainly supported jointly by the "program-score–response" association and single-cell stromal localization in 3.9.

![Figure 8. Barrier–immune pattern at the spatial transcriptomics level. A: distribution of barrier programs and immune-effector programs in tissue (A1–D1 are the 4 Visium tissue section IDs of the GSE171351 dataset); B: program-score comparison between barrier-high and barrier-low spots; C: correlation heatmap of programs across spots](results/figures/fig7_spatial_combined.png)

**Supplementary Table ST3. Differences in spatial programs between barrier-high vs barrier-low (descriptive; corresponding to results/metrics/spatial_barrier_specificity_nulltest.csv, spatial_barrier_immune_summary.json)**

| Program | barrier-high mean | barrier-low mean | Δ (high−low) | p |
|------|--------------------|--------------------|------------|---|
| fibroblast_caf | 4.600 | 2.875 | +1.725 | <0.002\* |
| endothelial | 2.206 | 0.650 | +1.556 | <0.002\* |
| immune_exclusion | 3.283 | 1.880 | +1.402 | <0.002\* |
| immune_effector | 0.715 | 0.484 | +0.231 | 0.060 |
| tcell_inflamed | 1.224 | 0.875 | +0.349 | 0.017 |
| apm | 4.626 | 4.350 | +0.275 | 0.107 |

\* Note: Because the barrier-high grouping for fibroblast_caf / endothelial / immune_exclusion is composed of themselves, the p values are circular test results and are only descriptive, not mechanistic evidence. Barrier–immune spot-level correlation rho=0.220, p=9×10⁻⁴⁶ (n=4,086).

### 3.11 Subgroup Analysis

Subgroup analyses were performed on training-set OOF predictions by immune phenotype, TMB, prior BCG history and sex (Supplementary Figure SF8, Supplementary Table ST4):
- **Immune phenotype**: among 244 cases with known immune phenotype (54 of the 298 cases had missing immune phenotype and were excluded from this subgroup), the excluded type (n=113) had the highest AUC = **0.824**, the inflamed type (n=62) AUC = 0.756, and the desert type (n=69) AUC = 0.575—the model performed best for the immune-excluded microenvironment, consistent with the mechanistic finding of barrier programs;
- **TMB**: TMB<8 (n=178) AUC = 0.730 vs TMB≥8 (n=120) AUC = 0.672;
- **Prior BCG**: no prior BCG (n=231) AUC = 0.778 vs prior BCG (n=67) AUC = 0.676;
- **Sex**: male (n=233) AUC = 0.771 vs female (n=65) AUC = 0.662.

Differences in AUC across subgroups may reflect differences in the strength of predictive signals across biological subgroups, and are also affected by sample size and event count in each subgroup; they require validation in larger external cohorts.

![Supplementary Figure SF8. Subgroup analysis AUC forest plot](results/figures/subgroup_auc_forest.png)

**Supplementary Table ST4. Training-set OOF subgroup analysis** (corresponding to results/metrics/subgroup_all_extended.csv)

| Subgroup | n | Responders | OOF AUC | AUPRC |
|------|---|--------|---------|-------|
| Immune phenotype excluded | 113 | 28 | 0.824 | 0.643 |
| Immune phenotype inflamed | 62 | 19 | 0.756 | 0.562 |
| Immune phenotype desert | 69 | 14 | 0.575 | 0.320 |
| TMB<8 | 178 | 21 | 0.730 | 0.380 |
| TMB≥8 | 120 | 47 | 0.672 | 0.591 |
| No prior BCG | 231 | 53 | 0.778 | 0.575 |
| Prior BCG | 67 | 15 | 0.676 | 0.393 |
| Male | 233 | 57 | 0.771 | 0.558 |
| Female | 65 | 11 | 0.662 | 0.296 |

### 3.12 Feature Interpretability (SHAP)

SHAP analysis showed that the top 5 most important features in full_model were, in order: **tmb** (mean|SHAP|=1.531), **checkpoint** (0.844), **prior_bcg_Y** (0.836), **immune_exclusion** (0.724), **ecog** (0.716) (Supplementary Figure SF9, Table 7). TMB was the strongest response predictor, followed by the checkpoint pathway program and prior BCG history; immune_exclusion entered the TOP5, and resistance/immune-related pathway programs such as endothelial, myeloid and apm also occupied important positions (Table 7), indicating that microenvironmental immune exclusion and resistance signals play an important role in model decisions, echoing the single-cell and spatial mechanistic findings at the interpretability level.

![Supplementary Figure SF9. SHAP feature-importance beeswarm plot (A) and mean absolute importance bar plot (B)](results/figures/sf9_shap_combined.png)

**Table 7. SHAP top feature importance** (corresponding to results/metrics/feature_importance_shap.csv)

| Rank | Feature | Category | mean(\|SHAP\|) |
|------|------|------|----------------|
| 1 | tmb | biomarker | 1.531 |
| 2 | checkpoint | pathway program | 0.844 |
| 3 | prior_bcg_Y | clinical | 0.836 |
| 4 | immune_exclusion | pathway program | 0.724 |
| 5 | ecog | clinical | 0.716 |
| 6 | metastasis_sites_LN Only | clinical | 0.709 |
| 7 | endothelial | pathway program | 0.678 |
| 8 | myeloid | pathway program | 0.669 |
| 9 | apm | pathway program | 0.559 |
| 10 | metastasis_sites_Liver | clinical | 0.526 |

---

## 4. Discussion

### 4.1 Main Findings

This study built a multimodal framework integrating clinical features, biomarkers, transcriptomic resistance programs and H&E whole-slide morphology to predict ICI response in bladder cancer, and mechanistically validated the resistance signals through single-cell and spatial transcriptomics. The core findings can be summarized in three points. First, multimodal integration achieved robust performance on the training set (OOF AUC 0.755), but probability calibration was inadequate under the small sample (HL p=0.040, calibration slope 0.633); paired DeLong/NRI/IDI analysis further showed that within the training set the performance improvement was mainly driven by the biomarker block (clinical+biomarkers vs clinical: ΔAUC +0.135, DeLong p=0.048, IDI +0.129, p<0.001), while adding pathway programs to a model already containing clinical and biomarker features did not significantly improve discrimination (full vs clinical+biomarkers: ΔAUC −0.009, DeLong p=0.880, IDI −0.003), suggesting that transcriptomic pathway programs provide limited incremental information within the training set. Second, and the most important methodological contribution of this study—we systematically quantified the impact of external-cohort data completeness on model evaluation, proving that the weak external generalization of full_model (GSE176307 AUC 0.462) was mainly caused by the 0-fill artifact from 26/39 missing clinical/biomarker features in the public cohort, rather than failure of transcriptomic signal—using only the cross-cohort shared transcriptomic features recovered AUC to 0.741. Third, at the mechanistic level, resistance programs were localized at the single-cell level to be specifically expressed by myeloid and stromal/smooth-muscle cells (especially SPP1+ macrophages) (fibroblast_caf not enriched in 31,886 tumor epithelial cells, fold=0.033), and their higher scores were associated with lower response probability in both ICI cohorts (resistance_score: IMvigor210 OR=0.72; fibroblast_caf: GSE176307 OR=0.60, nominal p<0.05); at the spatial level, barrier–immune showed only weak positive correlation at Visium resolution and the neighborhood-distance test was negative, failing to confirm spatial exclusion, so the spatial conclusion should be regarded as a directional hint rather than confirmation (see 3.9–3.10 and Limitation item 8).

### 4.2 Comparison with Previous Work

Previous UC ICI response-prediction studies mostly relied on transcriptomic features from a single cohort. The IMvigor210 cohort itself has been used by multiple studies to build prediction models, some reporting high internal cross-validation AUC, but external validation is generally insufficient. This study differs in: (1) not only reporting external AUC, but also attributing external generalization bias, clearly distinguishing "model signal failure" from "data-missing artifact", which is rare among similar studies; (2) incorporating pathological morphology (based on pathology foundation-model embeddings) into the multimodal framework and quantifying its significant increment over the clinical model (C-index Δ=+0.078, LRT p<0.001); (3) methodologically using non-circular tests (direct program-score–response association, single-cell stromal-cell localization) instead of the circular argument of "defining groups by a program itself and then testing enrichment of that program", and honestly reporting the negative result of the spatial neighborhood-distance test and associations not reaching significance after BH correction, avoiding false positives and over-claiming in pathway enrichment analysis.

At the mechanistic level, this study supports and refines the concept of "immune-excluded" UC resistance [18]. Previous studies have reported the roles of CAFs and endothelial cells in UC immune exclusion, but fewer have incorporated them into prediction models as computable pathway programs and validated them at single-cell/spatial resolution. We found that the myeloid program was enriched in macrophages (fold=13.5) and SPP1+ macrophages (fold=4.33), consistent with recent reports that SPP1+ macrophages act as key mediators of immune exclusion, suggesting they may serve as potential therapeutic targets.

### 4.3 Mechanistic Insights and Clinical Implications

SHAP analysis showed that the checkpoint and immune_exclusion pathway programs entered the TOP5 feature importance; combined with the single-cell localization results, this suggests that the model's predictive signal relates to a microenvironmental phenotype of "immune checkpoint activation + myeloid/stromal barrier" (note: at the spatial level, physical exclusion of effector T cells by the barrier was not confirmed at Visium resolution, see 3.10). In subgroup analysis, the model performed best for immune-excluded patients (AUC 0.824), consistent with this mechanistic direction. Clinically, this means that for immune-excluded UC, combination therapeutic strategies targeting the myeloid/stromal barrier or SPP1+ macrophages may improve ICI response, which deserves validation in prospective studies.

The incremental value of the morphology modality (C-index rising from 0.658 to 0.736) suggests that the morphological principal components extracted by the pathology foundation model from routine H&E slides encode information consistent with the transcriptomic resistance programs (me_01 vs resistance score rho=0.248), which offers the possibility of initial screening relying only on H&E in resource-limited settings where transcriptomics is difficult to obtain.

### 4.4 Methodological Contribution: Attribution of External Generalization Bias

We consider an independent contribution of this study to the field to be at the methodological level: clinical and biomarker data in public ICI cohorts (especially GEO datasets) are often missing. If a trained model containing clinical features is applied directly to an external cohort, the missing features are default-filled with 0 or the mean, which severely distorts model input and yields low and misleading external AUC. By comparing full_model (0-filled) with the common-feature model (no 0-fill) in GSE176307 (0.462 vs 0.741), this study quantified this bias and demonstrated the partial alleviation by pyComBat batch correction (0.622). This finding suggests that future multicenter validation studies should prioritize ensuring the completeness of clinical data in external cohorts, or report the performance of the "common-feature model" as a lower-bound reference during evaluation.

### 4.5 Limitations

This study has the following limitations, all honestly reported:
1. **95% CI of external full-model AUC crosses 0.5**: full_model AUC in GSE176307 and GSE328930 was 0.462 and 0.441, respectively, with CIs crossing 0.5, limited by missing clinical/biomarker data in public cohorts; although the common-feature model recovered to 0.741 in GSE176307, suggesting transcriptomic signal has generalization potential, the true external performance of the full model still needs validation in large cohorts with complete clinical data.
2. **Small sample size in some external cohorts**: GSE176307 (n=87), GSE328930 (n=63) and GSE78220 (n=27) have limited sample sizes, leading to wide AUC confidence intervals and unstable point estimates; AUC estimation precision is limited in some subgroups (e.g., desert type n=69, female n=65) in the subgroup analysis.
3. **Controlled-access cohorts could not be included**: PCD4989g and IMmotion150 were not included for validation because their raw data are under EGA controlled access and this study did not obtain authorization, limiting the breadth of external validation.
4. **TCGA-BLCA is a non-ICI cohort**: its survival results serve only as a transcriptomic prognostic reference and cannot be extrapolated to ICI benefit prediction; the morphological incremental value was also evaluated on a non-ICI survival endpoint.
5. **Limited interpretability of morphological features**: this study used slide-level embedding principal components (PCA) of pathology foundation models, which are data-driven implicit morphological representations rather than manually interpretable morphometric features (e.g., TLS density, tumor–stroma ratio, mitotic count), making it difficult to directly state "which histological morphology" drove the prediction; future work should combine interpretable morphological features or pathologist expert annotation for further dissection.
6. **Weak cross-cancer generalization**: the bladder-cancer model had an AUC of only 0.481 on the melanoma cohort GSE78220, honestly reflecting cancer-type-specific limitations; the model cannot be applied across cancer types directly.
7. **Mechanism-validation cohorts are not from the same source as the training cohort**: the single-cell (GSE135337) and spatial (GSE171351) cohorts did not receive ICI treatment, and mechanistic conclusions are based on cell/spatial localization of resistance programs rather than direct longitudinal validation of treatment response. In addition, after strict QC and doublet removal, GSE135337 had only 1.3% T cells (528/40,346), and no independent CAF or endothelial cell clusters were resolved at Leiden res=0.8, suggesting this dataset has tumor-cell enrichment and dissociation bias, with limited resolution of rare stromal cells; therefore mechanistic localization (especially CAF/endothelial-related) needs cross-validation at higher resolution or in more single-cell datasets.
8. **Limited strength of mechanistic evidence**: the association of single pathway programs with ICI response did not reach FDR<0.05 after BH multiple-testing correction, the spatial neighborhood-distance test was negative at Visium resolution, and the high single-cell folds partly reflect marker-gene identity; therefore mechanistic conclusions should be regarded as directional hints rather than confirmation, and require further validation in treatment-paired cohorts at higher resolution (e.g., single-cell spatial transcriptomics).
9. **Collinearity among pathway programs**: spot-level spatial correlation showed that tcell_inflamed was highly correlated with immune_effector (ρ=0.87) and apm (ρ=0.74), and fibroblast_caf was highly correlated with immune_exclusion (ρ=0.75) and endothelial (ρ=0.61) (Figure 8C), suggesting that these "independent" programs partly capture the same microenvironmental signal rather than being fully orthogonal; this explains the limited discrimination of the pathway_only model (AUC 0.509), and the marginal importance of each program in SHAP should be interpreted in the context of collinearity and not regarded as independent contributions.
10. **The 0.60 morphology threshold is an exploratory threshold**: the 0.60 C-index reference line in Figure 5 is used only to screen morphological principal components reported in the main text, not as a statistical significance criterion; whether a single model enters the multimodal ensemble is based on the likelihood ratio test (LRT) p value and the 95% CI of Δ C-index (Table 6), not on crossing this line—for example, TiTAN had the most significant increment (Δ=+0.093, LRT p=0.0005) yet did not cross the 0.60 univariate line, as the two measure different questions (marginal prognostic value vs univariate discrimination).

### 4.6 Future Research Directions

Future work should prioritize: (1) including multicenter ICI cohorts with complete clinical and biomarker data (e.g., controlled-access PCD4989g, IMmotion150 and domestic prospective cohorts) to validate the true external performance of the full model under conditions without 0-fill; (2) conducting cancer-type-specific or domain-adaptive pan-cancer ICI response modeling; (3) combining pathology foundation-model embeddings with manual morphometric features and pathologist expert annotation to improve the interpretability of the morphology modality; (4) designing prospective validation of combination targeted therapy based on the mechanistic findings of SPP1+ macrophages and the myeloid/stromal barrier; (5) performing pre-/post-treatment single-cell and spatial dynamic analyses in ICI-treated paired cohorts to directly verify the causality of resistance programs on response.

---

## 5. Conclusion

This study integrated clinical features, biomarkers, transcriptomic resistance programs and H&E morphological features to build a multimodal prediction model of ICI response in bladder cancer, and completed mechanistic validation of resistance signals at the single-cell and spatial transcriptomic levels. The model performed robustly on the training set (OOF AUC 0.755), and the pathological morphology modality provided significant clinical incremental value (C-index Δ=+0.078). Most importantly, through attribution analysis we proved that the weak external generalization of the full model was mainly caused by the 0-fill artifact from missing clinical data in public cohorts, rather than failure of transcriptomic signal—using only the cross-cohort shared transcriptomic features recovered AUC to 0.741. Single-cell evidence showed that resistance programs are mainly expressed by myeloid cells (macrophages, SPP1+ macrophages) and stromal/smooth-muscle cells rather than tumor epithelium (fibroblast_caf fold=0.033 in 31,886 tumor epithelial cells), and their higher scores are associated with lower ICI response probability; at the spatial level, spatial exclusion was not confirmed at Visium resolution, and the conclusion needs further validation at higher resolution (e.g., single-cell spatial transcriptomics). This study provides a methodological framework and mechanistic basis for precision population selection of ICI in bladder cancer, which requires further validation in large cohorts with complete clinical data.

---

## Statements

**Ethics Statement:** This study is a secondary analysis of publicly available, de-identified datasets (IMvigor210, GSE176307, GSE328930, GSE78220, TCGA-BLCA, UC_GENOME, GSE135337, GSE171351, GSE32894); no new human or animal experiments were conducted, and no new clinical samples or patient information were collected. Given that all data were previously published and de-identified, this study was granted exemption from informed consent and ethics approval by the institutional ethics committee of the authors' institution.

**Author Contributions:** Mingwei Bai: conceptualization, methodology, software, data curation, formal analysis, visualization, writing—original draft; Zhengmin Gu: data curation, validation, writing—review and editing; Ye Zhang: investigation, resources, validation; Zhiping Ni: formal analysis, validation, visualization; Lang Guo: conceptualization, supervision, project administration, funding acquisition, writing—review and editing. All authors have read and approved the final manuscript. (Please verify and adjust the CRediT categories according to actual contributions.)

**Funding:** This research received no specific grant from any public, commercial or not-for-profit agency.

**Conflict of Interest:** The authors declare that no commercial or financial relationships that could be construed as a potential conflict of interest existed during the conduct of this study.

**Data Availability Statement:** All raw data used in this study come from public databases: IMvigor210 (EGAS00001002556 and the author-published R package), GSE176307, GSE328930, GSE78220, GSE135337, GSE171351, GSE32894 (NCBI Gene Expression Omnibus), TCGA-BLCA (NCI Genomic Data Commons), UC_GENOME (cBioPortal study ID blca_bcan_hcrn_2022; dbGaP phs003066.v1.p1). Processed intermediate data, all analysis code and configuration files were uploaded at submission to GitHub (https://github.com/worldbmw/bladder-ici-response-prediction) and Zenodo ([DOI to be added]), enabling complete reproduction of all results in this article.

**Acknowledgments:** We thank the research groups and consortia that generated and publicly released the datasets used in this study, for providing valuable data resources for secondary analysis.

**Supplementary Material:** The supplementary material of this article includes Supplementary Figures SF1–SF9 and Supplementary Tables ST1–ST4 (see the supplementary material list at the end; uploaded together at submission).

---

## References

1. Rosenberg JE, Hoffman-Censits J, Powles T, et al. Atezolizumab in patients with locally advanced and metastatic urothelial carcinoma who have progressed following treatment with platinum-based chemotherapy: a single-arm, multicentre, phase 2 trial. Lancet. 2016;387(10031):1909-1920. doi:10.1016/S0140-6736(16)00561-4.
2. Mariathasan S, Turley SJ, Nickles D, et al. TGFβ attenuates tumour response to PD-L1 blockade by contributing to exclusion of T cells. Nature. 2018;554(7693):544-548. doi:10.1038/nature25501.
3. Chen DS, Mellman I. Elements of cancer immunity and the cancer–immune set point. Nature. 2017;541(7637):321-330. doi:10.1038/nature21349.
4. Sharma P, Hu-Lieskovan S, Wargo JA, et al. Primary, adaptive, and acquired resistance to cancer immunotherapy. Cell. 2017;168(4):707-723. doi:10.1016/j.cell.2017.01.017.
5. Subramanian A, Tamayo P, Mootha VK, et al. Gene set enrichment analysis: a knowledge-based approach for interpreting genome-wide expression profiles. Proc Natl Acad Sci U S A. 2005;102(43):15545-15550. doi:10.1073/pnas.0506580102.
6. Hänzelmann S, Castelo R, Guinney J. GSVA: gene set variation analysis for microarray and RNA-seq data. BMC Bioinformatics. 2013;14:7. doi:10.1186/1471-2105-14-7.
7. Barbie DA, Tamayo P, Boehm JS, et al. Systematic RNA interference reveals that oncogenic KRAS-driven cancers require TBK1. Nature. 2009;462(7269):108-112. doi:10.1038/nature08460.
8. Ke G, Meng Q, Finley T, et al. LightGBM: a highly efficient gradient boosting decision tree. In: Advances in Neural Information Processing Systems 30. 2017:3146-3154.
9. Lundberg SM, Lee SI. A unified approach to interpreting model predictions. In: Advances in Neural Information Processing Systems 30. 2017:4765-4774.
10. Johnson WE, Li C, Rabinovic A. Adjusting batch effects in microarray expression data using empirical Bayes methods. Biostatistics. 2007;8(1):118-127. doi:10.1093/biostatistics/kxj037.
11. Wolf FA, Angerer P, Theis FJ. SCANPY: large-scale single-cell gene expression data analysis. Genome Biol. 2018;19(1):15. doi:10.1186/s13059-017-1382-0.
12. Pedregosa F, Varoquaux G, Gramfort A, et al. Scikit-learn: machine learning in Python. J Mach Learn Res. 2011;12:2825-2830.
13. Davidson-Pilon C, Kalderstam J, et al. lifelines: survival analysis in Python. J Open Source Softw. 2021;6(60):2978. doi:10.21105/joss.02978.
14. Hugo W, Zaretsky JM, Sun L, et al. Genomic and transcriptomic features of response to anti-PD-1 therapy in metastatic melanoma. Cell. 2016;165(1):35-44. doi:10.1016/j.cell.2016.02.065.
15. Damrauer JS, Beckabir W, Klomp J, et al. Collaborative study from the Bladder Cancer Advocacy Network for the genomic analysis of metastatic urothelial cancer. Nat Commun. 2022;13(1):6658. doi:10.1038/s41467-022-33980-9.
16. Wu Y, Li G, Jiang L, et al. A recurrent cancer-associated fibroblast/TGF-β/endothelial barrier direction is associated with immune exclusion and checkpoint resistance in bladder cancer: a public multi-cohort transcriptomic study. PLoS One. 2026;21(9):e0358043. doi:10.1371/journal.pone.0358043.
17. Cheng S, Li Z, Gao R, et al. A pan-cancer single-cell transcriptional atlas of tumor-infiltrating myeloid cells. Cell. 2021;184(3):792-809.e23. doi:10.1016/j.cell.2021.01.010.
18. Kamoun A, de Reynies A, Allory Y, et al. A consensus molecular classification of muscle-invasive bladder cancer. Eur Urol. 2020;77(4):420-433. doi:10.1016/j.eururo.2019.09.006.
19. Xu H, Usuyama N, Bagga J, et al. A whole-slide foundation model for digital pathology from real-world data. Nature. 2024;630(8015):181-188. doi:10.1038/s41586-024-07441-w.
20. Campanella G, Chen S, Singh M, et al. A clinical benchmark of public self-supervised pathology foundation models. Nat Commun. 2025;16(1):3640. doi:10.1038/s41467-025-58796-1.
21. Barrett T, Wilhite SE, Ledoux P, et al. NCBI GEO: archive for functional genomics data sets—update. Nucleic Acids Res. 2013;41(D1):D991-D995. doi:10.1093/nar/gks1193.
22. Benjamini Y, Hochberg Y. Controlling the false discovery rate: a practical and powerful approach to multiple testing. J R Stat Soc Ser B. 1995;57(1):289-300. doi:10.1111/j.2517-6161.1995.tb02031.x.
23. Cancer Genome Atlas Research Network. Comprehensive molecular characterization of urothelial bladder carcinoma. Nature. 2014;507(7492):315-322. doi:10.1038/nature12965.
24. Auslander N, Zhang G, Lee J, et al. Robust prediction of response to immune checkpoint blockade therapy in metastatic melanoma. Nat Med. 2018;24(10):1545-1549. doi:10.1038/s41591-018-0157-9.
25. Jiang P, Gu S, Pan D, et al. Signatures of T cell dysfunction and exclusion predict cancer immunotherapy response. Nat Med. 2018;24(10):1550-1558. doi:10.1038/s41591-018-0136-1.
26. DeLong ER, DeLong DM, Clarke-Pearson DL. Comparing the areas under two or more correlated receiver operating characteristic curves: a nonparametric approach. Biometrics. 1988;44(3):837-845. doi:10.2307/2531595.
27. Pencina MJ, D'Agostino RB Sr, D'Agostino RB Jr, Vasan RS. Evaluating the added predictive ability of a new marker: from area under the ROC curve to reclassification and beyond. Stat Med. 2008;27(2):157-172. doi:10.1002/sim.2929.
28. Lai H, Cheng X, Liu Q, et al. Single-cell RNA sequencing reveals the epithelial cell heterogeneity and invasive subpopulation in human bladder cancer. Int J Cancer. 2021;149(12):2099-2115. doi:10.1002/ijc.33794.
29. Gouin KH, Ing N, Plummer JT, et al. An N-Cadherin 2 expressing epithelial cell subpopulation predicts response to surgery, chemotherapy and immunotherapy in bladder cancer. Nat Commun. 2021;12(1):4906. doi:10.1038/s41467-021-25103-7.
30. Sjödahl G, Lauss M, Lövgren K, et al. A molecular taxonomy for urothelial carcinoma. Clin Cancer Res. 2012;18(12):3377-3386. doi:10.1158/1078-0432.CCR-12-0077-T.
31. Grande E, Sibai M, Grases D, et al. Spatial architecture contributes to failure of bulk biomarker-guided neoadjuvant immunotherapy selection in bladder cancer: the DUTRENEO study. Cell Rep Med. 2026;7(7):102878. doi:10.1016/j.xcrm.2026.102878.
32. Ding T, Wagner SJ, Song AH, et al. A multimodal whole-slide foundation model for pathology. Nat Med. 2025;31(11):3749-3761. doi:10.1038/s41591-025-03982-3.
33. Wang X, Zhao J, Marostica E, et al. A pathology foundation model for cancer diagnosis and prognosis prediction. Nature. 2024;634(8035):970-978. doi:10.1038/s41586-024-07894-z.
34. Thakur S, Kachole S, Bakas S. TRACE: tissue and report atlas of computational embeddings. Mach Learn Biomed Imaging. 2026;2026:792-812. doi:10.59275/j.melba.2026-c671.

## Supplementary Material

The following figures and tables were moved to the supplementary material due to main-text space limits:

**Supplementary Figures**
- SF1 Feature ablation: OOF AUC comparison of modality combinations (feature_ablation_oof.png)
- SF2 Statistical tests of modality increment: ΔAUC (DeLong), continuous NRI and IDI (delong_nri_idi.png)
- SF3 Training-set probability calibration curve (A) and calibration/DCA quantitative metrics (B) (sf3_calibration_combined.png)
- SF4 External validation AUC comparison bar chart (with 95% CI) (external_combat_auc_bars.png)
- SF5 Kaplan–Meier curves of TCGA-BLCA stratified by high/low resistance program score (km_tcga_resistance.png)
- SF6 Box plots of resistance program score distribution across cohorts (resistance_score_cohort_boxplot.png)
- SF7 Spearman correlation between morphological principal components and transcriptomic resistance program score (cross_modal_correlation_bar.png)
- SF8 Subgroup analysis AUC forest plot (subgroup_auc_forest.png)
- SF9 SHAP feature-importance beeswarm plot (A) and mean absolute importance bar plot (B) (sf9_shap_combined.png)

**Supplementary Tables**
- ST1 Cross-modal association between morphological principal components and resistance program score (top 5) (cross_modal_correlation.csv)
- ST2 Cell-type localization of single-cell programs (fold enrichment, 500 permutations) (scrna_enrichment_nulltest.csv)
- ST3 Differences in spatial programs between barrier-high vs barrier-low (descriptive) (spatial_barrier_specificity_nulltest.csv)
- ST4 Training-set OOF subgroup analysis (subgroup_all_extended.csv)

The source files of all supplementary figures and tables are located in results/figures/ and results/metrics/, and will be packaged as separate supplementary-material files at submission.
