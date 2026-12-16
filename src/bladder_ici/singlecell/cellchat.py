"""细胞通讯推断（计划书步骤 5：CellChat / CellPhoneDB）。

这些工具主要在 R / Python 独立环境运行；此处提供调用接口与结果解析占位，
真实数据落地后对接。
"""
from __future__ import annotations

from typing import Optional


def run_cellchat(adata_path: str, output_dir: str, species: str = "human") -> None:
    raise RuntimeError(
        "CellChat 需在 R 环境运行（CellChat v2）。建议将 h5ad 导出为 10X 格式后，"
        "在 R 中执行 CellChat 流程，结果（配受体对、通讯概率）存为 CSV 放回 "
        "outputs/singlecell/ 供本项目解析与作图。")


def parse_cellchat_results(csv_path: str):
    import pandas as pd
    return pd.read_csv(csv_path)
