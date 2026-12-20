# -*- coding: utf-8 -*-
"""校验去卷积：各谱系比例 应与 bulk 中对应 lineage marker 表达显著正相关。"""
import sys
from pathlib import Path
ROOT=Path(r"g:\predict\bladder-ici-response-prediction")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/"src"))
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy.stats import spearmanr

frac=pd.read_csv(ROOT/"results"/"metrics"/"deconvolution_fractions.csv")
frac["patient_id"]=frac["patient_id"].map(lambda x: str(int(float(x))))
frac=frac.drop_duplicates(subset="patient_id", keep="first")
bulk=pd.read_csv(ROOT/"data"/"raw"/"IMvigor210"/"expression.csv", index_col=0)
bulk.index=bulk.index.astype(str)
bulk.columns=bulk.columns.astype(str)
bulk=bulk.loc[:, ~bulk.columns.duplicated()]
# bulk log2(CPM+1)
tot=bulk.sum(axis=0)
blog=np.log2(bulk.div(tot,axis=1)*1e6 + 1.0)

MARKERS={
 "epithelial_frac":["EPCAM","KRT8","KRT18","KRT19","KRT5"],
 "myeloid_frac":["CD68","CD163","SPP1","TREM2","CSF1R","MRC1"],
 "lymphoid_frac":["CD3D","CD3E","CD8A","CD4","TRAC","NKG7"],
}
print("=== fractions 分布 ===")
print(frac[["myeloid_frac","epithelial_frac","lymphoid_frac"]].describe().to_string())
print("\n=== 各比例 vs lineage marker (Spearman) ===")
common=frac.set_index("patient_id").index.intersection(blog.columns)
F=frac.set_index("patient_id").loc[common]
B=blog[common]
for col,genes in MARKERS.items():
    print(f"\n[{col}]")
    for g in genes:
        if g not in B.index:
            print(f"  {g}: 不在 bulk"); continue
        rho,p=spearmanr(F[col], B.loc[g])
        print(f"  {g:8s} rho={rho:+.3f} p={p:.2e}")
# 平均 marker 得分 vs 比例
print("\n=== 各比例 vs 该谱系 marker 均值 ===")
for col,genes in MARKERS.items():
    avail=[g for g in genes if g in B.index]
    score=B.loc[avail].mean(axis=0)
    rho,p=spearmanr(F[col], score)
    print(f"  {col}: mean({','.join(avail)}) rho={rho:+.3f} p={p:.2e}")
