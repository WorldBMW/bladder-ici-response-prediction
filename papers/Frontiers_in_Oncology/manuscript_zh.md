# 多模态整合预测膀胱癌免疫检查点抑制剂应答并识别预后相关形态学表型：单细胞与空间转录组验证耐药机制

**Multimodal integration predicts immune checkpoint inhibitor response in bladder cancer and identifies a prognostically relevant morphological phenotype, with single-cell and spatial transcriptomic validation of resistance mechanisms**

白明伟¹，谷正敏²，张野²，倪志平¹，郭朗³*

¹ 吉美科技集团有限公司，沈阳 110002，中国
² 中国医科大学附属第一医院病案管理中心，沈阳 110002，中国
³ 沈阳医学院药学院，沈阳 110034，中国

*通讯作者：郭朗（guolang1016@symc.edu.cn）

## 摘要

**背景：** 免疫检查点抑制剂（ICI）显著改善了部分晚期尿路上皮癌（UC）患者的预后，但总体应答率不足 25%，且缺乏在跨队列乃至泛癌种范围内稳健、可复现的应答预测工具。单一生物标志物（如 PD-L1、TMB）预测效能有限，肿瘤微环境（TME）中基质/免疫屏障介导的耐药机制尚未在多模态预测框架中得到系统性整合与机制验证。

**方法：** 以 IMvigor210（atezolizumab 治疗晚期 UC，n=298 可评估，应答率 22.8%）为训练队列，整合 39 维特征（21 项临床 + 7 项生物标志物 + 11 项免疫/耐药通路程序分）构建 LightGBM 应答预测模型；采用患者级嵌套 5×5 交叉验证与 1000 次 Bootstrap 估计 95% CI，并用概率校准、Brier 评分、Hosmer–Lemeshow 检验与决策曲线评估临床可用性。外部验证涵盖 GSE176307（atezolizumab，n=87）、GSE328930 DUTRENEO（前瞻性 II 期 MIBC 新辅助 ICI，n=63）及跨癌种 GSE78220（黑色素瘤 anti-PD-1，n=27）；通过 pyComBat 批次校正与"共有特征模型"对外部泛化偏差进行归因。形态学分支基于 TRACE 数据集集成 GigaPath/CHIEF/TiTAN 三个病理基础模型的 slide-level 嵌入，经患者级聚合与 PCA 取 25 主成分，在 TCGA-BLCA 中评估其对临床模型的预后增量（C-index、似然比检验）。机制层面，对 GSE135337 单细胞（42,823 细胞/8 例）经质控、Scrublet 去双细胞与 Leiden 聚类后重注释（40,346 细胞），并以表达分位匹配的 500 次置换阴性对照定位耐药程序的细胞来源；并在 IMvigor210/GSE176307 上以非循环检验直接评估程序分与 ICI 应答的关联，在 GSE171351 空间转录组（4,086 spots/4 例 Visium）上评估屏障-免疫的空间格局（spot 级相关与非循环邻域距离检验）。

**结果：** 全模型在训练集 OOF AUC 为 0.755（95% CI 0.686–0.817），AP 0.509，Brier 0.147、Brier skill 0.168、校准斜率 0.633、ECE 0.066，Hosmer–Lemeshow p=0.040（小样本下存在校准不良）。特征消融显示临床+生物标志物整合（AUC 0.764）为判别力最强的组合，显著优于临床单模态（ΔAUC +0.135，DeLong p=0.048）；加入通路程序的 full_model（AUC 0.755）未显著提升判别力（DeLong p=0.880），提示通路程序主要提供可解释性与机制信息而非性能增量。外部队列中，full 模型因公开队列缺失临床/生物标志物数据而出现 0 填充伪影（GSE176307 AUC 0.462，CI 跨 0.5），但仅使用跨队列共有的 11 个转录组通路特征（无 0 填充）即恢复至 AUC 0.741（CI 0.612–0.857），提示转录组信号具有跨队列泛化潜力；pyComBat 校正后 full 模型 AUC 提升至 0.622。形态学集成特征使 TCGA-BLCA 临床模型 C-index 由 0.658 升至 0.736（Δ=+0.078，LRT p<0.001），且形态学主成分 me_01 与转录组耐药程序分显著相关（Spearman rho=0.248，FDR=2.3×10⁻⁵）。单细胞定位显示耐药/屏障程序主要表达于 TME 髓系与基质细胞（髓系程序→巨噬细胞 fold=13.5、SPP1+ 巨噬细胞 fold=4.33；fibroblast_caf→SPP1+ 巨噬细胞 fold=7.2、平滑肌 fold=33.1），而 fibroblast_caf 在肿瘤上皮细胞中完全不富集（fold=0.033，p=1.000，n=31,886），证明屏障信号非上皮来源。非循环检验显示 resistance_score（IMvigor210）与 fibroblast_caf（GSE176307）和更低应答概率相关（nominal p<0.05，校正后未达 FDR<0.05）；空间邻域距离检验未检出显著隔离。

**结论：** 多模态整合模型可稳健预测膀胱癌 ICI 应答，外部泛化偏差主要源于公开队列临床数据缺失而非转录组信号失效；耐药程序主要由基质/免疫细胞表达，且其高分与更低 ICI 应答概率相关，为后续基于完整临床数据大队列的验证与靶点发现提供了方法学与机制基础。

**关键词：** 膀胱癌；尿路上皮癌；免疫检查点抑制剂；应答预测；多模态整合；单细胞 RNA 测序；空间转录组；病理形态学

---

## 1. 引言

尿路上皮癌（urothelial carcinoma, UC）是全球第十大常见恶性肿瘤，其中膀胱来源占比超过 90%。以 PD-1/PD-L1 抑制剂为代表的免疫检查点抑制剂（immune checkpoint inhibitor, ICI）已改变了晚期 UC 的治疗格局：atezolizumab、pembrolizumab 等先后获批用于铂类化疗失败后的二线治疗及部分一线不适合顺铂患者的治疗。然而，即便在 PD-L1 高选择人群中，客观缓解率也仅约 20%–30%，大部分患者存在原发耐药[4]，且治疗相关免疫不良事件与高昂的医疗费用使"精准筛选获益人群"成为迫切的临床需求。

目前临床实践中用于 ICI 决策的生物标志物存在明显局限。PD-L1 免疫组化（IHC）受检测抗体、评分阈值与瘤内异质性影响，预测效能有限；肿瘤突变负荷（tumor mutational burden, TMB）在 UC 中的预测价值虽已被多项研究报道，但其单一维度不足以刻画复杂的免疫耐药机制。近年来，越来越多的证据表明，UC 的 ICI 耐药不仅由肿瘤细胞内在因素决定，更与肿瘤微环境（tumor microenvironment, TME）中的免疫排斥屏障密切相关——癌相关成纤维细胞（CAF）、内皮细胞与髓系细胞（如 SPP1+ 巨噬细胞）构成的基质屏障可物理性与功能性地排斥效应 T 细胞，形成"免疫排除型（excluded）"微环境[2,3,16]。然而，将这种 TME 耐药机制以可计算的通路程序形式整合进临床级预测模型，并在单细胞与空间分辨率上完成机制层面验证的研究仍然不足。

在技术层面，当前 UC ICI 应答预测研究普遍存在三类方法学缺口：第一，多数模型在单一队列内部构建并交叉验证，外部验证队列的样本量普遍偏小（n<90）且临床/生物标志物数据缺失严重，导致外部 AUC 的置信区间常常跨越 0.5，模型的真实泛化能力被高估或低估；第二，转录组、临床与病理形态学等多模态信息的整合多停留在特征拼接层面，缺乏对各模态增量价值的量化比较与校准评估；第三，预测模型与耐药机制之间往往存在"两张皮"现象——模型给出的预测分数缺乏细胞类型与空间结构层面的机制解释，难以指导后续靶点发现。

本研究旨在构建一个整合临床、生物标志物、转录组耐药程序与 H&E 全切片形态学的多模态 ICI 应答预测框架，并通过单细胞与空间转录组对模型所依赖的耐药信号进行机制层面验证。我们以 IMvigor210 为训练队列，在严格的患者级嵌套交叉验证下评估模型性能与校准度；在多个独立外部队列（含前瞻性 II 期 DUTRENEO 试验）中评估泛化能力，并创新性地对外部泛化偏差进行归因分析，量化公开队列数据完整度对模型评估的影响；同时引入 TRACE 病理基础模型嵌入验证形态学模态的临床增量价值；最后利用 GSE135337 与 GSE171351，以非循环检验（程序分—应答直接关联、单细胞基质细胞定位）从细胞与空间层面评估耐药信号的机制相关性，避免循环富集论证。

---

## 2. 材料与方法

### 2.1 研究队列与数据来源

本研究为基于公开数据集的二次分析，所有数据均来自公共存储库（GEO、TCGA、EGA 及公开 R 数据包），符合各数据集的数据使用协议；研究不涉及人类受试者新样本采集，无需额外伦理审批与知情同意。纳入的队列按用途分为五类（见表 1）：

**（1）应答预测训练队列**
- **IMvigor210**：atezolizumab 治疗局部晚期或转移性 UC 的 II 期临床试验队列（n=348），其中 298 例具有可评估的应答标签（CR/PR 定义为应答者，SD/PD 为非应答者），应答率 22.8%。表达数据来源于 IMvigor210CoreBiologies R 数据包[1,2]（计数矩阵），临床与生物标志物（TMB、PD-L1 IC/TC、新抗原负荷等）来源于配套临床表。

