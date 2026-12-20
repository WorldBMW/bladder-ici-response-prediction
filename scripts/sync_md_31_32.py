# -*- coding: utf-8 -*-
"""同步 3.1/3.2 的修改进 md（段落 + 表 1）。"""
import shutil
from pathlib import Path

MD = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
shutil.copyfile(MD, str(MD) + '.bak_res31')
lines = MD.read_text(encoding='utf-8').split('\n')

P55 = ('本研究共整合 11 个公开数据集：应答预测训练用 IMvigor210（n=298 可评估）；外部应答验证用 GSE176307 与 GSE328930；'
       '跨癌种验证用 GSE78220；生存终点用 UC_GENOME、TCGA-BLCA 与 GSE32894；机制验证用 GSE135337（单细胞）与 GSE171351（空间），'
       '另以 GSE169379 与 GSE222315 两个单细胞队列对细胞类型定位做跨数据集复现。各队列的样本量、应答者数与用途见表 1。'
       '训练集应答率为 22.8%；外部队列中 GSE176307 为 18.4%（16/87），GSE328930（DUTRENEO 新辅助）为 52.4%（33/63），'
       '两者的差异与治疗线数和方案不同有关。')

P62 = ('在 IMvigor210 训练集（n=298）上，full_model（39 特征）的 OOF AUC 为 0.755（95% CI 0.686–0.817），'
       '平均精度（average precision，AP）为 0.509，AUC 高于三个单模态模型（图 2、表 2）。三个单模态模型的判别力呈明显梯度：')

P66 = ('按简约性原则并列报告的最简组合 clinical+biomarkers（28 特征）反而取得本队列最高 AUC'
       '（0.764，95% CI 0.700–0.827；AP 0.478），校准也优于 full_model（斜率 0.627 vs 0.633，ECE 0.052 vs 0.066，'
       'HL p=0.192 vs 0.040；补充表 S7）。也就是说，39 特征主模型额外引入的 11 个通路程序既没有提升判别力，也没有改善概率可靠性（见 3.3）。')

# 1-based 行号定位
assert '公开数据集' in lines[110], lines[110][:30]
lines[110] = P55
assert 'full_model（39 特征）取得 OOF' in lines[132], lines[132][:30]
lines[132] = P62
assert '按简约性原则并列报告的最简组合' in lines[137], lines[137][:30]
lines[137] = P66

# 表 1：样本量口径
for i, ln in enumerate(lines):
    if ln.startswith('| GSE176307 |'):
        lines[i] = ('| GSE176307 | 外部应答验证 | atezolizumab（晚期 UC） | 88 | 87 / 16 | RNA-seq（临床缺失） |')
    elif ln.startswith('| GSE328930'):
        lines[i] = ('| GSE328930（DUTRENEO） | 外部应答验证 | 新辅助 durvalumab+tremelimumab（MIBC） | 66 | 63 / 33 | RNA-seq + 临床 |')

# 表 1：在 GSE171351 行前插入两个单细胞复现行
idx = None
for i, ln in enumerate(lines):
    if ln.startswith('| GSE171351 |'):
        idx = i
        break
assert idx is not None
new_rows = [
    '| GSE169379 | 单细胞复现 | 膀胱癌 | 26 份样本 | — | scRNA-seq |',
    '| GSE222315 | 单细胞复现 | 膀胱癌 | 9 例肿瘤 + 4 例正常 | — | scRNA-seq |',
]
lines[idx:idx] = new_rows

MD.write_text('\n'.join(lines), encoding='utf-8')
print('md synced: 3 paragraphs + table1 rows')
