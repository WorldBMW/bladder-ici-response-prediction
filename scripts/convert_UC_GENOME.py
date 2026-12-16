"""转换 UC_GENOME（cBioPortal，external_survival）到标准格式。

输入:
  data_RNA_Seq_v2_mRNA_median_Zscores.txt  (首列 Entrez_Gene_Id，无 Hugo_Symbol)
  data_clinical_patient.txt                (SURVIVAL_STATUS / SURVIVAL_TIME)
  data_clinical_sample.txt                 (SAMPLE_ID -> PATIENT_ID)
  借助 TCGA_BLCA/data_mrna_seq_v2_rsem.txt 的 Hugo<->Entrez 映射把 Entrez 转 symbol
输出:
  expression.csv / labels.csv / clinical.csv
"""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "UC_GENOME"


def read_cbio(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    header_idx = next(i for i, ln in enumerate(lines[:10]) if not ln.startswith("#"))
    return pd.read_csv(path, sep="\t", skiprows=header_idx, comment="#", low_memory=False)


def pid_number(x):
    m = re.search(r"(\d+)", str(x))
    return m.group(1) if m else None


# ---------- 1. 构建 Entrez -> Hugo 映射（来自 TCGA_BLCA）----------
print("[1] building Entrez->Hugo map from TCGA_BLCA ...")
tcga = pd.read_csv(ROOT / "data" / "raw" / "TCGA_BLCA" / "data_mrna_seq_v2_rsem.txt",
                   sep="\t", usecols=["Hugo_Symbol", "Entrez_Gene_Id"], low_memory=False)
tcga = tcga.dropna(subset=["Entrez_Gene_Id", "Hugo_Symbol"])
tcga["Entrez_Gene_Id"] = pd.to_numeric(tcga["Entrez_Gene_Id"], errors="coerce")
tcga = tcga.dropna(subset=["Entrez_Gene_Id"])
tcga["Entrez_Gene_Id"] = tcga["Entrez_Gene_Id"].astype(int)
entrez2hugo = tcga.drop_duplicates("Entrez_Gene_Id").set_index("Entrez_Gene_Id")["Hugo_Symbol"].to_dict()
print(f"  map size: {len(entrez2hugo)}")

# ---------- 2. 表达矩阵 ----------
print("[2] reading UC_GENOME zscore ...")
z = pd.read_csv(RAW / "data_RNA_Seq_v2_mRNA_median_Zscores.txt", sep="\t", low_memory=False)
gene_col = z.columns[0]  # Entrez_Gene_Id
sample_cols = list(z.columns[1:])
print(f"  raw: {z.shape}, gene_col='{gene_col}', n_samples={len(sample_cols)}")
z[gene_col] = pd.to_numeric(z[gene_col], errors="coerce")
z = z.dropna(subset=[gene_col])
z[gene_col] = z[gene_col].astype(int)
# 映射 Entrez -> Hugo；未命中保留 Entrez ID 字符串
z["symbol"] = z[gene_col].map(entrez2hugo)
unmapped = z["symbol"].isna().sum()
print(f"  mapped: {(z['symbol'].notna()).sum()}/{len(z)} | unmapped(use Entrez): {unmapped}")
z.loc[z["symbol"].isna(), "symbol"] = z.loc[z["symbol"].isna(), gene_col].astype(str)

expr = z.set_index("symbol")[sample_cols]
expr.index = [str(s).upper().strip() for s in expr.index]
expr = expr.groupby(level=0).mean()
# patient_id = 样本名中的数字 (e.g. 8919-TUMOR -> 8919)
expr.columns = [pid_number(c) for c in expr.columns]
expr = expr.T.groupby(level=0).mean().T  # 同患者多样本均值
print(f"  expr final: {expr.shape}")

# ---------- 3. 临床 / 生存 ----------
print("[3] reading clinical ...")
cpat = read_cbio(RAW / "data_clinical_patient.txt")
csamp = read_cbio(RAW / "data_clinical_sample.txt")
cpat["patient_id"] = cpat["PATIENT_ID"].map(pid_number)
csamp["patient_id"] = csamp["PATIENT_ID"].map(pid_number)
print("  SURVIVAL_STATUS values:", cpat["SURVIVAL_STATUS"].dropna().unique()[:6])
print("  SURVIVAL_TIME non-null:", cpat["SURVIVAL_TIME"].notna().sum(), "/", len(cpat))

labels = pd.DataFrame({"patient_id": cpat["patient_id"].values})
labels["response"] = np.nan
labels["os_months"] = pd.to_numeric(cpat["SURVIVAL_TIME"], errors="coerce").values


def map_event(v):
    if pd.isna(v):
        return np.nan
    s = str(v).strip().upper()
    if s == "DEAD":
        return 1
    if s == "ALIVE":
        return 0
    return np.nan  # Unknown -> NaN


labels["os_event"] = cpat["SURVIVAL_STATUS"].map(map_event).values
print("  os_months non-null:", labels["os_months"].notna().sum(),
      "| os_event non-null:", labels["os_event"].notna().sum())

# clinical 协变量
clin = cpat[["patient_id"]].copy()
for src, dst in [("SEX", "sex"), ("AGE_AT_DIAGNOSIS", "age"), ("RACE", "race"),
                 ("SMOKING_STATUS", "smoking"), ("BASELINE_ECOG", "ecog")]:
    if src in cpat.columns:
        clin[dst] = cpat[src].values

# ---------- 4. 取交集 ----------
expr_patients = set(expr.columns)
common = sorted(expr_patients & set(labels["patient_id"].dropna()))
print(f"  expr patients={len(expr_patients)}, clinical={labels['patient_id'].notna().sum()}, common={len(common)}")
expr_out = expr[common]
labels_out = labels[labels["patient_id"].isin(common)].drop_duplicates("patient_id")
labels_out = labels_out.set_index("patient_id").loc[common].reset_index()
clin_out = clin[clin["patient_id"].isin(common)].drop_duplicates("patient_id")
clin_out = clin_out.set_index("patient_id").reindex(common).reset_index()

# ---------- 5. 写出 ----------
expr_out.index.name = "Gene"
expr_out.to_csv(RAW / "expression.csv")
labels_out.to_csv(RAW / "labels.csv", index=False)
clin_out.to_csv(RAW / "clinical.csv", index=False)

print("\n=== UC_GENOME done ===")
print("expression.csv:", expr_out.shape)
print("labels.csv:", labels_out.shape, "| os_months non-null:", labels_out["os_months"].notna().sum(),
      "| os_event non-null:", labels_out["os_event"].notna().sum())
print("clinical.csv:", clin_out.shape)