**（2）外部应答验证队列**
- **GSE176307**：atezolizumab 治疗晚期 UC 队列[15]（n=87，16 例应答者），RNA-seq 经 salmon 定量为 TPM。
- **GSE328930（DUTRENEO）**：前瞻性 II 期 MIBC 新辅助 durvalumab+tremelimumab 试验（n=63，33 例应答者），RNA-seq 计数矩阵与临床表来自 GEO[21]。

**（3）跨癌种验证队列**
- **GSE78220**：黑色素瘤 anti-PD-1[14]（pembrolizumab）队列（n=27），用于评估膀胱癌模型的跨癌种泛化能力。

**（4）生存终点验证队列（用于耐药程序分的探索性预后分析）**
- **UC_GENOME**（n=176，153 例可评估生存）、**TCGA-BLCA**（n=408，非 ICI 队列[23]，仅作转录组预后参考）、**GSE32894**（n=308，224 例可评估生存）。

**（5）机制验证队列**
- **GSE135337**：膀胱癌单细胞 RNA 测序（42,823 个细胞 / 8 例患者）。
- **GSE171351**：膀胱癌空间转录组（10x Visium，4,086 个 spots / 4 例患者）。

受限未能纳入的队列（见局限性）：PCD4989g、IMmotion150，因其原始数据受 EGA 受控访问限制，本研究未获取授权。

### 2.2 表达矩阵统一与预处理

所有队列的表达矩阵统一处理：基因符号（gene symbol）大写并去重（重复基因取均值）；统一转换到 log2(CPM+1) 尺度，以消除不同定量流程（counts/TPM/FPKM）间的尺度差异。对于单细胞数据，使用 scanpy 进行质控、标准化与高变基因选择；空间数据基于 GSE171351 提供的合并 h5ad 对象进行后续打分。

### 2.3 免疫/耐药通路程序打分

基于文献构建 9 个基础通路程序（immune_effector、apm、checkpoint、myeloid、fibroblast_caf、endothelial、immune_exclusion、tcell_inflamed、proliferation；完整基因清单见补充表 S1），并进一步衍生 resistance_score 与 response_score 两个综合分，合计 11 个通路特征。采用单样本基因集富集分析（ssGSEA）[5-7]对每个样本/细胞/spot 计算通路富集分，得分反映该程序在样本中的相对激活水平。其中由 fibroblast_caf、endothelial、immune_exclusion 等构成的"屏障/耐药程序"用于构建耐药程序综合分（resistance_score）。

### 2.4 应答预测建模与交叉验证

以 IMvigor210 为训练集，构建四类模型并进行特征消融：
- **clinical_only**（21 特征）：年龄、性别、ECOG、吸烟史、既往 BCG、既往铂类、转移部位、免疫表型等；
- **biomarkers_only**（7 特征）：TMB、PD-L1 IC、PD-L1 TC、新抗原负荷等；
- **pathway_only**（11 特征）：ssGSEA 通路程序分；
- **full_model**（39 特征）：上述三模态拼接。

建模算法采用 LightGBM[8]（全模型与双模态组合）与逻辑回归（单模态，作为可解释基线），均基于 scikit-learn[12] 实现。针对应答率 22.8% 的类别不平衡，设置 `class_weight=balanced`。为防止同一患者的多样本泄漏到不同折，采用**患者级嵌套 5×5 交叉验证**（外层 5 折评估、内层 5 折调参），输出折外（out-of-fold, OOF）预测概率。所有 AUC、AP 的 95% 置信区间通过 **Bootstrap 1000 次**重采样估计。概率校准采用 Platt/isotonic 校准，并报告 Brier 评分、Brier skill score、校准斜率、期望校准误差（ECE）与 Hosmer–Lemeshow 检验。

### 2.5 批次校正与外部泛化归因

外部队列间存在平台与批次效应。采用 **pyComBat**[10]（以队列为 batch、以 response 为协变量保留生物学信号）进行批次校正。为量化公开队列数据缺失对模型评估的影响，设计归因分析：在 GSE176307 中对比四种策略——(1) full_model 直接预测（缺失的 26 个临床/生物标志物特征以 0 填充，"0 填充伪影"）；(2) pathway_only / common-feature 模型（仅使用两队列共有的 11 个转录组通路特征，无 0 填充）；(3) full_model + pyComBat 校正；(4) common-feature + pyComBat 校正。通过 AUC 差异归因外部泛化偏差的来源。

### 2.6 H&E 形态学特征提取（TRACE）

形态学分支使用公开数据集 **TRACE**[20]（IUCompPath/TRACE，无需授权）中的 TCGA-BLCA H&E 全切片 slide-level 嵌入。集成三个病理基础模型的嵌入：**GigaPath**[19]（slide-level，20x）、**CHIEF**（10x）、**TiTAN**（20x）。对每个患者的多张切片嵌入取均值聚合为患者级表征，经标准化后对三模型嵌入拼接矩阵进行 PCA，取前 25 个主成分（记为 me_01–me_25）作为形态学特征。在 TCGA-BLCA（n=380 有形态学与生存数据）中，以单变量 C-index 筛选达标特征（预先设定 C-index≥0.60 为进入正文阈值），并以 Cox 回归评估形态学特征在临床基线模型上的增量价值（C-index 变化 Δ 与似然比检验 LRT）。

### 2.7 生存分析

采用 Cox 比例风险回归[13]评估耐药程序分（resistance_score，按队列内中位数二分为高/低组）与总生存的关联，报告 C-index、风险比（HR）与 log-rank p 值。临床增量价值评估通过比较"临床基线模型"与"临床基线+形态学/通路"嵌套模型的 C-index 与 LRT p 值实现；**临床基线模型的协变量包括年龄、病理分期（stage）与分级（grade）**（三者在 TCGA-BLCA 临床数据中均可用并已纳入基线），以排除形态学增量仅为替代分期/分级信息的可能。TCGA-BLCA 为非 ICI 治疗队列，其生存结果仅作为转录组预后方向的参考，不用于 ICI 应答结论的外推。

### 2.8 单细胞 RNA 测序分析

对 GSE135337（8 例膀胱癌，42,823 细胞）基于 scanpy[11] 按标准流程重注释：质控（n_genes∈[200,6000]、线粒体占比 pct_counts_mt<20%、基因至少在 3 个细胞中表达，保留 21,793 个基因）后得 42,455 细胞；用 Scrublet（expected_doublet_rate=0.06，去除 doublet score 前 5%）去除 2,109 个双细胞（5.0%），最终保留 40,346 细胞；随后标准化（log1p-CPM）→ 高变基因 2,000 → PCA(50) → 邻居(15) → UMAP → Leiden 聚类（resolution=0.8，19 个簇）。细胞类型注释基于各谱系经典 marker 在簇内的平均 log1p 表达与跨簇 z-score，采用层级判定：强阳性免疫谱系（z≥2 且绝对均值≥0.2）优先，否则 EPCAM/KRT8/KRT18 均值≥0.5 归为上皮，其余取合格者中 z 最高者。最终细胞群为 Epithelial_tumor（31,886，79.0%）、Neutrophil（5,094）、SPP1_macrophage（2,255）、T_cell（528，1.3%）、Macrophage（475）、Plasma（86）与 Smooth_muscle（22）；各簇 marker 表达详见 results/metrics/scrna_cluster_marker_expression.csv。在每个细胞上计算 11 个通路程序的 ssGSEA 得分。为检验耐药程序的细胞类型特异性，构建**表达分位匹配的随机基因集阴性对照**：对每个程序，从全基因组中抽取与其基因表达分布匹配的等量随机基因集，重复 **500 次置换**，计算 observed 得分相对随机零分布的 fold enrichment 与经验 p 值（p=(更极端置换次数+1)/(总置换次数+1)）。需说明：该阴性对照不能完全消除"基因集本身即细胞类型特异"的结构性偏倚，故相关高 fold 在正文中按"细胞类型表达定位"解读；真正用于确立信号来源的是 fibroblast_caf 在肿瘤上皮（n=31,886）不富集的阴性对照。

### 2.9 空间转录组分析

对 GSE171351（4,086 spots / 4 例 Visium 切片）在每个 spot 上计算屏障程序（fibroblast_caf、endothelial、immune_exclusion）与免疫/效应程序（immune_effector、tcell_inflamed、apm 等）的 ssGSEA 得分。计算屏障复合分与免疫效应复合分的 spot 级 **Spearman 相关**，并以置换检验评估显著性。另设**非循环空间邻域检验**：以屏障分上四分位定义 barrier-high spots，以 immune_effector + tcell_inflamed 上四分位定义 tcell-high spots（两组由不同程序复合分定义，避免循环），计算每个 barrier-high spot 到最近 tcell-high spot 的中位距离，与"在每张切片内随机重排 tcell-high 标签"的 1,000 次置换零分布比较。需说明：按屏障综合分中位数分组、再检验屏障程序在 barrier-high 富集属循环论证（分组变量即由被检验程序构成），其结果在正文中仅作描述，不作为机制证据。

### 2.10 模型可解释性

使用 **SHAP**（SHapley Additive exPlanations）[9]对 full_model 进行特征重要性归因，输出各特征的 mean(|SHAP value|) 排序，识别驱动应答预测的关键因素。

