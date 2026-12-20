# -*- coding: utf-8 -*-
"""重构第 2 部分：队列数据并入对应方法，方法按分析流程连贯排列（12 节 → 10 节）。"""
import copy
import re

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

MD = r"G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md"
DOCX = r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx"

S = []

S.append(("2.1 数据来源与统一预处理", [
    "本研究为公开数据集的二次分析，数据来自 GEO、TCGA、EGA 与公开 R 数据包，符合各数据集使用协议；不涉及人类受试者新样本采集，无需额外伦理审批与知情同意。"
    "全部队列、样本量、用途与关键字段汇总于表 1，各队列在具体分析中的取舍与限制随对应方法说明，正文不再单列队列清单。",

    "**统一预处理。** 所有队列的表达矩阵按同一顺序处理：基因符号统一大写并按 symbol 去重（重复基因取均值），再换算至 log2(CPM+1)，以消除 counts、TPM 与 FPKM 之间定量流程的尺度差异；"
    "原始尺度差异（IMvigor210 为 RNA-seq counts、GSE176307 为 salmon 定量 TPM、GSE328930 为 counts）由这一步吸收，使后续通路程序分与建模在同一特征空间内可比。"
    "单细胞数据按 scanpy 单独质控与标准化（2.7），空间数据使用 GSE171351 提供的合并 h5ad 对象直接打分（2.8）。",
]))

S.append(("2.2 免疫/耐药通路程序打分", [
    "在上一步统一后的特征空间内，基于文献构建 9 个基础通路程序（immune_effector、apm、checkpoint、myeloid、fibroblast_caf、endothelial、immune_exclusion、tcell_inflamed、proliferation；"
    "完整基因清单见补充表 S1），并进一步衍生 resistance_score 与 response_score 两个综合分，合计 11 个通路特征。"
    "采用单样本基因集富集分析（ssGSEA）[5-7]对每个样本、细胞或 spot 计算通路富集分，反映该程序在该样本中的相对激活水平；"
    "由 fibroblast_caf、endothelial、immune_exclusion 等构成的“屏障/耐药程序”用于构建耐药程序综合分（resistance_score）。",
]))

S.append(("2.3 应答预测建模：训练队列与内部验证", [
    "**训练队列。** 建模只使用 IMvigor210——atezolizumab 治疗局部晚期或转移性尿路上皮癌（UC）的 II 期队列（n=348，其中 298 例具有可评估应答标签；CR/PR 定义为应答、SD/PD 为非应答，应答率 22.8%）。"
    "表达数据取自 IMvigor210CoreBiologies R 数据包[1,2]的计数矩阵，临床与生物标志物（TMB、PD-L1 IC/TC、新抗原负荷等）取自配套临床表。"
    "该队列是全部数据中唯一同时具备临床、生物标志物与转录组三类字段的数据集，因此承担全部建模与内部验证。",

    "**特征与模型。** 按模态构造四类模型并进行特征消融：(1) clinical_only（21 特征：年龄、性别、ECOG、吸烟史、既往 BCG、既往铂类、转移部位、免疫表型等）；"
    "(2) biomarkers_only（7 特征：TMB、PD-L1 IC、PD-L1 TC、新抗原负荷等）；(3) pathway_only（11 特征：ssGSEA 通路程序分）；"
    "(4) full_model（39 特征：三模态拼接）；另设 clinical+biomarkers（28 特征）作为简约对照。"
    "全模型与双模态组合采用 LightGBM[8]，单模态采用逻辑回归作为可解释基线，均基于 scikit-learn[12] 实现；针对 22.8% 的类别不平衡设置 class_weight=balanced。",

    "**验证与校准。** 采用患者级嵌套 5×5 交叉验证（外层 5 折评估、内层 5 折调参），防止同一患者的多样本泄漏到不同折，输出折外（OOF）预测概率；"
    "AUC、AP 的 95% 置信区间通过 Bootstrap 1000 次重采样估计；概率校准采用 Platt/isotonic 校准，并报告 Brier 评分、Brier skill score、校准斜率、"
    "期望校准误差（ECE）与 Hosmer–Lemeshow 检验。",

    "**主模型定位。** 主模型选择遵循三条准则：(1) 覆盖研究提出的全部可评估模态（临床、生物标志物、转录组通路程序）；(2) 能够在两个外部队列上完成验证与偏差归因；"
    "(3) 便于与通路程序的机制/可解释性分析对接。按此准则，full_model（39 特征）为主模型。需要如实说明的是，特征消融显示更简的 clinical+biomarkers 判别力数值更高"
    "（AUC 0.764 vs 0.755）、校准更优（校准斜率 0.627 vs 0.633、HL p=0.192 vs 0.040、ECE 0.052 vs 0.066；补充表 ST7），但二者差异不显著（DeLong p=0.880）。"
    "未改以最简模型为主模型的原因是：本研究全部外部验证与偏差归因均在 full_model 与共有通路特征模型两种口径上完成（外部队列可获得的字段结构决定了只能作这两种检验），"
    "若改以最简模型为主模型，将出现主模型无外部验证的缺口。因此本文以 full_model 为多模态主模型，同时完整并列最简模型的判别力与校准，并明确不主张 full_model 在性能上更优；"
    "若以简约性为首要准则，clinical+biomarkers 是本文推荐的替代模型（该权衡见局限性第 5 条）。此外，训练集事件数约 68、特征数 39，每变量事件数（EPV）≈1.7，存在过拟合风险；"
    "校准斜率 0.633、HL p=0.040 亦提示概率过度自信，模型部署前须在外部数据上重新校准。",
]))

