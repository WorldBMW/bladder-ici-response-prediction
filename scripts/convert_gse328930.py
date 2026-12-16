"""将 GSE328930 (DUTRENEO, 前瞻性 MIBC 新辅助 ICI 试验) 转为项目标准格式。
来源：GEO 公开 FTP（无访问限制）。
- expression.csv: 行=基因符号(大写), 列=样本ID
- labels.csv: patient_id, response(1=pCR/pPR, 0=No response; No surgery→NaN 自动剔除),
              os_months=NaN, os_event=NaN
- clinical.csv: patient_id, group(HOT-ICI/HOT-NAC/COLD-NAC)
"""
from __future__ import annotations
import gzip
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "GSE328930"
DST = SRC  # 标准格式就放在同目录
DST.mkdir(parents=True, exist_ok=True)

counts_path = SRC / "GSE328930_counts.tsv.gz"
meta_path = SRC / "GSE328930_metadata.tsv.gz"

# ---- counts ----
df = pd.read_csv(counts_path, sep="\t")
gene_col = df.columns[0]
df[gene_col] = df[gene_col].astype(str).str.upper()
# 去重基因（同名取均值，保持表达量尺度）
df = df.groupby(gene_col, as_index=True).mean(numeric_only=True)
df = df.reset_index().rename(columns={gene_col: ""})
# 列名即样本ID，已为字符串
sample_cols = [c for c in df.columns if c != ""]
df.columns = [""] + sample_cols
df.to_csv(DST / "expression.csv", index=False)
print("expression.csv:", df.shape, "| genes:", df.shape[0], "| samples:", len(sample_cols))

# ---- metadata → labels + clinical ----
md = pd.read_csv(meta_path, sep="\t")
md = md.rename(columns={"ID": "patient_id", "Group": "group",
                        "Pathological_response": "path_resp"})
md["patient_id"] = md["patient_id"].astype(str)
resp_map = {
    "Pathological complete response": 1,
    "Pathological partial response": 1,
    "No response": 0,
    "No surgery": np.nan,
}
md["response"] = md["path_resp"].map(resp_map)
labels = md[["patient_id", "response"]].copy()
labels["os_months"] = np.nan
labels["os_event"] = np.nan
labels.to_csv(DST / "labels.csv", index=False)

clin = md[["patient_id", "group", "path_resp"]].copy()
clin.to_csv(DST / "clinical.csv", index=False)

print("labels.csv:", labels.shape,
      "| evaluable(response non-null):", int(labels["response"].notna().sum()))
print("  by group & response:")
print(clin.assign(response=labels["response"].values).dropna(subset=["response"])
      .groupby(["group", "response"]).size().to_string())
print("DONE -> standard format at", DST)
