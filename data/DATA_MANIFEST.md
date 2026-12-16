# 数据清单（DATA MANIFEST）

> 本项目默认 `demo.enabled = true`，使用内置合成数据跑通管线；**合成数据仅用于验证代码流程，不得作为真实研究结论**。
> 切换到真实数据时：置 `configs/config.yaml` 中 `demo.enabled = false`，并按下方清单把数据放入对应目录。

## 目录约定

| 目录 | 用途 | 是否入库 |
|------|------|----------|
| `data/raw/` | 各数据库下载的原始文件（表达矩阵、临床、WSI、scRNA、Visium） | 否（见 .gitignore） |
| `data/interim/` | 质控/标准化/批次校正后的中间矩阵 | 否 |
| `data/processed/` | 最终特征矩阵、标签表、患者级主表（建模输入） | 否 |
| `data/external/` | 受限访问数据（EGA 等）落地目录 | 否 |

## 各队列数据获取（对应计划书表 1–表 4）

### 表1 免疫治疗应答队列

| 数据集 | 落地路径（建议） | 获取方式 | 备注 |
|--------|------------------|----------|------|
| IMvigor210 | `data/raw/IMvigor210/` | R 包 `IMvigor210CoreBiologies` 导出 count/TPM + 临床 | 主建模队列；298 例可评估（68 R / 230 NR） |
| GSE176307 | `data/raw/GSE176307/` | GEO Series Matrix（processed TPM） | 保底外部验证；不做 raw 重比对 |
| UC-GENOME | `data/raw/UC_GENOME/` | cBioPortal 表达矩阵 + 临床 + MAF | 核对 ICI 状态亚组是否带表达 |
| PCD4989g | `data/external/PCD4989g/` | EGA EGAS00001004343（受限） | 第 1 周提交申请；4 周未获批即降级 |
| IMmotion150 | `data/external/IMmotion150/` | EGA（受限） | 肾癌，探索性外推 |
| GSE78220 | `data/raw/GSE78220/` | GEO | 黑色素瘤，探索性外推 |
| 晚期 BLCA Meta | `data/raw/BLCA_meta/` | 各研究补充材料 | 与 IMvigor210 按患者 ID 去重后合并 |

### 表2 病理影像与多组学

| 数据集 | 落地路径 | 获取渠道 | 备注 |
|--------|----------|----------|------|
| TCGA-BLCA | `data/raw/TCGA_BLCA/` | GDC / TCIA / cBioPortal | WSI + RNA-seq + 甲基化 + CNV + 突变 + OS/PFS；剔除冰冻切片，仅留 FFPE |
| GSE32894 | `data/raw/GSE32894/` | GEO | 转录组程序分独立预后验证（无 WSI） |
| GSE31684 | `data/raw/GSE31684/` | GEO | 备选预后验证 |

### 表3 单细胞参考图谱

| 数据集 | 落地路径 | 用途 |
|--------|----------|------|
| GSE135337 + GSE169379 + GSE222315 | `data/raw/scRNA/` | 细胞注释、上皮/免疫/基质亚群、进展轨迹 |
| GSE223971 | `data/raw/scRNA/` | 单细胞—bulk 映射、免疫细胞状态刻画 |

### 表4 空间转录组

| 数据集 | 落地路径 | 用途 |
|--------|----------|------|
| GSE171351 | `data/raw/spatial/` | 4 张 Visium，空间细胞组成与邻域结构 |
| GSE319536 | `data/raw/spatial/` | 22 张 Visium，外部空间生态位验证 |

### EGA 受限队列落地格式（PCD4989g / IMmotion150）

获批下载后，把原始数据放入 `data/external/<COHORT_ID>/`，运行 `scripts/run_ega_supplementary.py` 即可一键完成补充外部验证（与论文主外部验证同口径：full_model 0填充 + common-feature 通路模型 + Bootstrap CI）。每个队列需提供：

| 文件 | 必需 | 格式 |
|------|------|------|
| `expression.csv`（或 `.tsv`/`.parquet`） | ✅ | 第一列=基因 symbol，其余列=样本；值为 TPM / count / log2 均可，脚本自动 log2 标准化 |
| `labels.csv` | ✅ | 至少含 `patient_id`（与 expression 列名一致）、`response`（1=应答，0=非应答）；可缺失的 response 行会被自动排除 |
| `clinical.csv` | 可选 | 含 `patient_id` + 临床协变量；缺失时临床特征全部 0 填充（会被记入特征覆盖缺口） |
| `biomarkers.csv` | 可选 | 含 `patient_id` + `tmb`/`pdl1_ic` 等；缺失时标志物特征 0 填充 |

> EGA 原始数据未脱敏前请勿提交到 git；`.gitignore` 已排除 `data/raw/**` 与 `data/external/**`。

## 数据格式约定（真实数据接入规范）

每个队列在 `data/raw/<id>/` 下建议提供：

- `expression.parquet`（或 `.tsv`/`.csv`/`.h5ad`）：行=基因 symbol，列=样本，值=log2(TPM+1) 或 TPM
- `clinical.csv`：列含 `patient_id`, `response`(1/0), `os_months`, `os_event`, `pfs_months`, `pfs_event`, 临床协变量
- `biomarkers.csv`：列含 `tmb`, `pdl1_ic`, `pdl1_tc`, `neoantigen`, `immune_phenotype`
- `morphology.csv`（仅 TCGA-BLCA）：`tls_density`, `tsr`, `stroma_ratio`, ... （影像分支产出）

加载逻辑见 `src/bladder_ici/data/datasets.py`：若真实文件存在则优先读取，否则回退到内置合成数据并在日志标注 `[DEMO]`。

## 合规与引用

- 全部数据为公开去标识化数据，遵循各数据库用户协议与学术引用规范。
- 受限数据（EGA）须留存审批记录；未获批不得纳入核心验证。
- 研究为回顾性计算分析，不直接用于临床诊疗决策。