S.append(("2.4 外部验证与泛化偏差归因", [
    "**外部队列。** 内部验证完成后，在三个外部队列上评估泛化：GSE176307（atezolizumab 治疗晚期 UC 队列[15]，n=87，16 例应答者，RNA-seq 经 salmon 定量为 TPM）；"
    "GSE328930（DUTRENEO，前瞻性 II 期肌层浸润性膀胱癌（MIBC）新辅助 durvalumab+tremelimumab 试验[31]，n=63，33 例应答者，计数矩阵与临床表来自 GEO[21]）；"
    "以及跨癌种对照 GSE78220（黑色素瘤 anti-PD-1（pembrolizumab）队列[14]，n=27），仅用于检验模型能否跨癌种套用。"
    "PCD4989g 与 IMmotion150 因原始数据处于 EGA 受控访问且本研究未获授权，未能纳入（见局限性第 1 条）。",

    "**批次校正与归因设计。** 外部队列与训练队列之间存在平台与批次效应，采用 pyComBat[10]（以队列为 batch、以 response 为协变量以保留生物学信号）进行校正。"
    "为量化公开队列数据缺失对模型评估的影响，在 GSE176307 中对比四种策略：(1) full_model 直接预测（缺失的 26 个临床/生物标志物特征以 0 填充，即“0 填充伪影”）；"
    "(2) pathway_only / common-feature 模型（只用两队列共有的 11 个转录组通路特征，不产生 0 填充）；(3) full_model + pyComBat 校正；(4) common-feature + pyComBat 校正。"
    "通过四者的 AUC 差异把外部泛化偏差归因到“字段缺失”还是“信号不迁移”。",
]))

S.append(("2.5 H&E 形态学特征与预后增量", [
    "形态学分支的数据为 TRACE[34]（IUCompPath/TRACE，无需授权）提供的 TCGA-BLCA H&E 全切片 slide-level 嵌入，共 n=380 例同时具备形态学与生存数据；"
    "该队列为非 ICI 治疗队列，因此形态学增量只在预后终点上评估，不外推为 ICI 获益预测。集成三个公开自监督病理基础模型的嵌入：GigaPath[19]（slide-level，20x）、"
    "CHIEF[33]（10x）与 TiTAN[32]（20x）（三者泛癌诊断性能经独立基准评估[20]）。对每位患者的多张切片嵌入取均值聚合为患者级表征，经标准化后对三模型拼接矩阵作 PCA，"
    "取前 25 个主成分（me_01–me_25）作为形态学特征；随后在 TCGA-BLCA 中逐一计算 25 个主成分的单变量 C-index，并以 Cox 回归评估其在临床基线模型上的增量价值"
    "（C-index 变化 Δ 与似然比检验 LRT）。需说明：分析脚本中设有 C-index>0.60 的单变量参考线，其作用仅为决定哪些主成分写入主文展示，不是预设的显著性判据，"
    "也不作为多模态集成的入选条件（详见 3.7 与局限性第 2 条）；主成分的筛选、展示与增量检验均在同一队列内完成，存在数据驱动的选择偏倚（局限性第 6 条）。",
]))