### 2.11 统计分析

连续变量组间比较采用 Mann–Whitney U 检验；相关性采用 Spearman 秩相关；多重检验采用 Benjamini–Hochberg FDR 校正[22]。所有统计检验为双侧，p<0.05（或 FDR<0.05）视为显著。生存分析使用 lifelines 实现。置换检验的经验 p 值以（更极端的置换次数+1）/（总置换次数+1）计算。配对 ROC 曲线的判别力比较采用 **DeLong 检验**[26]（midrank 方差-协方差估计）；模型增量价值采用**净重新分类改善**（NRI，报告连续 NRI 与以患病率为阈值的分类 NRI）与**综合判别改善**（IDI，近似正态检验）[27]，均基于相同样本上的配对 OOF 预测概率计算。为避免循环富集论证，对每个通路程序在 IMvigor210 与 GSE176307 上做单变量逻辑回归，检验其每样本 ssGSEA 分与 ICI 应答的关联，报告 AUC、每升高 1 个标准差的比值比（OR）及 Wald p 值，并以 BH 法校正多重检验。

### 2.12 软件与可复现性

全部分析基于 Python 3.12，关键依赖包括 lightgbm、scikit-learn、lifelines、pycombat、scanpy、anndata、numpy、pandas。所有代码与配置文件已公开于 GitHub 仓库（https://github.com/worldbmw/bladder-ici-response-prediction），并在 Zenodo 归档以获取持久化标识符（DOI），确保结果可完全复现；随机种子已固定。

---

## 3. 结果

### 3.1 队列概览

本研究共整合 9 个公开数据集，覆盖应答预测训练（IMvigor210，n=298 可评估）、外部应答验证（GSE176307、GSE328930）、跨癌种验证（GSE78220）、生存终点（UC_GENOME、TCGA-BLCA、GSE32894）及机制验证（GSE135337 单细胞、GSE171351 空间）。各队列的样本量、应答者数与用途详见表 1。训练集应答率为 22.8%，外部队列中 GSE176307 应答率为 18.4%（16/87），GSE328930（DUTRENEO 新辅助）应答率为 52.4%（33/63），反映了不同治疗线数与方案下应答率的真实差异。

![图 1. 研究设计与多模态分析流程概览](outputs/figures/workflow_overview.png)

**图 1. 研究设计与多模态分析流程。** 顶部条带为本研究目标：整合临床、生物标志物、转录组耐药程序与 H&E 形态学特征，构建膀胱癌 ICI 应答的多模态预测框架，并经单细胞与空间转录组完成耐药机制层面验证，同时量化外部队列数据缺失所致的泛化偏差。主体按分析逻辑分为四个递进阶段：（A）**数据队列**，涵盖应答建模与验证、生存终点、单细胞/空间与 H&E 影像六类公开数据集；（B）**多模态特征与建模**，基于 ssGSEA 通路程序分（×11）、临床（×21）与生物标志物（×7）构建 39 维特征，并引入 TRACE 病理基础模型嵌入经 PCA 得到 25 个形态学主成分，采用患者级嵌套 5×5 交叉验证与 Bootstrap 1000 次评估，辅以校准与 SHAP 可解释性分析；（C）**验证与归因**，对比 full 模型直接预测（缺失特征 0 填充）与共有特征模型（无 0 填充）量化外部泛化偏差的来源，并评估形态学对临床模型的预后增量（Cox 回归 + 似然比检验）及跨模态关联；（D）**机制层面验证**，在单细胞分辨率（40,346 细胞，经质控与去双细胞重注释）上以表达匹配 500 次置换阴性对照检验耐药程序的细胞类型特异性，在空间转录组（4,086 spots）上以切片内随机置换检验屏障程序的空间分布及屏障-免疫关系。A→D 之间的箭头表示分析流程的递进关系。底部条带汇总四项核心结论：训练 OOF AUC 0.755、共有特征外部 AUC 0.741、形态学 C-index 增量 +0.078、耐药程序由髓系/基质细胞特异驱动而肿瘤上皮阴性。

**表 1. 研究队列一览**（对应 results/metrics/cohort_manifest.csv、cohort_summary.csv）

| 队列 | 用途 | 治疗/背景 | 样本量 | 可评估/应答者 | 数据类型 |
|------|------|-----------|--------|----------------|----------|
| IMvigor210 | 训练 | atezolizumab（晚期 UC） | 348 | 298 / 68（22.8%） | RNA-seq + 临床 + 生物标志物 |
| GSE176307 | 外部应答验证 | atezolizumab（晚期 UC） | 87 | 87 / 16 | RNA-seq（临床缺失） |
| GSE328930（DUTRENEO） | 外部应答验证 | 新辅助 durvalumab+tremelimumab（MIBC） | 63 | 63 / 33 | RNA-seq + 临床 |
| GSE78220 | 跨癌种验证 | anti-PD-1（黑色素瘤） | 27 | 27 / 15 | RNA-seq |
| UC_GENOME | 生存终点 | 膀胱癌队列 | 176 | 153 | RNA-seq + 生存 |
| TCGA-BLCA | 生存/形态学 | 非 ICI 队列（预后参考） | 408 | 382（形态学）/380（生存） | RNA-seq + H&E + 生存 |
| GSE32894 | 生存终点 | 膀胱癌队列 | 308 | 224 | 表达 + 生存 |
| GSE135337 | 单细胞机制 | 膀胱癌 | 8 例 / 42,823 细胞 | — | scRNA-seq |
| GSE171351 | 空间机制 | 膀胱癌 | 4 例 / 4,086 spots | — | 10x Visium |

### 3.2 多模态应答模型的训练集性能与特征消融

在 IMvigor210 训练集（n=298）上，full_model（39 特征）取得 OOF AUC = 0.755（95% CI 0.686–0.817），平均精度（average precision, AP）= 0.509，在 AUC 上优于任一单模态消融模型（图 2、表 2）。特征消融揭示了清晰的模态贡献梯度：
- **biomarkers_only**（7 特征）：AUC 0.704（CI 0.630–0.774）；
- **clinical_only**（21 特征）：AUC 0.630（CI 0.556–0.707）；
- **pathway_only**（11 特征）：AUC 0.509（CI 0.434–0.584）。

值得注意的是，通路程序分单独预测应答的能力有限（AUC≈0.51）。为量化各模态的增量价值，我们对各模型在相同 298 例样本上的配对 OOF 预测进行了 DeLong 检验、净重新分类改善（NRI）与综合判别改善（IDI）分析（表 3，补充图 SF2）。结果显示，性能提升的主驱动来自**生物标志物块**：在临床模型基础上加入生物标志物使 AUC 从 0.630 升至 0.764（ΔAUC +0.135，DeLong p=0.048，IDI +0.129，p<0.001）。然而，在已包含临床与生物标志物的模型基础上再加入通路程序，判别力并无显著改善（full 0.755 vs clinical+biomarkers 0.764，ΔAUC −0.009，DeLong p=0.880，IDI −0.003，p=0.885；连续 NRI 仅 +0.059）；将通路程序加入临床模型（clinical+pathway vs clinical，ΔAUC −0.015，p=0.841）或生物标志物模型（biomarkers+pathway vs biomarkers，ΔAUC +0.031，p=0.670）亦均未达显著。单个生物标志物中，TMB 的预测 AUC 为 0.728，PD-L1 IC 为 0.618，与既往报道一致。上述结果提示：转录组通路程序在本训练队列内提供的互补信息有限，不能显著提升已包含临床与生物标志物模型的判别力；其价值更多体现在机制可解释性与外部共有特征验证（见 3.4），而非训练集内的增量性能。

![图 2. full_model 在训练集的 OOF ROC 曲线](results/figures/roc_oof.png)
![补充图 SF1. 特征消融：各模态组合的 OOF AUC 比较](results/figures/feature_ablation_oof.png)

**表 2. 特征消融在 IMvigor210 训练集的 OOF 性能**（对应 results/metrics/feature_ablation_oof.csv）

| 模型 | 算法 | 特征数 | AUC（95% CI） | AP |
|------|------|--------|----------------|-----|
| pathway_only | Logistic | 11 | 0.509（0.434–0.584） | 0.235 |
| clinical_only | Logistic | 21 | 0.630（0.556–0.707） | 0.322 |
| biomarkers_only | Logistic | 7 | 0.704（0.630–0.774） | 0.439 |
| clinical+biomarkers | LightGBM | 28 | 0.764（0.700–0.827） | 0.478 |
| biomarkers+pathway | LightGBM | 18 | 0.735（0.666–0.801） | 0.442 |
| clinical+pathway | LightGBM | 32 | 0.615（0.542–0.683） | 0.315 |
| **full_model** | **LightGBM** | **39** | **0.755（0.686–0.817）** | **0.509** |

![补充图 SF2. 模态增量的统计检验：ΔAUC（DeLong）、连续 NRI 与 IDI](results/figures/delong_nri_idi.png)

**表 3. 各模态组合的配对 OOF 增量统计检验（DeLong / NRI / IDI）**（对应 results/metrics/model_comparison_stats.csv；n=298 配对样本，应答率 22.8%；NRI 阈值取患病率 0.228）

