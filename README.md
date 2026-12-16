# 基于病理影像与多组学融合的膀胱癌免疫治疗应答预测研究

> 对应实验计划书：《基于病理影像与多组学融合的膀胱癌免疫治疗应答预测研究 —— 结合单细胞与空间转录组的微环境机制解析》。
>
> 本仓库为该研究的**可复现计算实验流程**，严格按计划书 3.3 节的步骤 0–8 组织，覆盖：转录组应答/生存建模、病理影像关联、单细胞与空间机制锚定、嵌套验证与阴性对照。

---

## ⚠️ 关于演示数据（务必先读）

- 默认 `configs/config.yaml` 中 `demo.enabled: true`，使用 `src/bladder_ici/data/synthetic.py` 内置的**合成数据**跑通整条管线，用于**验证代码正确性**。
- 合成数据带有明确的潜在信号结构（应答者免疫激活↑、耐药程序↑对应更差生存），因此 demo 跑出的指标只证明“流程可运行”，**严禁作为真实研究结论引用**。
- 切换真实数据：将 `demo.enabled` 改为 `false`，并按 [`data/DATA_MANIFEST.md`](data/DATA_MANIFEST.md) 把公开数据放入 `data/raw/` 对应目录。真实数据优先于合成数据被加载。

---

## 项目结构

```
bladder-ici-response-prediction/
├── configs/
│   └── config.yaml              # 全局配置（路径/队列/模型/评价/阴性对照/可视化）
├── data/
│   ├── DATA_MANIFEST.md         # 数据清单与获取方式（计划书表1–表4）
│   ├── raw/  interim/  processed/  external/   # 数据目录（默认不入库）
├── src/bladder_ici/             # 主包（源码）
│   ├── config.py                # 配置加载器
│   ├── pipeline.py              # 端到端特征构建
│   ├── data/                    # 注册表 / 合成数据 / 预处理 / 队列加载
│   ├── features/                # 通路基因集 / ssGSEA / 耐药程序分
│   ├── models/                  # 应答分类(嵌套CV) / 生存Cox / 概率校准 / 模型工厂
│   ├── evaluation/              # 指标 / Bootstrap CI / 患者级CV
│   ├── analysis/                # 跨模态关联 / 亚组分析 / BH-FDR
│   ├── viz/                     # ROC/PRC/校准/DCA/KM/热图
│   ├── singlecell/              # 细胞注释 / 通讯 / 随机基因集阴性对照
│   ├── spatial/                 # 空间生态位共定位 / toroidal 置换对照
│   └── utils/                   # 日志 / IO / 种子 / 路径
├── pipelines/                   # 端到端步骤脚本（步骤 0–8 + run_all）
├── tests/                       # 单元测试
├── outputs/                     # 实验产出（metrics / models / figures / logs）
├── notebooks/                   # 探索性 notebook
├── pyproject.toml               # 项目元数据与依赖
├── requirements.txt
└── README.md
```

---

## 环境与安装

Python ≥ 3.10。核心依赖：`numpy pandas scipy scikit-learn statsmodels lifelines matplotlib seaborn pyyaml pyarrow`。
可选：`lightgbm xgboost`（梯度提升，缺失时自动回退到 sklearn HistGradientBoosting）；`scanpy infercnvpy`（单细胞，仅步骤 5 真实数据需要）。

```bash
# 推荐：在项目根目录安装为可编辑包
pip install -e .
# 或仅安装依赖
pip install -r requirements.txt
```

> 在 Windows PowerShell 下若 `pip` 被脚本策略拦截，使用 `python -m pip install -r requirements.txt`。

---

## 运行

在项目根目录执行：

```bash
# 1. 先跑单元测试（秒级，验证核心逻辑）
python -m pytest

# 2. 一键跑通全流程（步骤 0→8，demo 数据，约数分钟）
python pipelines/run_all.py

# 3. 或单独运行某一步
python pipelines/run_step2_response_model.py    # 应答建模（主入口）
python pipelines/run_step3_pathology_branch.py  # 病理影像分支
python pipelines/run_step7_validation.py        # 外部验证
```

若已 `pip install -e .`，也可直接调用入口：`bladder-ici-run`。