S.append(("2.6 生存终点分析", [
    "**生存队列。** 耐药程序分的探索性预后分析使用三个队列：UC_GENOME（n=176，153 例可评估生存）、TCGA-BLCA（n=408，非 ICI 队列[23]，仅作转录组预后参考）与 "
    "GSE32894[30]（n=308，224 例可评估生存）。三者随访与终点定义不同，结果按队列分别报告，不作合并。",

    "**分析。** 采用 Cox 比例风险回归[13]评估耐药程序分（resistance_score，按队列内中位数二分为高/低组）与总生存的关联，报告 C-index、风险比（HR）与 log-rank p 值；"
    "临床增量价值通过比较“临床基线模型”与“临床基线+形态学/通路”嵌套模型的 C-index 与 LRT p 值实现。临床基线模型的协变量包括年龄、病理分期（stage）与分级（grade）"
    "（三者在 TCGA-BLCA 中均可用并已纳入基线），以排除形态学增量仅为替代分期/分级信息的可能。TCGA-BLCA 为非 ICI 治疗队列，其生存结果仅作转录组预后方向的参考，"
    "不用于 ICI 应答结论的外推。",
]))

S.append(("2.7 单细胞 RNA 测序定位", [
    "为把通路程序的信号定位到具体细胞类型，使用 GSE135337[28]（7 例患者的 8 份样本：7 例原发灶 BC1–BC7 与 1 例配对癌旁组织 BCN，共 42,823 个细胞），"
    "基于 scanpy[11] 按标准流程重注释：质控（n_genes∈[200,6000]、线粒体占比 pct_counts_mt<20%、基因至少在 3 个细胞中表达，保留 21,793 个基因）后得 42,455 个细胞；"
    "用 Scrublet（expected_doublet_rate=0.06，去除 doublet score 前 5%）去除 2,109 个双细胞（5.0%），最终保留 40,346 个细胞；随后标准化（log1p-CPM）→ 高变基因 2,000 → "
    "PCA(50) → 邻居(15) → UMAP → Leiden 聚类（resolution=0.8，19 个簇）。细胞类型注释基于各谱系经典 marker 在簇内的平均 log1p 表达与跨簇 z-score，采用层级判定："
    "强阳性免疫谱系（z≥2 且绝对均值≥0.2）优先，否则 EPCAM/KRT8/KRT18 均值≥0.5 归为上皮，其余取合格者中 z 最高者。最终细胞群为 Epithelial_tumor（31,886，79.0%）、"
    "Neutrophil（5,094）、SPP1_macrophage（2,255）、T_cell（528，1.3%）、Macrophage（475）、Plasma（86）与 Smooth_muscle（22）；各簇 marker 表达详见 "
    "results/metrics/scrna_cluster_marker_expression.csv。在每个细胞上计算 11 个通路程序的 ssGSEA 得分。为检验耐药程序的细胞类型特异性，构建表达分位匹配的随机基因集阴性对照："
    "对每个程序从全基因组中抽取与其基因表达分布匹配的等量随机基因集，重复 500 次置换，计算 observed 得分相对随机零分布的 fold enrichment 与经验 p 值"
    "（p=(更极端置换次数+1)/(总置换次数+1)）。需说明：该阴性对照不能完全消除“基因集本身即细胞类型特异”的结构性偏倚，故高 fold 值在正文中按“细胞类型表达定位”解读；"
    "真正用于确立信号来源的是 fibroblast_caf 在肿瘤上皮（n=31,886）不富集的阴性对照。",
]))