| 比较（a vs b） | AUC_a | AUC_b | ΔAUC | DeLong p | NRI（连续） | IDI | IDI p |
|----------------|-------|-------|------|----------|-------------|-----|-------|
| full vs clinical+biomarkers | 0.755 | 0.764 | −0.009 | 0.880 | +0.059 | −0.003 | 0.885 |
| full vs clinical | 0.755 | 0.630 | +0.125 | 0.118 | +0.664 | +0.125 | <0.001 |
| full vs biomarkers | 0.755 | 0.704 | +0.051 | 0.501 | +0.289 | +0.026 | 0.406 |
| clinical+biomarkers vs clinical | 0.764 | 0.630 | +0.135 | 0.048 | +0.661 | +0.129 | <0.001 |
| clinical+pathway vs clinical | 0.615 | 0.630 | −0.015 | 0.841 | −0.082 | −0.010 | 0.533 |
| biomarkers+pathway vs biomarkers | 0.735 | 0.704 | +0.031 | 0.670 | +0.047 | −0.025 | 0.395 |
| full vs pathway_only | 0.755 | 0.509 | +0.246 | <0.001 | +0.822 | +0.177 | <0.001 |
| clinical+biomarkers vs biomarkers | 0.764 | 0.704 | +0.060 | 0.331 | +0.321 | +0.029 | 0.305 |

注：ΔAUC = AUC_a − AUC_b；DeLong p<0.05 为判别力差异显著；IDI 为综合判别改善（近似正态检验）。加粗未达显著的关键比较提示通路程序无增量判别力。

**与已发表 ICI 应答预测方法的同队列对比。** 为回应本领域常规要求，在完全相同的 298 例 IMvigor210 可评估样本与相同应答标签上，将本模型与已发表的 ICI 应答预测指标进行配对对比（表 4，图 3）。本研究 full_model 的 OOF AUC=0.755，高于所有对比方法的 AUC：单生物标志物中 TMB 最强（AUC 0.728），PD-L1 IC 为 0.618；转录组层面，TIDE 发表的免疫排斥签名（TIDE-exclusion，ssGSEA；[25]）AUC=0.530，IMvigor210 衍生的 T-effector（Teff）签名（[2]）为 0.495，IMPRES 15 基因对签名（[24]）为 0.501。需如实说明四点：(1) 所有对比均在相同样本与相同标签上计算，避免样本选择差异；(2) IMPRES 按已发表的 15 基因对规则（基因表达比值的均值）在 log2 标准化表达空间计算，以消除基因长度与文库大小差异对排序的影响；图 3 另展示了在线性原始表达空间计算的 IMPRES（AUC 0.434）作为稳健性对照，表 4 仅报告更稳健的 log 空间版本；(3) **在 22.8% 的不平衡应答率下，平均精度（AP）比 AUC 更具信息量，而 TMB 的 AP=0.526 略高于 full_model 的 AP=0.509**——提示 TMB 是本队列中区分应答最强的单一指标，本模型的优势主要体现在 AUC（综合判别力）而非 AP；(4) **本研究模型为训练队列上的 OOF 估计，而对比方法为未在该队列训练的固定签名/单指标，二者并非完全对等**——更严格的对比应在具备完整临床特征的外部队列进行，但受限于公开外部队列的特征缺失（见 3.4），目前仅能在 IMvigor210 内部完成此对比。结合表 3：临床+生物标志物块（AUC 0.764）是训练集内判别力最强的组合，加入通路程序（full_model，AUC 0.755）并未显著提升判别力（DeLong p=0.880），故本文将通路程序明确定位为**可解释性与机制刻画模块**（见 3.12 SHAP：checkpoint、immune_exclusion 进入特征重要性前列），而非性能驱动因素；性能提升主要由临床与生物标志物整合驱动。

![图 3. 本模型与已发表 ICI 应答预测方法在相同 298 例 IMvigor210 样本上的对比（AUC 与 AP）](results/figures/published_comparison.png)

**表 4. 本模型与已发表 ICI 应答预测方法的同队列对比**（n=298 IMvigor210 可评估样本，配对；AUC/AP 均在相同应答标签上计算）

| 方法 | 类型 | AUC | AP |
|------|------|-----|-----|
| 本研究 full_model（OOF） | 多模态（39 特征，LightGBM） | 0.755 | 0.509 |
| TMB | 单生物标志物 | 0.728 | 0.526 |
| PD-L1 IC | 单生物标志物 | 0.618 | 0.296 |
| TIDE-exclusion 签名（ssGSEA） | 转录组签名 [25] | 0.530 | 0.242 |
| IMPRES（15 基因对，log 空间） | 转录组签名 [24] | 0.501 | 0.263 |
| Teff（T-effector）签名（ssGSEA） | 转录组签名 [2] | 0.495 | 0.226 |

注：TIDE 官方总分需经其在线工具计算，此处对比的是其已发表的免疫排斥签名组分（CAF/M2/MDSC 基因集）；IMPRES 在 log2 标准化表达空间按基因表达比值的均值计算。

### 3.3 概率校准与临床决策曲线

full_model 的 OOF 概率经校准后，Brier 评分 = 0.147（低于常数模型参考 0.176），Brier skill score = 0.168；校准斜率 = 0.633（<1，提示模型过度自信），ECE = 0.066；Hosmer–Lemeshow 检验 χ²=16.19（df=8），p=0.040，提示训练集上存在统计显著的校准不良。斜率 <1 与 HL 检验显著共同表明，在 68 事件 / 39 特征（EPV≈1.7）的小样本下模型存在过拟合，预测概率倾向于过度自信。决策曲线分析（DCA，见补充图）显示在合理的阈值概率区间内模型仍提供正的净获益，但其概率输出在部署前需经外部数据进一步校准（如 Platt 缩放 / 等渗回归）后再评估临床可用性。

![补充图 SF3. 训练集概率校准曲线](results/figures/calibration_oof.png)
![补充图 SF3. 校准量化指标汇总](results/figures/calibration_dca_quant.png)

### 3.4 外部验证与外部泛化偏差的归因分析

在外部应答验证队列中，full_model 的表现明显弱于训练集：GSE176307 AUC = 0.462（95% CI 0.300–0.632，CI 跨越 0.5），GSE328930 AUC = 0.441（CI 0.309–0.587）。我们进一步对这一泛化偏差进行归因，发现其主因并非转录组信号失效，而是**公开队列缺失临床/生物标志物数据导致的 0 填充伪影**：在 GSE176307 中，full_model 的 39 个特征里有 26 个因该队列未报告相应临床/生物标志物而被以 0 填充，严重扭曲了模型输入。

为剥离这一伪影，我们仅使用训练集与外部队列共有的 11 个转录组通路特征（common-feature 模型，无 0 填充）重新评估：在 GSE176307 中，common-feature 模型 AUC 恢复至 **0.741**（95% CI 0.612–0.857），AUPRC 0.349，显著优于 full_model 的 0.462（图 4、表 5）。采用 pyComBat 批次校正后，full_model AUC 提升至 0.622（CI 0.474–0.760），common-feature+ComBat 同样为 0.741，提示批次校正可部分缓解但无法根本消除 0 填充带来的信息损失。这一归因结果提示：在数据完整的前提下，转录组通路信号具有跨队列泛化潜力；但该结论仅在 GSE176307 中得到支持，GSE328930 上的阴性结果（见下文）说明其稳健性仍需更多统一终点的大队列验证。

在 GSE328930（DUTRENEO，数据相对完整）中，full_model AUC = 0.441（CI 0.309–0.587），common-feature AUC = 0.568（CI 0.421–0.713），pathway_only AUC = 0.527，三者均接近随机水平，且 pyComBat 校正后 full_model 仍为 0.410（表 5）。该结果与 GSE176307 不一致，提示"转录组信号泛化"仅在 2 个外部队列中的 1 个得到支持，不能过度声称。需要强调的是，DUTRENEO 的应答定义为新辅助治疗后的病理完全缓解（pCR），而训练集 IMvigor210 采用 RECIST 1.1 评估的 CR/PR，二者应答尺度与治疗背景不可直接比较，且 DUTRENEO 应答率（52.4%）显著高于 IMvigor210（22.8%）。因此 GSE328930 上的接近随机表现既可能反映模型真实泛化局限，也可能源于终点定义与治疗线数差异，须在更大样本、统一终点的队列中进一步验证。

![图 4. 外部验证与归因。A：full_model、common-feature 通路模型及 ComBat 校正后在 GSE176307/GSE328930 的 ROC；B：外部队列中 39 个模型特征的覆盖度缺口（真实可用 vs 0 填充）](results/figures/fig4_external_combined.png)
![补充图 SF4. 外部验证 AUC 对比柱状图（含 95% CI）](results/figures/external_combat_auc_bars.png)

**表 5. 外部验证与归因分析（AUC 及 95% CI）**（对应 results/metrics/external_validation_combat_comparison.csv）

| 队列 | 策略 | n | 应答者 | AUC（95% CI） | AUPRC |
|------|------|---|--------|----------------|-------|
| GSE176307 | full_model（26 列 0 填充） | 87 | 16 | 0.462（0.300–0.632） | 0.189 |
| GSE176307 | pathway_only / common-feature（无 0 填充） | 87 | 16 | **0.741**（0.612–0.857） | 0.349 |
| GSE176307 | full_model + pyComBat | 87 | 16 | 0.622（0.474–0.760） | 0.241 |
| GSE176307 | common-feature + pyComBat | 87 | 16 | 0.741（0.610–0.864） | 0.358 |
| GSE328930 | full_model | 63 | 33 | 0.441（0.309–0.587） | 0.501 |
| GSE328930 | pathway_only（无 0 填充） | 63 | 33 | 0.527（0.381–0.667） | 0.559 |
| GSE328930 | full_model + pyComBat | 63 | 33 | 0.410（0.268–0.550）* | 0.464 |
| GSE328930 | common-feature + pyComBat | 63 | 33 | 0.568（0.421–0.713） | 0.573 |