### 产出位置
- 指标/表格：`outputs/metrics/`（如 `response_model_comparison.csv`、`external_validation.csv`、`summary.json`）
- 模型：`outputs/models/`（`response_final.joblib`）
- 图表：`outputs/figures/`（ROC/PRC/校准/DCA/KM）
- 日志：`outputs/logs/pipeline.log`

---

## 步骤与模块对应（计划书 3.3）

| 步骤 | 脚本 | 核心模块 |
|------|------|----------|
| 0 研究设计与数据治理 | `run_step0_data_governance.py` | `data.registry` |
| 1 应答队列数据准备 | `run_step1_response_data_prep.py` | `data.datasets`, `data.preprocess` |
| 2 多组学应答特征建模 | `run_step2_response_model.py` | `features`, `models.response`, `evaluation` |
| 3 病理影像分支 | `run_step3_pathology_branch.py` | `models.survival`, `features` |
| 4 跨模态关联与建模边界 | `run_step4_cross_modal_association.py` | `analysis.association` |
| 5 单细胞机制层 | `run_step5_singlecell.py` | `singlecell`（随机基因集阴性对照可运行；注释/通讯需真实数据） |
| 6 空间生态位层 | `run_step6_spatial_niche.py` | `spatial.niche`（toroidal 置换对照） |
| 7 验证与评价 | `run_step7_validation.py` | `evaluation`, `analysis.subgroup` |
| 8 成稿与可复现归档 | `run_step8_report.py` | 汇总 `outputs/` |

---

## 关键设计原则（与计划书一致）

1. **不夸大融合增益**：影像与应答队列不配对，影像分支仅在 TCGA-BLCA 配对样本内做关联，不构建跨队列影像—应答融合分类器（`run_step4` 明确边界）。
2. **防止信息泄漏**：特征选择（SelectKBest）与超参调优嵌在嵌套患者级 `GroupKFold` 折内（`models.response`），同一患者全部样本进入同一折。
3. **类别不平衡**：`class_weight=balanced` + Platt/Isotonic 概率校准，**不使用 SMOTE**（`models.calibration`）。
4. **知识引导特征**：以 ssGSEA 通路/程序打分为主特征块，而非纯数据驱动单基因（`features.pathways`）。
5. **阴性对照**：随机基因集（按表达十分位匹配）+ 空间 toroidal 置换，保证富集/共定位特异性（`singlecell.null_control`, `spatial.niche`）。
6. **评价完整**：AUC 与 AUPRC 并重 + C-index + 时间依赖 AUC + 校准曲线 + DCA + NRI/IDI + Bootstrap CI + BH-FDR（`evaluation`）。
7. **预设收束规则**：形态学单变量 C-index > 0.60 才进入正文，否则降级 supplementary（`run_step3` 自动检查并提示）。

---

## 真实数据接入

详见 [`data/DATA_MANIFEST.md`](data/DATA_MANIFEST.md)。每个队列在 `data/raw/<dataset_id>/` 下提供：

- `expression.parquet`（或 `.csv`/`.tsv`）：行=基因 symbol，列=样本
- `clinical.csv`：含 `patient_id`, `response`, `os_months`, `os_event`, ...
- `biomarkers.csv`：`tmb`, `pdl1_ic`, `pdl1_tc`, `neoantigen`, `immune_phenotype`
- `morphology.csv`（仅 TCGA-BLCA）：`tls_density`, `tsr`, `stroma_ratio`, ...

文件存在时加载器自动读取真实数据；不存在且 `demo=true` 时回退合成数据并在日志标注 `[DEMO]`。

---

## 合规与局限

- 全部数据为公开去标识化数据，遵循各数据库用户协议与学术引用规范；EGA 受限数据须留存审批记录（计划书表1 标注 `restricted`）。
- 研究为回顾性计算分析，不直接用于临床诊疗决策；结论需标注“回顾性、待多中心前瞻验证”。
- 影像与应答队列不配对、单细胞/空间与主队列基本不配对，仅用于参考映射与机制互证。

## 投稿目标
首选 *Journal of Translational Medicine* / *Computational and Structural Biotechnology Journal*；代码、特征向量与数据清单公开归档，保证可复现。