S.append(("2.8 空间转录组格局", [
    "信号的空间排布在 GSE171351[29]（10x Visium，4,086 个 spots / 4 例患者）上评估：在每个 spot 上计算屏障程序（fibroblast_caf、endothelial、immune_exclusion）"
    "与免疫/效应程序（immune_effector、tcell_inflamed、apm 等）的 ssGSEA 得分，计算屏障复合分与免疫效应复合分的 spot 级 Spearman 相关，并以置换检验评估显著性。"
    "另设非循环空间邻域检验：以屏障分上四分位定义 barrier-high spots、以 immune_effector + tcell_inflamed 上四分位定义 tcell-high spots（两组由不同程序复合分定义以避开循环），"
    "计算每个 barrier-high spot 到最近 tcell-high spot 的中位距离，与“在每张切片内随机重排 tcell-high 标签”的 1,000 次置换零分布比较。"
    "需说明：按屏障综合分中位数分组、再检验屏障程序在 barrier-high 富集属循环论证（分组变量即由被检验程序构成），其结果在正文中仅作描述，不作为机制证据。",
]))

S.append(("2.9 模型可解释性", [
    "在建模与外部验证完成后，用 SHAP（SHapley Additive exPlanations）[9]对 full_model 作特征重要性归因，输出各特征的 mean(|SHAP value|) 排序，"
    "识别驱动应答预测的关键因素，并结合 2.2 的程序构成与 4.5 第 4 条所述的共线性背景解读各程序的边际贡献。",
]))

S.append(("2.10 统计分析与软件可复现性", [
    "连续变量组间比较采用 Mann–Whitney U 检验；相关性采用 Spearman 秩相关；多重检验采用 Benjamini–Hochberg FDR 校正[22]。所有统计检验为双侧，p<0.05（或 FDR<0.05）视为显著。"
    "生存分析使用 lifelines 实现。置换检验的经验 p 值以（更极端的置换次数+1）/（总置换次数+1）计算。配对 ROC 曲线的判别力比较采用 DeLong 检验[26]（midrank 方差-协方差估计）；"
    "模型增量价值采用净重新分类改善（NRI，报告连续 NRI 与以患病率为阈值的分类 NRI）与综合判别改善（IDI，近似正态检验）[27]，均基于相同样本上的配对 OOF 预测概率计算。"
    "为避免循环富集论证，对每个通路程序在 IMvigor210 与 GSE176307 上作单变量逻辑回归，检验其每样本 ssGSEA 分与 ICI 应答的关联，报告 AUC、每升高 1 个标准差的比值比（OR）及 Wald p 值，"
    "并以 BH 法校正多重检验。", 

    "统计方法补充说明：(1) Bootstrap 95% CI 基于 OOF 预测概率向量有放回重采样 1000 次；OOF 预测本身来自嵌套交叉验证，但重采样是在给定折划分下对“患者”重抽样，"
    "反映的是患者抽样不确定性，未单独计入折划分本身带来的变异（本研究未重复嵌套 CV 以估计该成分），故 CI 可能略窄，正文据此对组间差异幅度保持保守解读，"
    "不以下限是否排除 0.5 作为唯一判据；(2) DeLong 检验假设观测相互独立，在交叉验证的配对 OOF 预测下仅近似成立，其 p 值用于模型间相对比较，可能略偏乐观，"
    "解读时结合效应量（ΔAUC）与置信区间；(3) 连续 NRI 在小样本 OOF 下已知易膨胀，仅作参考，增量判据以 DeLong 与 IDI 为主；(4) 所有多重比较族（程序×细胞类型富集、程序-应答关联、"
    "跨模态相关、空间屏障特异性）统一采用 BH-FDR 校正；(5) 决策曲线分析采用净获益框架，鉴于 OOF 概率存在过度自信（校准斜率 <1），除基于原始概率的 DCA 外，"
    "另以交叉拟合 Platt 校准（5 折，校准器仅在训练折拟合、在留出折预测）后的概率重算净获益，作为校准敏感性对照（3.3、补充表 ST8）；(6) 亚组分析仅报告各亚组 OOF AUC 及其 "
    "Bootstrap 95% CI，未作亚组间两两假设检验，故不作多重比较校正，亦不作推断性结论；(7) 预测模型的开发与报告遵循 TRIPOD+AI 声明[35]，条目对照见补充表 ST9。",

    "**软件与可复现性。** 全部分析基于 Python 3.12，关键依赖及版本：lightgbm 4.7.0、scikit-learn 1.10.0、lifelines 0.30.3、pycombat 0.20、scanpy 1.12.6、anndata 0.13.5、"
    "numpy 2.2.6、pandas 3.1.2、scipy 1.14.0、statsmodels 0.15.0、matplotlib 3.11.2（完整版本与环境文件见仓库 requirements.txt / environment.yml）。"
    "所有代码与配置文件已公开于 GitHub 仓库（https://github.com/worldbmw/bladder-ici-response-prediction），并在 Zenodo 归档以获取持久化标识符（DOI），确保结果可完全复现；"
    "嵌套交叉验证划分、Bootstrap、Leiden 聚类与 PCA 等步骤的随机种子均固定于配置文件并随代码公开，处理后表达矩阵与 ssGSEA 通路分矩阵随代码归档。"
    "本轮审稿补充分析（各模型校准指标、交叉拟合校准后 DCA、亚组 Bootstrap CI）由 scripts/run_review_round2.py 实现，均在已保存的 OOF 预测上完成、不重训模型，"
    "输出文件与正文引用一一对应。",
]))


