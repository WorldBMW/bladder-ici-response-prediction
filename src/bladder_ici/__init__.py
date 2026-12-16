"""bladder_ici：膀胱癌免疫治疗应答预测可复现实验流程。

模块划分对应计划书 3.3 节的实验步骤：
  data        — 步骤 0/1：数据治理与应答队列准备
  features    — 步骤 2：知识引导通路/程序特征
  models      — 步骤 2/3：应答分类、生存 Cox、概率校准
  evaluation  — 步骤 7：嵌套 CV、Bootstrap CI、NRI/IDI、DCA
  analysis    — 步骤 4：跨模态关联、亚组分析、多重检验校正
  viz         — 图表输出
  singlecell  — 步骤 5：单细胞机制层（随机基因集阴性对照）
  spatial     — 步骤 6：空间生态位层（toroidal 置换对照）
"""
from .config import Config, load_config, PROJECT_ROOT

__version__ = "0.1.0"

__all__ = ["Config", "load_config", "PROJECT_ROOT", "__version__"]