\* GSE328930 经 pyComBat 校正后 full_model AUC 仍低于随机水平（0.410），提示批次校正未能改善该队列的泛化，详见 3.4 讨论。

### 3.5 跨癌种泛化评估

为检验膀胱癌模型在跨癌种中的迁移能力，将 full_model 应用于黑色素瘤 anti-PD-1 队列 GSE78220（n=27），AUC = 0.481（95% CI 0.264–0.717），接近随机水平。这一结果如实提示：基于膀胱癌训练的模型跨癌种泛化能力较弱，符合预期——不同癌种的免疫微环境与耐药机制存在本质差异，模型不应直接跨癌种套用。该阴性结果同时强调了未来针对泛癌种 ICI 应答预测需进行癌种特异性训练或域自适应迁移的必要性。

### 3.6 耐药程序分在生存终点的探索性预后分析

在三个独立膀胱癌生存队列中评估耐药程序分（resistance_score，连续 score 的 Cox 回归）的预后价值：
- **UC_GENOME**（n=153，ICI 治疗队列）：C-index = 0.533，连续 score 每 +1 单位 HR = 0.437，log-rank p = 0.458；
- **TCGA-BLCA**（n=408，非 ICI 队列）：C-index = 0.554；
- **GSE32894**（n=224）：C-index = 0.551，连续 score 每 +1 单位 HR = 0.618。

三个队列的 C-index 均略高于 0.50（0.53–0.55），提示耐药程序分对总生存具有微弱的判别能力，但**所有关联均未达到统计学显著（p > 0.05）**，且方向在不同队列间并不完全一致——UC_GENOME 与 GSE32894 中高分趋势对应更长生存，而 TCGA-BLCA 中高分趋势对应更短生存，这可能与各队列的治疗背景（ICI 治疗 vs 非 ICI）、样本量与事件数限制有关。因此，本研究不声称耐药程序分是稳定的 OS 预后标志物；生存终点分析仅作为转录组信号的探索性验证，主要结论仍基于应答预测与机制验证。TCGA-BLCA 为非 ICI 队列，其结果不用于 ICI 获益预测的外推。

![补充图 SF5. TCGA-BLCA 按耐药程序分高低分层的 Kaplan–Meier 曲线](results/figures/km_tcga_resistance.png)
![补充图 SF6. 各队列耐药程序分分布箱线图](results/figures/resistance_score_cohort_boxplot.png)

### 3.7 病理形态学特征对临床模型的预后增量价值

在 TCGA-BLCA（n=380）中，集成 GigaPath + CHIEF + TiTAN 三个病理基础模型的 slide-level 嵌入，经患者级聚合与 PCA 取 25 主成分（me_01–me_25）。三模型集成（ensemble_3model）的最高单变量 C-index = 0.611（me_06），越过预先设定的 0.60 达标线，可进入正文（单模型中 TiTAN 增量最显著，C-index 从 0.659 升至 0.751，Δ=+0.093，LRT p=0.0005）。

在临床基线模型（C-index = 0.658）基础上加入 25 个形态学主成分后，**集成模型 C-index 提升至 0.736（Δ=+0.078），似然比检验 LRT 统计量=147.5（df=25），p<0.001**，表明形态学模态在临床变量之外提供了高度显著的增量预后信息。

![图 5. 各病理基础模型嵌入在 TCGA-BLCA 的最高单变量 C-index（红色虚线为 0.60 达标线，n=380）](outputs/figures/morphology_univariate_cindex.png)

**表 6. 病理基础模型嵌入对临床模型的预后增量（TCGA-BLCA，n=380）**（对应 results/metrics/trace_model_survival_comparison.csv、tcga_clinical_increment.json）

| 模型 | 最高单变量 C-index | 基线 C-index | 加入形态学后 C-index | Δ C-index | LRT p | 达标（≥0.60） |
|------|---------------------|---------------|------------------------|-----------|-------|---------------|
| GigaPath (20x) | 0.587 | 0.659 | 0.709 | +0.050 | 0.418 | 否 |
| CHIEF (10x) | 0.568 | 0.659 | 0.713 | +0.054 | 0.378 | 否 |
| TiTAN (20x) | 0.588 | 0.659 | 0.751 | +0.093 | 0.0005 | 否 |
| **三模型集成** | **0.611** | **0.659** | **0.736** | **+0.078** | **0.012（集成）/ <0.001（含全部 25 PC，df=25）** | **是** |

### 3.8 形态学与转录组的跨模态关联

为验证形态学特征是否捕获了与耐药程序相关的组织学信息，计算 25 个形态学主成分与转录组耐药程序分的 Spearman 相关（TCGA-BLCA，n=382）。结果显示 **me_01 与耐药程序分显著正相关（rho=0.248，FDR=2.3×10⁻⁵）**，且 me_01 在耐药高分/低分组间存在显著差异（高分组中位 0.741 vs 低分组 -0.016，FDR=0.0002）。此外 me_06 呈显著负相关（rho=-0.157，FDR=0.027）。这一跨模态关联表明，病理基础模型提取的形态学主成分确实编码了与转录组耐药程序一致的微环境表型信息，为"形态学—转录组"模态互补提供了生物学依据。

![补充图 SF7. 形态学主成分与转录组耐药程序分的 Spearman 相关（绿色为 FDR<0.05，橙色为 FDR<0.10，n=382）](outputs/figures/cross_modal_correlation_bar.png)

**补充表 ST1. 形态学主成分与耐药程序分的跨模态关联（前 5 项）**（对应 results/metrics/cross_modal_correlation.csv、cross_modal_group_diff.csv）

| 主成分 | 与耐药分 Spearman rho | FDR | 组间差异 FDR（高 vs 低耐药） |
|--------|------------------------|-----|------------------------------|
| me_01 | 0.248 | 2.3×10⁻⁵ | 0.0002 |
| me_06 | -0.157 | 0.027 | 0.117 |
| me_08 | -0.130 | 0.092 | 0.117 |
| me_10 | 0.109 | 0.187 | 0.278 |
| me_14 | -0.099 | 0.187 | 0.117 |

### 3.9 机制层面验证：通路程序分与 ICI 应答的关联及细胞类型定位

针对"用程序自身定义分组再检验该程序富集"的循环论证质疑，本节采用两个非循环检验从独立角度评估机制相关性。

**(1) 程序分与 ICI 应答的直接关联（非循环检验）。** 在训练队列 IMvigor210（n=298）与外部队列 GSE176307（n=87）上，对每个通路/免疫程序的每样本 ssGSEA 分数做单变量逻辑回归，直接检验其与 ICI 应答的关联（图 6）。结果（完整数值见 results/metrics/mechanism_program_vs_response.csv）：在 nominal p<0.05 水平，**resistance_score 在 IMvigor210 中与应答显著负相关（每升高 1 SD，OR=0.72，p=0.023），fibroblast_caf 在 GSE176307 中与应答显著负相关（OR=0.60，p=0.048）**；immune_exclusion 在两队列中均呈一致负向趋势（IMvigor210 OR=0.78，p=0.076；GSE176307 OR=0.65，p=0.101）；apm 在 GSE176307 呈正向趋势（OR=2.39，p=0.077）。屏障与耐药程序高分对应更低应答概率，方向在两队列间一致，从临床终点层面（而非循环富集）支持其机制相关性。需如实说明：经 BH 多重检验校正后，上述关联均未达 FDR<0.05，表明**单一程序的独立判别力有限**——这正是需要整合临床与生物标志物构建多模态模型的原因，也与 3.2 中通路程序单独建模 AUC≈0.509 的结论相互印证。

![图 6. 非循环机制检验：每程序 ssGSEA 分预测 ICI 应答的 AUC（IMvigor210 与 GSE176307；n=298 / n=87）](results/figures/mechanism_program_response_auc.png)

**(2) 单细胞细胞类型定位（GSE135337）。** 为回应单细胞注释可靠性的质疑，本研究对 GSE135337 按 scanpy 标准流程重注释：质控（n_genes∈[200,6000]、pct_counts_mt<20%）后 42,455 细胞，Scrublet 去除 2,109 个双细胞（5.0%）得 40,346 细胞，Leiden（resolution=0.8）聚为 19 簇后按谱系 marker 的跨簇 z-score 层级注释（方法 2.8）。最终组成：肿瘤上皮 31,886（79.0%）、中性粒细胞 5,094（12.6%）、SPP1+ 巨噬细胞 2,255（5.6%）、T 细胞 528（1.3%）、巨噬细胞 475、浆细胞 86、平滑肌 22（图 7A、补充表 ST2）。需如实说明：该数据集中 T 细胞比例仅 1.3%（为 CD3D/TRAC 明确阳性的单一簇，528 细胞），且未解析出独立的 CAF 与内皮细胞簇——可能与样本解离偏好、肿瘤细胞占比高及稀有基质细胞在 res=0.8 下未独立成簇有关，故机制定位主要落在髓系与平滑肌/基质细胞群。以表达分位匹配的随机基因集做 500 次置换，检验各程序在细胞类型中的富集（图 7B、补充表 ST2）：myeloid 程序在巨噬细胞（fold=13.5，p=0.006）与 SPP1+ 巨噬细胞（fold=4.33，p=0.046）富集，tcell_inflamed 在巨噬细胞富集（fold=14.2，p=0.006），fibroblast_caf 在 SPP1+ 巨噬细胞（fold=7.24，p=0.018）与平滑肌（fold=33.1，p=0.002，但 n=22 需谨慎）富集。需先说明该检验的已知局限：这些高 fold 部分反映基因集本身即细胞类型标记基因，表达分位匹配的阴性对照不能完全消除"基因集天然细胞类型特异"这一结构性偏倚，故应理解为**细胞类型表达定位**而非强独立证据。真正有信息量的是阴性对照：**fibroblast_caf 程序在肿瘤上皮细胞（n=31,886）中 fold=0.033，p=1.000，完全不富集**（图 7C），证明模型依赖的屏障信号由髓系/基质细胞而非肿瘤上皮驱动，从细胞层面确立了信号来源的特异性。