def md_block():
    out = []
    for head, paras in S:
        out.append("### " + head)
        out.append("")
        for p in paras:
            out.append(p)
            out.append("")
    return "\n".join(out).rstrip("\n")


def patch_md():
    with open(MD, "r", encoding="utf-8") as f:
        text = f.read()
    start = text.index("### 2.1 研究队列与数据来源")
    end = text.index("---\n\n## 3. 结果")
    text = text[:start] + md_block() + "\n\n" + text[end:]
    with open(MD, "w", encoding="utf-8") as f:
        f.write(text)
    print("MD patched")


def _strip_runs(p):
    for r in list(p.runs):
        r._element.getparent().remove(r._element)


def build_body(tpl, text):
    """按 **粗体** 切分，复制模板 run 的 rPr。"""
    el = copy.deepcopy(tpl._element)
    p = Paragraph(el, tpl._parent)
    ref_rpr = None
    if tpl.runs:
        ref_rpr = copy.deepcopy(tpl.runs[0]._element.get_or_add_rPr())
    _strip_runs(p)
    parts = re.split(r"\*\*(.+?)\*\*", text)
    for i, part in enumerate(parts):
        if part == "":
            continue
        bold = (i % 2 == 1)
        run = p.add_run(part)
        if ref_rpr is not None:
            run._element.insert(0, copy.deepcopy(ref_rpr))
        if bold:
            run.bold = True
    return p


def build_head(tpl, text):
    el = copy.deepcopy(tpl._element)
    p = Paragraph(el, tpl._parent)
    _strip_runs(p)
    r = p.add_run(text)
    return p


def patch_docx():
    d = Document(DOCX)
    ps = d.paragraphs
    i2 = next(i for i, p in enumerate(ps) if p.text.strip() == "2. 材料与方法")
    i3 = next(i for i, p in enumerate(ps) if p.text.strip() == "3. 结果")
    head_tpl = next(p for p in ps[i2:i3] if p.style.name.startswith("Heading"))
    body_tpl = next(p for p in ps[i2:i3] if p.style.name == "Normal" and p.text.startswith("本研究为基于公开数据集"))

    anchor = ps[i2]
    # 删除第 2 部分原有内容
    for p in ps[i2 + 1:i3]:
        p._element.getparent().remove(p._element)

    cur = anchor._element
    for head, paras in S:
        hp = build_head(head_tpl, head)
        cur.addnext(hp._element)
        cur = hp._element
        for t in paras:
            bp = build_body(body_tpl, t)
            cur.addnext(bp._element)
            cur = bp._element

    d.save(DOCX)
    print("DOCX patched")


if __name__ == "__main__":
    patch_md()
    patch_docx()
