"""知识引导的通路/细胞类型基因集（计划书表6：ImmPort / MSigDB Hallmark / 经典 marker）。

说明：以下为公开文献中广泛使用的 marker 基因列表，作为先验知识固化于代码，
用于 ssGSEA 打分。它们是建模的输入先验，不是实验结果；具体基因可在
configs/config.yaml 或本文件中按需扩展。
"""
from __future__ import annotations

from typing import Dict, List

# ---- 免疫与肿瘤微环境程序（主特征块）----
GENE_SETS: Dict[str, List[str]] = {
    # 免疫效应 / 细胞毒性（应答相关，应在应答者中升高）
    "immune_effector": [
        "IFNG", "GZMA", "GZMB", "GZMK", "PRF1", "NKG7", "GNLY",
        "CXCL9", "CXCL10", "CD8A", "CD3D", "CD3E", "EOMES", "TBX21", "STAT1",
    ],
    # 抗原加工与呈递 APM（应答相关）
    "apm": [
        "B2M", "HLA-A", "HLA-B", "HLA-C", "HLA-E", "TAP1", "TAP2", "TAPBP",
        "PSMB8", "PSMB9", "NLRC5", "RFX5", "HLA-DRA", "HLA-DRB1", "HLA-DPA1",
    ],
    # 免疫检查点（应答/耐药双相，作为独立程序）
    "checkpoint": [
        "PDCD1", "CD274", "PDCD1LG2", "CTLA4", "LAG3", "HAVCR2", "TIGIT",
        "IDO1", "VTCN1", "BTLA", "CD276", "TNFRSF9",
    ],
    # 髓系 / SPP1+ 巨噬细胞（耐药相关；计划书重点）
    "myeloid": [
        "SPP1", "CD163", "MRC1", "MSR1", "CD68", "CSF1R", "CCL2", "CX3CR1",
        "ITGAM", "C1QA", "C1QB", "MARCO", "TREM2", "APOE",
    ],
    # 癌相关成纤维细胞 CAF / 间质（耐药相关；免疫排除轴）
    "fibroblast_caf": [
        "COL1A1", "COL1A2", "COL3A1", "ACTA2", "FAP", "PDGFRA", "PDGFRB",
        "THY1", "PDPN", "POSTN", "FN1", "VIM", "TAGLN", "MMP2", "MMP9",
    ],
    # 内皮（耐药相关；屏障轴）
    "endothelial": [
        "PECAM1", "CDH5", "VWF", "CLDN5", "FLT1", "KDR", "ENG", "ESAM", "PLVAP",
    ],
    # 免疫排除 / TGF-β 屏障程序（计划书：CAF/TGF-β/内皮 免疫排除轴）
    "immune_exclusion": [
        "TGFB1", "TGFBR2", "SMAD3", "SMAD4", "COL3A1", "COL4A1", "MMP2", "MMP9",
        "VEGFA", "CCL2", "CXCL12", "ITGB1", "LAMA4", "ANGPT2",
    ],
    # T 细胞炎症 signature（IFN-γ 响应，常用 ICI 预测标志）
    "tcell_inflamed": [
        "IFNG", "STAT1", "CXCL9", "CXCL10", "CXCL11", "HLA-DRA", "IDO1",
        "PRF1", "GZMA", "GZMB", "CD8A", "CD274", "LAG3", "TIGIT",
    ],
    # 细胞周期 / 增殖（预后参考）
    "proliferation": [
        "MKI67", "PCNA", "CCNB1", "CCND1", "CDK1", "CDK4", "E2F1", "MYC",
        "TK1", "TYMS", "RRM2", "MCM6",
    ],
}

# 单细胞注释 marker（步骤 5 细胞类型注释用）
CELL_MARKERS: Dict[str, List[str]] = {
    "T_cell": ["CD3D", "CD3E", "CD8A", "CD4", "TRAC"],
    "B_cell": ["CD79A", "CD79B", "MS4A1", "CD19", "IGHD"],
    "Plasma": ["MZB1", "JCHAIN", "IGHG1", "XBP1"],
    "NK_cell": ["NCAM1", "NKG7", "GNLY", "KLRD1", "FCGR3A"],
    "Macrophage": ["CD68", "CD163", "MRC1", "CSF1R", "C1QA"],
    "SPP1_macrophage": ["SPP1", "CD163", "MRC1", "TREM2", "APOE"],
    "Dendritic": ["ITGAX", "CD1C", "CLEC9A", "BATF3", "IRF8"],
    "Mast": ["TPSAB1", "KIT", "CPA3", "MS4A2"],
    "Neutrophil": ["FCGR3B", "CSF3R", "S100A8", "S100A9", "CXCR2"],
    "CAF": ["FAP", "PDPN", "THY1", "COL1A1", "ACTA2", "PDGFRA"],
    "Endothelial": ["PECAM1", "CDH5", "VWF", "CLDN5", "FLT1"],
    "Epithelial_tumor": ["EPCAM", "KRT8", "KRT18", "KRT19", "KRT5", "KRT6A"],
    "Smooth_muscle": ["ACTA2", "TAGLN", "TPM2", "MYL9", "CNN1"],
}


def available_gene_set(name: str, genes: List[str]) -> List[str]:
    """返回基因集中在给定基因列表里实际存在的基因。"""
    gs = GENE_SETS.get(name, CELL_MARKERS.get(name, []))
    present = [g for g in gs if g in set(genes)]
    return present


def list_gene_sets() -> List[str]:
    return list(GENE_SETS.keys())