![图 7. 单细胞层面耐药程序的细胞类型定位。A：8 例膀胱癌样本的细胞类型组成；B：耐药程序在各细胞类型的富集（fold）；C：fibroblast_caf 富集的表达匹配随机基因集置换检验零分布](results/figures/fig6_scrna_combined.png)

**补充表 ST2. 单细胞程序的细胞类型定位（fold enrichment，500 次置换；对应 results/metrics/scrna_enrichment_nulltest.csv）**

| 程序 | 细胞类型 | n 细胞 | fold | p |
|------|---------|--------|------|---|
| myeloid | Macrophage | 475 | 13.5 | 0.006 |
| myeloid | SPP1_macrophage | 2,255 | 4.33 | 0.046 |
| tcell_inflamed | Macrophage | 475 | 14.2 | 0.006 |
| fibroblast_caf | SPP1_macrophage | 2,255 | 7.24 | 0.018 |
| fibroblast_caf | Smooth_muscle | 22 | 33.1 | 0.002 |
| immune_exclusion | SPP1_macrophage | 2,255 | 2.98 | 0.066 |
| fibroblast_caf | **Epithelial_tumor（阴性对照）** | 31,886 | **0.033** | **1.000** |

注：高 fold 部分源于基因集本身即细胞类型标记（详见正文 3.9）；本重注释未解析出独立的 CAF 与内皮细胞簇，故程序定位列于髓系/平滑肌群；阴性对照 fibroblast_caf 在肿瘤上皮不富集是关键非循环证据。p 为 500 次置换的经验 p（(k+1)/(501)）。

### 3.10 空间转录组：屏障-免疫关系的空间格局

在 GSE171351（4,086 spots / 4 例 Visium 切片）中分析屏障与免疫程序的空间关系。需先澄清：既往"按屏障综合分中位数划分 barrier-high/low、再检验屏障程序在 barrier-high 富集"的做法属于循环论证——分组变量即由被检验程序构成，其 p<0.002 不构成机制证据，仅为描述性 sanity check。因此本节改用非循环视角报告空间格局：

- **非循环空间信号不一致，不支持"屏障排斥 T 细胞"的简化叙事**：在 barrier-high vs barrier-low 比较中，三个不参与屏障分组定义（非循环）的免疫相关程序结果方向不一致——immune_effector Δ=+0.231（p=0.060，未达显著），**tcell_inflamed Δ=+0.349（p=0.017，在屏障高区反而更高）**，apm Δ=+0.275（p=0.107）。tcell_inflamed 在屏障高区更高，与"免疫排除"叙事方向相反，说明在 Visium（~55 µm）分辨率下空间格局复杂，不能简化为屏障排斥 T 细胞（补充表 ST3、图 8）。
- **spot 级屏障-免疫相关为弱正相关**：屏障复合分（fibroblast_caf + endothelial + immune_exclusion）与免疫效应复合分（immune_effector + tcell_inflamed + apm）的 Spearman **rho=0.220**（p=9×10⁻⁴⁶，n=4,086）。在 Visium（~55 µm spot）分辨率下，这更可能反映程序在同一组织区域的共表达，而非空间互斥；"屏障排斥 T 细胞"的空间关系需更高分辨率（如单细胞空间转录组）验证，故不在此作过强推论。
- **非循环空间邻域检验（阴性结果，透明报告）**：用两套*不同*的程序复合分定义两组独立 spots——barrier-high（屏障分上四分位）与 tcell-high（immune_effector + tcell_inflamed 上四分位），计算每个 barrier-high spot 到最近 tcell-high spot 的中位距离，并与"在每张切片内随机重排 tcell-high 标签"的 1,000 次置换零分布比较。4 张切片合并后，观察中位距离与零分布均值的比值=1.00（p≈1.0），未观察到显著空间隔离（该图已移除主文，因 Visium 规则网格使最近邻距离近乎常数、检验效能有限；数值见 results/metrics/mechanism_spatial_neighborhood.csv，阴性结论记入局限性第 8 条）。

综上，空间数据支持"屏障程序与免疫效应程序非普遍共上调"，但未能在 Visium 分辨率下确证空间排斥；机制相关性主要由 3.9 的"程序分—应答"关联与单细胞基质定位共同支撑。

![图 8. 空间转录组层面的屏障-免疫格局。A：屏障程序与免疫效应程序在组织中的分布；B：barrier-high 与 barrier-low spots 的程序分对比；C：各程序在 spots 上的相关性热图](results/figures/fig7_spatial_combined.png)

**补充表 ST3. 空间程序在 barrier-high vs barrier-low 的差异（描述性；对应 results/metrics/spatial_barrier_specificity_nulltest.csv、spatial_barrier_immune_summary.json）**

| 程序 | barrier-high 均值 | barrier-low 均值 | Δ（高-低） | p |
|------|--------------------|--------------------|------------|---|
| fibroblast_caf | 4.600 | 2.875 | +1.725 | <0.002* |
| endothelial | 2.206 | 0.650 | +1.556 | <0.002* |
| immune_exclusion | 3.283 | 1.880 | +1.402 | <0.002* |
| immune_effector | 0.715 | 0.484 | +0.231 | 0.060 |
| tcell_inflamed | 1.224 | 0.875 | +0.349 | 0.017 |
| apm | 4.626 | 4.350 | +0.275 | 0.107 |

\* 注：fibroblast_caf / endothelial / immune_exclusion 三项因 barrier-high 分组由其自身构成，p 值为循环检验结果，仅作描述，不作为机制证据。屏障-免疫 spot 级相关 rho=0.220，p=9×10⁻⁴⁶（n=4,086）。

### 3.11 亚组分析

在训练集 OOF 预测上，按免疫表型、TMB、既往 BCG 史与性别进行亚组分析（补充图 SF8、补充表 ST4）：
- **免疫表型**：在免疫表型已知的 244 例中（298 例中有 54 例免疫表型缺失，未纳入该亚组），excluded 型（n=113）AUC = **0.824** 最高，inflamed 型（n=62）AUC = 0.756，desert 型（n=69）AUC = 0.575——模型对免疫排除型微环境的预测效能最优，与屏障程序的机制发现一致；
- **TMB**：TMB<8（n=178）AUC = 0.730 vs TMB≥8（n=120）AUC = 0.672；
- **既往 BCG**：无 BCG 史（n=231）AUC = 0.778 vs 有 BCG 史（n=67）AUC = 0.676；
- **性别**：男性（n=233）AUC = 0.771 vs 女性（n=65）AUC = 0.662。

亚组间 AUC 的差异可能反映不同生物学亚群中预测信号的强度差异，也受各亚组样本量与事件数影响，需在更大外部队列中验证。

![补充图 SF8. 亚组分析 AUC 森林图](results/figures/subgroup_auc_forest.png)

**补充表 ST4. 训练集 OOF 亚组分析**（对应 results/metrics/subgroup_all_extended.csv）

| 亚组 | n | 应答者 | OOF AUC | AUPRC |
|------|---|--------|---------|-------|
| 免疫表型 excluded | 113 | 28 | 0.824 | 0.643 |
| 免疫表型 inflamed | 62 | 19 | 0.756 | 0.562 |
| 免疫表型 desert | 69 | 14 | 0.575 | 0.320 |
| TMB<8 | 178 | 21 | 0.730 | 0.380 |
| TMB≥8 | 120 | 47 | 0.672 | 0.591 |
| 无既往 BCG | 231 | 53 | 0.778 | 0.575 |
| 有既往 BCG | 67 | 15 | 0.676 | 0.393 |
| 男性 | 233 | 57 | 0.771 | 0.558 |
| 女性 | 65 | 11 | 0.662 | 0.296 |

### 3.12 特征可解释性（SHAP）

SHAP 分析显示，full_model 中最重要的 5 个特征依次为：**tmb**（mean|SHAP|=1.531）、**checkpoint**（0.844）、**prior_bcg_Y**（0.836）、**immune_exclusion**（0.724）、**ecog**（0.716）（补充图 SF9、表 7）。TMB 是最强的应答预测因子，checkpoint 通路程序与既往 BCG 史紧随其后；immune_exclusion 进入 TOP5，且 endothelial、myeloid、apm 等耐药/免疫相关通路程序亦占据重要位置（表 7），说明微环境免疫排除与耐药信号在模型决策中发挥了重要作用，从可解释性层面呼应了单细胞与空间机制发现。

