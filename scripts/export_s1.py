"""导出补充表 S1：通路程序基因清单 + 单细胞注释 marker。"""
import sys; sys.path.insert(0, "pipelines"); import _bootstrap
from pathlib import Path
import pandas as pd
from bladder_ici.features.gene_sets import GENE_SETS, CELL_MARKERS

rows = []
for name, genes in GENE_SETS.items():
    rows.append({"类别": "通路程序（ssGSEA 输入）", "名称": name,
                 "基因数": len(genes), "基因列表": ", ".join(genes)})
rows.append({"类别": "综合分（由上述程序衍生）", "名称": "resistance_score",
             "基因数": "—", "基因列表": "取 myeloid、fibroblast_caf、endothelial、immune_exclusion 四个程序的均值，再减去 immune_effector 与 apm 的均值（mean 合成，见 configs/config.yaml）"})
rows.append({"类别": "综合分（由上述程序衍生）", "名称": "response_score",
             "基因数": "—", "基因列表": "取 immune_effector、apm、tcell_inflamed 三个程序的均值"})
for name, genes in CELL_MARKERS.items():
    rows.append({"类别": "单细胞注释 marker", "名称": name,
                 "基因数": len(genes), "基因列表": ", ".join(genes)})
df = pd.DataFrame(rows)
out = Path("results/metrics/Supplementary_Table_S1_gene_sets.csv")
df.to_csv(out, index=False, encoding="utf-8-sig")
print("saved", out, "rows", len(df))
print(df[["类别", "名称", "基因数"]].to_string(index=False))
