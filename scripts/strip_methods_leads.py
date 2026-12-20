# -*- coding: utf-8 -*-
"""删除方法节段首加粗提示词，并替换为润色后的整段文本。"""
import sys
from docx import Document

path = sys.argv[1]
doc = Document(path)

PAIRS = []

PAIRS.append((
 '预处理流程。 ',
 'bulk 队列的表达矩阵按统一流程处理：基因符号大写、按 symbol 去重（重复基因取均值），再换算为 log2(CPM+1)，以消除不同定量流程造成的尺度差异（IMvigor210 为 RNA-seq counts，GSE176307 为 salmon 定量 TPM，GSE328930 为 counts），使后续通路打分与建模处于同一尺度。单细胞与空间数据不做这一换算：前者用 scanpy 单独质控与标准化（见 2.7），后者直接对 GSE171351 提供的合并 h5ad 对象打分（见 2.8）。'))

PAIRS.append((
 '训练队列。 ',
 '建模仅使用 IMvigor210（atezolizumab 治疗的晚期 UC II 期试验；n=348，298 例可评估，应答率 22.8%）。表达矩阵取自 IMvigor210CoreBiologies R 数据包的计数矩阵，TMB、PD-L1 IC/TC 与新抗原负荷等生物标志物及临床变量取自配套临床表[3, 8]。这是全部数据中唯一同时具备临床、生物标志物与转录组三类字段的队列，建模与内部验证因此都在其内部完成。'))

PAIRS.append((
 '特征与模型。 ',
 '按模态拆分特征并逐级组合，构造四类模型用于特征消融：① clinical_only（21 特征，含年龄、性别、ECOG、吸烟史、既往 BCG、既往铂类、转移部位与免疫表型等）；② biomarkers_only（7 特征，含 TMB、PD-L1 IC、PD-L1 TC 与新抗原负荷等）；③ pathway_only（11 特征，即 2.2 的 ssGSEA 通路程序分）；④ full_model（39 特征，三模态拼接）；另设 clinical+biomarkers（28 特征）作为不含转录组的简约对照。full_model 与 28 维多模态组合用 LightGBM 拟合[9]，三个单模态模型用逻辑回归作为可解释基线，实现均基于 scikit-learn[10]，并以 class_weight=balanced 处理 22.8% 的类别不平衡。'))

PAIRS.append((
 '验证与校准。 ',
 '性能用患者级嵌套 5×5 交叉验证评估：外层 5 折给出评估结果，内层 5 折用于调参，同一患者的多个样本不会落入不同折，以免患者内重复样本带来乐观偏倚；评估一律基于折外（OOF）预测概率。AUC 与 AP 的 95% 置信区间由 1000 次 Bootstrap 重采样给出。概率校准采用 Platt/isotonic 校准，报告 Brier 评分、Brier skill score、校准斜率、期望校准误差（ECE）与 Hosmer–Lemeshow 检验。'))

PAIRS.append((
 '主模型定位。 ',
 '主模型按三条准则选定：覆盖全部可评估模态；能在两个同癌种外部队列上完成验证与偏差归因；便于与机制及可解释性分析对接。据此取 full_model（39 特征）为主模型。特征消融中更简的 clinical+biomarkers（28 特征）判别力数值反而略高（AUC 0.764 vs 0.755）、校准也更好（补充表 S7），但两者差异不显著（DeLong p=0.880）。仍取 full_model，是因为全部外部验证与偏差归因都在这两套特征口径上完成，而外部队列可获得的字段也只支持这两种检验，改以最简模型为主模型会使主模型失去外部验证。本文并列报告两者的判别力与校准，不主张 full_model 性能更优；若以简约性为先，clinical+biomarkers 是可替代的选择（见 4.5 第 1 条）。主模型的可靠性另受样本量约束：训练集 68 个事件对应 39 个特征，EPV≈1.7，过拟合风险不容忽视；校准斜率 0.633 与 HL 检验 p=0.040 也提示概率偏于自信，部署前须在外部数据上重新校准。'))

PAIRS.append((
 '统计假设与实现细节。 ',
 '① Bootstrap 95% CI 基于 OOF 预测概率向量有放回重采样 1000 次；OOF 预测本身来自嵌套交叉验证，重采样是在给定折划分下对患者重抽样，反映的是患者抽样不确定性，未单独计入折划分本身带来的变异（本研究未重复嵌套 CV 以估计该成分），故 CI 可能略窄，正文据此对组间差异幅度保持保守解读，不以下限是否排除 0.5 作为唯一判据；② DeLong 检验假设观测相互独立，在交叉验证的配对 OOF 预测下仅近似成立，其 p 值用于模型间相对比较时可能略偏乐观，解读须结合效应量（ΔAUC）与置信区间；③ 连续 NRI 在小样本 OOF 下已知易膨胀，仅作参考，增量判据以 DeLong 与 IDI 为主。'))

PAIRS.append((
 '软件与可复现性。 ',
 '全部分析基于 Python 3.12，关键依赖及版本：lightgbm 4.7.0、scikit-learn 1.10.0、lifelines 0.30.3、pycombat 0.20、scanpy 1.12.6、anndata 0.13.5、numpy 2.2.6、pandas 3.1.2、scipy 1.14.0、statsmodels 0.15.0、matplotlib 3.11.2（完整版本与环境文件见仓库 requirements.txt / environment.yml）。所有代码与配置文件已公开于 GitHub 仓库（https://github.com/worldbmw/bladder-ici-response-prediction），并已提交 Zenodo 归档，DOI 待分配后补入（见数据可得性声明）；嵌套交叉验证划分、Bootstrap、Leiden 聚类与 PCA 等步骤的随机种子均固定于配置文件并随代码公开，处理后表达矩阵与 ssGSEA 通路分矩阵随代码归档。本轮审稿补充分析（各模型校准指标、交叉拟合校准后 DCA、亚组 Bootstrap CI）由 scripts/run_review_round2.py 实现，均在已保存的 OOF 预测上完成、不重训模型，输出文件与正文引用一一对应。'))

hit = {k: 0 for k, _ in PAIRS}
for p in doc.paragraphs:
    t = p.text
    for old, new in PAIRS:
        if t.startswith(old):
            runs = [r for r in p.runs if r.text]
            assert runs, 'no runs'
            runs[-1].text = new
            for r in runs[:-1]:
                r.text = ''
            hit[old] += 1
            break

for k, v in hit.items():
    assert v == 1, (k, v)
    print('ok %r' % k)

doc.save(path)