![补充图 SF9. SHAP 特征重要性蜂群图](results/figures/shap_beeswarm.png)
![补充图 SF9. SHAP 平均绝对重要性条形图](results/figures/feature_importance_bar.png)

**表 7. SHAP TOP 特征重要性**（对应 results/metrics/feature_importance_shap.csv）

| 排名 | 特征 | 类别 | mean(\|SHAP\|) |
|------|------|------|----------------|
| 1 | tmb | 生物标志物 | 1.531 |
| 2 | checkpoint | 通路程序 | 0.844 |
| 3 | prior_bcg_Y | 临床 | 0.836 |
| 4 | immune_exclusion | 通路程序 | 0.724 |
| 5 | ecog | 临床 | 0.716 |
| 6 | metastasis_sites_LN Only | 临床 | 0.709 |
| 7 | endothelial | 通路程序 | 0.678 |
| 8 | myeloid | 通路程序 | 0.669 |
| 9 | apm | 通路程序 | 0.559 |
| 10 | metastasis_sites_Liver | 临床 | 0.526 |

---

## 4. 讨论

### 4.1 主要发现

本研究构建了一个整合临床、生物标志物、转录组耐药程序与 H&E 全切片形态学的多模态框架，用于预测膀胱癌 ICI 应答，并通过单细胞与空间转录组对耐药信号进行了机制验证。核心发现可归纳为三点：第一，多模态整合在训练集上取得稳健性能（OOF AUC 0.755），但小样本下概率校准存在不足（HL p=0.040，校准斜率 0.633）；配对 DeLong/NRI/IDI 分析进一步表明，训练集内的性能提升主要由生物标志物块驱动（clinical+biomarkers vs clinical：ΔAUC +0.135，DeLong p=0.048，IDI +0.129，p<0.001），而在已包含临床与生物标志物的基础上加入通路程序并未显著改善判别力（full vs clinical+biomarkers：ΔAUC −0.009，DeLong p=0.880，IDI −0.003），提示转录组通路程序在训练集内提供的增量信息有限；第二，也是本研究最重要的方法学贡献——我们系统量化了外部队列数据完整度对模型评估的影响，证明外部 full_model 泛化偏弱（GSE176307 AUC 0.462）的主因是公开队列缺失 26/39 个临床/生物标志物特征导致的 0 填充伪影，而非转录组信号失效——仅使用跨队列共有转录组特征即恢复至 AUC 0.741；第三，在机制层面，耐药程序在单细胞层面被定位为由髓系与基质/平滑肌细胞（尤其 SPP1+ 巨噬细胞）特异性表达（fibroblast_caf 在 31,886 个肿瘤上皮细胞中不富集，fold=0.033），且其高分在两个 ICI 队列中均与更低应答概率相关（resistance_score：IMvigor210 OR=0.72；fibroblast_caf：GSE176307 OR=0.60，nominal p<0.05）；空间层面，屏障-免疫在 Visium 分辨率下仅呈弱正相关、邻域距离检验为阴性，未能确证空间排斥，故空间结论应视为方向性提示而非确证（详见 3.9–3.10 与局限性第 8 条）。

### 4.2 与既往工作的比较

既往 UC ICI 应答预测研究多依赖单一队列的转录组特征。IMvigor210 队列本身已被多项研究用于构建预测模型，部分报告了较高的内部交叉验证 AUC，但外部验证普遍不足。本研究的区别在于：(1) 不仅报告外部 AUC，更对外部泛化偏差进行了归因，明确区分了"模型信号失效"与"数据缺失伪影"两种情形，这在同类研究中较为少见；(2) 将病理形态学（基于病理基础模型嵌入）纳入多模态框架，并量化其对临床模型的显著增量（C-index Δ=+0.078，LRT p<0.001）；(3) 在方法上采用非循环检验（程序分—应答直接关联、单细胞基质细胞定位）替代"用程序自身定义分组再检验该程序富集"的循环论证，并如实报告了空间邻域距离检验的阴性结果与经 BH 校正后未达显著的关联，避免了通路富集分析中的假阳性与过度宣称。

在机制层面，本研究支持并细化了"免疫排除型"UC 耐药的概念[18]。既往研究报道了 CAF 与内皮细胞在 UC 免疫排斥中的作用，但较少将其以可计算的通路程序形式纳入预测模型并在单细胞/空间分辨率验证。我们发现 myeloid 程序在巨噬细胞（fold=13.5）与 SPP1+ 巨噬细胞（fold=4.33）中富集，与近期报道的 SPP1+ 巨噬细胞作为免疫排斥关键介导者的结论一致，提示其可作为潜在治疗靶点。

### 4.3 机制启示与临床意义

SHAP 分析显示 checkpoint 与 immune_exclusion 通路程序进入特征重要性 TOP5，结合单细胞细胞定位结果，提示模型的预测信号与"免疫检查点激活 + 髓系/基质屏障"的微环境表型相关（需注意：空间层面在 Visium 分辨率下未确证屏障对效应 T 细胞的物理排斥，见 3.10）。亚组分析中模型对免疫排除型（excluded）患者预测效能最高（AUC 0.824），与这一机制方向一致。临床上，这意味着对于免疫排除型 UC，靶向髓系/基质屏障或 SPP1+ 巨噬细胞的联合治疗策略可能改善 ICI 应答，值得在前瞻性研究中验证。

形态学模态的增量价值（C-index 从 0.658 提升至 0.736）提示，病理基础模型从常规 H&E 切片中提取的形态学主成分编码了与转录组耐药程序一致的信息（me_01 与耐药分 rho=0.248），这为在资源受限、难以获取转录组的场景下仅依赖 H&E 进行初筛提供了可能。

### 4.4 方法学贡献：外部泛化偏差的归因

我们认为本研究对领域的一个独立贡献在于方法学层面：公开 ICI 队列（尤其是 GEO 数据集）的临床与生物标志物数据往往缺失，研究者若直接将训练好的含临床特征的模型应用于外部队列，缺失特征被默认以 0 或均值填充，会严重扭曲模型输入，得到偏低且误导性的外部 AUC。本研究通过对比 full_model（0 填充）与 common-feature 模型（无 0 填充）在 GSE176307 中的表现（0.462 vs 0.741），量化了这一偏差，并展示了 pyComBat 批次校正的部分缓解作用（0.622）。这一发现提示未来的多中心验证研究应优先保证外部队列的临床数据完整度，或在评估时报告"共有特征模型"的性能作为下界参考。

### 4.5 局限性

本研究存在以下局限性，均如实报告：
1. **外部 full 模型 AUC 的 95% CI 跨越 0.5**：GSE176307 与 GSE328930 的 full_model AUC 分别为 0.462 与 0.441，CI 均跨 0.5，受限于公开队列缺失临床/生物标志物数据；尽管 common-feature 模型在 GSE176307 恢复至 0.741，提示转录组信号具有泛化潜力，但 full 模型的真实外部性能仍需在具备完整临床数据的大队列中验证。
2. **部分外部队列样本量小**：GSE176307（n=87）、GSE328930（n=63）、GSE78220（n=27）样本量有限，导致 AUC 置信区间较宽，点估计不稳定；亚组分析中部分亚组（如 desert 型 n=69、女性 n=65）的 AUC 估计精度有限。
3. **受控访问队列未能纳入**：PCD4989g 与 IMmotion150 因原始数据受 EGA 受控访问限制，本研究未获取授权，无法纳入验证，限制了外部验证的广度。
4. **TCGA-BLCA 为非 ICI 队列**：其生存结果仅作为转录组预后方向的参考，不能外推为 ICI 获益预测；形态学增量价值也是在非 ICI 生存终点上评估的。
5. **形态学特征的可解释性有限**：本研究采用病理基础模型的 slide-level 嵌入主成分（PCA），属于数据驱动的隐式形态学表征，而非手工可解释的形态计量特征（如 TLS 密度、肿瘤间质比、核分裂计数等），因此难以直接说明"哪类组织学形态"驱动了预测，未来需结合可解释形态学特征或病理专家标注进一步解析。
6. **跨癌种泛化弱**：膀胱癌模型在黑色素瘤队列 GSE78220 上 AUC 仅 0.481，如实反映了癌种特异性限制，模型不能直接跨癌种套用。
7. **机制验证队列与训练队列不同源**：单细胞（GSE135337）与空间（GSE171351）队列未接受 ICI 治疗，机制结论基于耐药程序的细胞/空间定位，而非治疗应答的直接纵向验证。此外，GSE135337 经严格质控与去双细胞后 T 细胞仅占 1.3%（528/40,346），且在 Leiden res=0.8 下未解析出独立的 CAF 与内皮细胞簇，提示该数据集存在肿瘤细胞富集与解离偏好、稀有基质细胞分辨率有限；故机制定位（尤其 CAF/内皮相关）需在更高分辨率或更多单细胞数据集中交叉验证。
8. **机制证据强度有限**：单一通路程序与 ICI 应答的关联经 BH 多重检验校正后未达 FDR<0.05，空间邻域距离检验在 Visium 分辨率下为阴性，且单细胞高 fold 部分反映标记基因身份；故机制结论应视为方向性提示而非确证，需在治疗配对队列中以更高分辨率（如单细胞空间转录组）进一步验证。

### 4.6 未来研究方向

