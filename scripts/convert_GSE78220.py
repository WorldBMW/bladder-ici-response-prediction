"""转换 GSE78220（黑色素瘤 ICB 队列，cross_cancer）到标准格式。

输入:
  data/raw/GSE78220/GSE78220_PatientFPKM.xlsx      (FPKM 表达矩阵)
  data/raw/GSE78220/GSE78220_series_matrix.txt.gz  (表型/应答)
输出:
  expression.csv / labels.csv / clinical.csv
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd

from geo_parse import load_series_matrix

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "GSE78220"
RAW.mkdir(parents=True, exist_ok=True)

# ---------- 1. 表达矩阵 ----------
print("[1] reading FPKM xlsx ...")
df = pd.read_excel(RAW / "GSE78220_PatientFPKM.xlsx", sheet_name="FPKM")
gene_col = df.columns[0]
sample_cols = [c for c in df.columns if c != gene_col]
print(f"  raw: {df.shape}, gene_col='{gene_col}', n_samples={len(sample_cols)}")
expr = df.set_index(gene_col)
expr.index = [str(g).upper().strip() for g in expr.index]
# 去重基因（取均值）
expr = expr.groupby(level=0).mean()
# log2(FPKM+1)
expr = np.log2(expr.astype(float) + 1.0)
print(f"  expr after dedupe+log2: {expr.shape}, max={expr.max().max():.3f}")

# ---------- 2. 应答标签 ----------
print("[2] parsing series_matrix response ...")
gsms, fields, chars = load_series_matrix(RAW / "GSE78220_series_matrix.txt.gz")
titles = fields.get("title", [])
sources = fields.get("source_name_ch1", [])
# GSM -> title(PtN) -> response
rows = []
for gsm, t, src in zip(gsms, titles, sources):
    pt = t  # e.g. "Pt1"
    # response mapping
    s = src.lower()
    if "complete response" in s or "partial response" in s:
        resp = 1
    elif "progressive disease" in s:
        resp = 0
    else:
        resp = np.nan
    rows.append((pt, src, resp))
pheno = pd.DataFrame(rows, columns=["pt", "source_name", "response"], index=gsms)
print("  response dist:\n", pheno["response"].value_counts(dropna=False))

# 表达列名形如 "Pt1.baseline"；pheno pt 形如 "Pt1" → 匹配
# 构造 pt -> patient_id(expr col) 映射
pid_map = {}
for c in expr.columns:
    base = str(c).replace(".baseline", "")
    pid_map[base] = c
pheno["patient_id"] = pheno["pt"].map(pid_map)
missing = pheno["patient_id"].isna().sum()
print(f"  pt->expr col matched: {pheno['patient_id'].notna().sum()}/{len(pheno)} (missing={missing})")
if missing:
    print("  unmatched pts:", pheno.loc[pheno["patient_id"].isna(), "pt"].tolist())

# 取交集
pheno_ok = pheno.dropna(subset=["patient_id"]).copy()
expr_cols = pheno_ok["patient_id"].tolist()
expr_out = expr[expr_cols].copy()
print(f"  final expr (intersection): {expr_out.shape}")

# ---------- 3. 写出 ----------
expr_out.index.name = "Gene"
expr_out.to_csv(RAW / "expression.csv")

labels = pd.DataFrame({
    "patient_id": pheno_ok["patient_id"].values,
    "response": pd.to_numeric(pheno_ok["response"], errors="coerce").values,
})
labels.to_csv(RAW / "labels.csv", index=False)

clinical = pd.DataFrame({
    "patient_id": pheno_ok["patient_id"].values,
    "source_name": pheno_ok["source_name"].values,
})
clinical.to_csv(RAW / "clinical.csv", index=False)

print("\n=== GSE78220 done ===")
print("expression.csv:", expr_out.shape)
print("labels.csv:", labels.shape, "| response non-null:", labels["response"].notna().sum())
print("  responders(1):", int((labels["response"] == 1).sum()), "| non-responders(0):", int((labels["response"] == 0).sum()))
