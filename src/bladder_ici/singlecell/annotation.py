"""单细胞注释与恶性细胞识别（计划书步骤 5）。

依赖 scanpy / infercnv，属可选重依赖；未安装时给出明确指引，不影响主流程。
真实数据落地后在此扩展。
"""
from __future__ import annotations

from typing import Dict, List, Optional


def _require_scanpy():
    try:
        import scanpy as sc  # noqa: F401
        return sc
    except ImportError as e:
        raise RuntimeError(
            "单细胞分析需安装 scanpy：pip install scanpy；并将 h5ad/mtx 数据放入 "
            "data/raw/scRNA/。本步骤为机制解释层，不影响应答建模主流程。") from e


def annotate_cell_types(adata_path: str, markers: Optional[Dict[str, List[str]]] = None):
    """基于 marker 基因做细胞类型注释（需 scanpy）。"""
    sc = _require_scanpy()
    from ..features.gene_sets import CELL_MARKERS
    markers = markers or CELL_MARKERS
    adata = sc.read_h5ad(adata_path)
    # 使用 scanpy 的 score_genes 对每个 marker 集打分，取最大者
    import pandas as pd
    scores = {}
    for ct, genes in markers.items():
        present = [g for g in genes if g in adata.var_names]
        if len(present) < 2:
            continue
        sc.tl.score_genes(adata, present, score_name=f"score_{ct}", use_raw=False)
        scores[ct] = adata.obs[f"score_{ct}"]
    score_df = pd.DataFrame(scores)
    adata.obs["cell_type"] = score_df.idxmax(axis=1).where(score_df.max(axis=1) > 0, "unknown")
    return adata


def infercnv_malignant(adata_path: str, reference: Optional[List[str]] = None):
    """inferCNV 恶性细胞识别（需安装 infercnvpy / R infercnv）。"""
    try:
        import infercnvpy as cnv  # noqa: F401
    except ImportError as e:
        raise RuntimeError("需安装 infercnvpy：pip install infercnvpy") from e
    raise NotImplementedError("inferCNV 流程需按真实数据配置参考群体，落地后补充。")