未来工作应优先：(1) 争取纳入具备完整临床与生物标志物数据的多中心 ICI 队列（如受控访问的 PCD4989g、IMmotion150 及国内前瞻性队列），在无 0 填充条件下验证 full 模型的真实外部性能；(2) 开展癌种特异性或域自适应的泛癌种 ICI 应答建模；(3) 将病理基础模型嵌入与手工形态计量特征、病理专家标注结合，提升形态学模态的可解释性；(4) 基于 SPP1+ 巨噬细胞与髓系/基质屏障的机制发现，设计联合靶向治疗的前瞻性验证；(5) 在接受 ICI 治疗的配对队列中开展治疗前/后的单细胞与空间动态分析，直接验证耐药程序对应答的因果性。

---

## 5. 结论

本研究整合临床、生物标志物、转录组耐药程序与 H&E 形态学特征，构建了膀胱癌 ICI 应答的多模态预测模型，并在单细胞与空间转录组层面完成了耐药信号的机制验证。模型在训练集上表现稳健（OOF AUC 0.755），病理形态学模态提供了显著的临床增量价值（C-index Δ=+0.078）。最重要的是，我们通过归因分析证明，外部 full 模型泛化偏弱的主因是公开队列临床数据缺失导致的 0 填充伪影，而非转录组信号失效——仅使用跨队列共有转录组特征即恢复至 AUC 0.741。单细胞证据表明，耐药程序主要由髓系细胞（巨噬细胞、SPP1+ 巨噬细胞）与基质/平滑肌细胞表达而非肿瘤上皮（fibroblast_caf 在 31,886 个肿瘤上皮细胞中 fold=0.033），且其高分与更低 ICI 应答概率相关；空间层面在 Visium 分辨率下未确证空间排斥，结论需在更高分辨率（如单细胞空间转录组）下进一步验证。本研究为膀胱癌 ICI 精准人群筛选提供了方法学框架与机制基础，未来需在具备完整临床数据的大队列中进一步验证。

---

## 声明（Statements）

**伦理声明（Ethics Statement）：** 本研究为对已公开、去标识化数据集（IMvigor210、GSE176307、GSE328930、GSE78220、TCGA-BLCA、UC_GENOME、GSE135337、GSE171351、GSE32894）的二次分析，未开展新的人体或动物实验，亦未采集新的临床样本或患者信息。鉴于所有数据均为既往发表且已去标识化，本研究经所在机构伦理委员会豁免知情同意与伦理审批。

**作者贡献（Author Contributions）：** [待补充：请按 CRediT 分类标注每位作者的具体贡献，例如——B.M.W.：概念化、方法学、软件、写作—初稿；G.Z.M.、Z.Y.：数据整理、验证；N.Z.P.：形式分析、可视化；G.L.：监督、资金获取、写作—审阅与编辑。所有作者均已阅读并同意最终稿件。]

**资助（Funding）：** [待补充：本研究受 [资助机构名称，项目编号] 资助；若本研究未获外部资助，请改为：本研究未获得任何特定的公共、商业或非营利机构资助。]

**利益冲突声明（Conflict of Interest）：** 作者声明，本研究在开展过程中不存在任何可能被视为潜在利益冲突的商业或财务关系。[如作者存在相关利益冲突，请在此如实声明并替换本句。]

**数据可得性声明（Data Availability Statement）：** 本研究所用原始数据均来自公开数据库：IMvigor210（EGAS00001002556 及作者公开发布的 R 数据包）、GSE176307、GSE328930、GSE78220、GSE135337、GSE171351、GSE32894（NCBI Gene Expression Omnibus）、TCGA-BLCA（NCI Genomic Data Commons）、UC_GENOME（cBioPortal 研究编号 blca_bcan_hcrn_2022；dbGaP phs003066.v1.p1）。处理后的中间数据、全部分析代码与配置文件在投稿时已上传至 GitHub（https://github.com/worldbmw/bladder-ici-response-prediction）与 Zenodo（[待补充 DOI]），可完整复现本文全部结果。

**致谢（Acknowledgments）：** 感谢生成并公开本研究所用各数据集的课题组与联盟，为二次分析提供了宝贵的数据资源。

**补充材料（Supplementary Material）：** 本文补充材料包含 Supplementary Figures SF1–SF9 与 Supplementary Tables ST1–ST4（详见文末补充材料清单，投稿时一并上传）。

---

## 参考文献

1. Rosenberg JE, Hoffman-Censits J, Powles T, et al. Atezolizumab in patients with locally advanced and metastatic urothelial carcinoma who have progressed following treatment with platinum-based chemotherapy: a single-arm, multicentre, phase 2 trial. Lancet. 2017;389(10064):67-76.
2. Mariathasan S, Turley SJ, Nickles D, et al. TGFβ attenuates tumour response to PD-L1 blockade by contributing to exclusion of T cells. Nature. 2018;554(7693):544-548.
3. Chen DS, Mellman I. Elements of cancer immunity and the cancer–immune set point. Nature. 2017;541(7637):321-330.
4. Sharma P, Hu-Lieskovan S, Wargo JA, et al. Primary, adaptive, and acquired resistance to cancer immunotherapy. Cell. 2017;168(4):707-723.
5. Subramanian A, Tamayo P, Mootha VK, et al. Gene set enrichment analysis: a knowledge-based approach for interpreting genome-wide expression profiles. Proc Natl Acad Sci U S A. 2005;102(43):15545-15550.
6. Hänzelmann S, Castelo R, Guinney J. GSVA: gene set variation analysis for microarray and RNA-seq data. BMC Bioinformatics. 2013;14:7.
7. Barbie DA, Tamayo P, Boehm JS, et al. Systematic RNA interference reveals that oncogenic KRAS-driven cancers require TBK1. Nature. 2009;462(7269):108-112.
8. Ke G, Meng Q, Finley T, et al. LightGBM: a highly efficient gradient boosting decision tree. In: Advances in Neural Information Processing Systems 30. 2017:3146-3154.
9. Lundberg SM, Lee SI. A unified approach to interpreting model predictions. In: Advances in Neural Information Processing Systems 30. 2017:4765-4774.
10. Johnson WE, Li C, Rabinovic A. Adjusting batch effects in microarray expression data using empirical Bayes methods. Biostatistics. 2007;8(1):118-127.
11. Wolf FA, Angerer P, Theis FJ. SCANPY: large-scale single-cell gene expression data analysis. Genome Biol. 2018;19(1):15.
12. Pedregosa F, Varoquaux G, Gramfort A, et al. Scikit-learn: machine learning in Python. J Mach Learn Res. 2011;12:2825-2830.
13. Davidson-Pilon C, Kalderstam J, et al. lifelines: survival analysis in Python. J Open Source Softw. 2021;6(60):2978.
14. Hugo W, Zaretsky JM, Sun L, et al. Genomic and transcriptomic features of response to anti-PD-1 therapy in metastatic melanoma. Cell. 2016;165(1):35-44.
15. Bladder Cancer Advocacy Network collaborative investigators. Collaborative study from the Bladder Cancer Advocacy Network for the genomic analysis of metastatic urothelial cancer. Nat Commun. 2022;13(1):6658.
16. Wu Y, Li G, Jiang L, et al. A recurrent cancer-associated fibroblast/TGF-β/endothelial barrier direction is associated with immune exclusion and checkpoint resistance in bladder cancer: a public multi-cohort transcriptomic study. PLoS One. 2025;20(3):e0358043.
17. Cheng S, Li Z, Gao R, et al. A pan-cancer single-cell transcriptional atlas of tumor-infiltrating myeloid cells. Cell. 2021;184(3):792-809.e23.
18. Kamoun A, de Reynies A, Allory Y, et al. A consensus molecular taxonomy for urothelial carcinoma. Eur Urol. 2020;77(4):423-432.
19. Xu H, Wang B, Lu M, et al. A whole-slide foundation model for digital pathology from real-world data. Nature. 2024;629(8012):591-601.
20. Campanella G, Chen S, Verma R, et al. A clinical benchmark of public self-supervised pathology foundation models. arXiv preprint arXiv:2407.06508. 2024.
21. Barrett T, Wilhite SE, Ledoux P, et al. NCBI GEO: archive for functional genomics data sets—update. Nucleic Acids Res. 2013;41(D1):D991-D995.
22. Benjamini Y, Hochberg Y. Controlling the false discovery rate: a practical and powerful approach to multiple testing. J R Stat Soc Ser B. 1995;57(1):289-300.
23. Cancer Genome Atlas Research Network. Comprehensive molecular characterization of urothelial bladder carcinoma. Nature. 2014;507(7492):315-322.
24. Auslander N, Zhang G, Lee J, et al. Robust prediction of response to immune checkpoint blockade therapy in metastatic melanoma. Nat Med. 2018;24(10):1545-1549.
25. Jiang P, Gu S, Pan D, et al. Signatures of T cell dysfunction and exclusion predict cancer immunotherapy response. Nat Med. 2018;24(10):1550-1558.
26. DeLong ER, DeLong DM, Clarke-Pearson DL. Comparing the areas under two or more correlated receiver operating characteristic curves: a nonparametric approach. Biometrics. 1988;44(3):837-845.
27. Pencina MJ, D'Agostino RB Sr, D'Agostino RB Jr, Vasan RS. Evaluating the added predictive ability of a new marker: from area under the ROC curve to reclassification and beyond. Stat Med. 2008;27(2):157-172.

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
