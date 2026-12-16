"""转换 TCGA_BLCA（cBioPortal 转录组 + 临床）到标准格式。

输入:
  data_mrna_seq_v2_rsem.txt      (Hugo_Symbol + Entrez_Gene_Id + 样本barcode, RSEM counts)
  data_clinical_patient.txt      (含 OS_MONTHS / OS_STATUS)
  data_clinical_sample.txt       (SAMPLE_ID -> PATIENT_ID, 含 TMB_NONSYNONYMOUS)
输出:
  expression.csv / labels.csv / clinical.csv / biomarkers.csv
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "TCGA_BLCA"


def read_cbio(path):
    """读取 cBioPortal 临床文件，跳过 # 注释行。"""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    header_idx = next(i for i, ln in enumerate(lines[:10]) if not ln.startswith("#"))
    return pd.read_csv(path, sep="\t", skiprows=header_idx, comment="#", low_memory=False)


# ---------- 1. 表达矩阵 ----------
print("[1] reading mrna RSEM ...")
mrna = pd.read_csv(RAW / "data_mrna_seq_v2_rsem.txt", sep="\t", low_memory=False)
print(f"  raw cols[:3]: {list(mrna.columns)[:3]}, total cols={len(mrna.columns)}")
# 前两列通常是 Hugo_Symbol, Entrez_Gene_Id
if mrna.columns[1] in ("Entrez_Gene_Id", "Entrez_Gene_ID"):
    gene_col = "Hugo_Symbol"
    sample_cols = list(mrna.columns[2:])
else:
    gene_col = mrna.columns[0]
    sample_cols = list(mrna.columns[1:])
expr = mrna.set_index(gene_col)[sample_cols]
expr.index = [str(g).upper().strip() for g in expr.index]

# 过滤肿瘤样本：barcode sample type 01~09
def sample_type(bc):
    parts = str(bc).split("-")
    return parts[3][:2] if len(parts) > 3 else None

keep = []
for c in expr.columns:
    st = sample_type(c)
    if st is not None and st.isdigit() and 1 <= int(st) <= 9:
        keep.append(c)
expr = expr[keep]
print(f"  tumor samples: {len(keep)}")

# patient_id = barcode 前 12 位
def to_pid(bc):
    return "-".join(str(bc).split("-")[:3])

expr.columns = [to_pid(c) for c in expr.columns]
# 同一患者多样本取均值（pandas 3.x groupby 无 axis，用转置）
expr = expr.T.groupby(level=0).mean().T
# 基因去重取均值
expr = expr.groupby(level=0).mean()
print(f"  expr final: {expr.shape}, max={expr.max().max():.1f} (loader will log2 if >50)")

# ---------- 2. 临床 ----------
print("[2] reading clinical ...")
cpat = read_cbio(RAW / "data_clinical_patient.txt")
csamp = read_cbio(RAW / "data_clinical_sample.txt")
print("  patient cols with OS:", [c for c in cpat.columns if "OS" in c.upper() or "DSS" in c.upper() or "DFS" in c.upper()])
print("  sample cols:", list(csamp.columns)[:8])

cpat = cpat.rename(columns={"PATIENT_ID": "patient_id"})
csamp = csamp.rename(columns={"PATIENT_ID": "patient_id"})
cpat["patient_id"] = cpat["patient_id"].astype(str)
csamp["patient_id"] = csamp["patient_id"].astype(str)

# OS
os_time_col = "OS_MONTHS" if "OS_MONTHS" in cpat.columns else None
os_stat_col = "OS_STATUS" if "OS_STATUS" in cpat.columns else None
print(f"  OS time col={os_time_col}, status col={os_stat_col}")
if os_stat_col:
    print("  OS_STATUS values:", cpat[os_stat_col].dropna().unique()[:6])


def map_event(v):
    if pd.isna(v):
        return np.nan
    s = str(v).strip().upper()
    if "DECEASED" in s or s == "DEAD" or s == "1" or s == "YES":
        return 1
    if "LIVING" in s or s == "ALIVE" or s == "0" or s == "NO":
        return 0
    return np.nan


labels = pd.DataFrame({"patient_id": cpat["patient_id"].values})
labels["response"] = np.nan  # TCGA 非免疫治疗队列，response 留空
labels["os_months"] = pd.to_numeric(cpat[os_time_col], errors="coerce").values if os_time_col else np.nan
labels["os_event"] = cpat[os_stat_col].map(map_event).values if os_stat_col else np.nan
print("  os_months non-null:", labels["os_months"].notna().sum(), "| os_event non-null:", labels["os_event"].notna().sum())

# ---------- 3. biomarkers (TMB) ----------
bio = pd.DataFrame({"patient_id": csamp["patient_id"].values})
if "TMB_NONSYNONYMOUS" in csamp.columns:
    bio["tmb"] = pd.to_numeric(csamp["TMB_NONSYNONYMOUS"], errors="coerce").values
    print("  TMB non-null:", bio["tmb"].notna().sum())
# 同患者多样本取均值
bio = bio.groupby("patient_id", as_index=False).mean()

# ---------- 4. clinical 协变量 ----------
clin_cols = ["patient_id"]
rename = {}
for src, dst in [("SEX", "sex"), ("AGE", "age"), ("RACE", "race"),
                 ("AJCC_PATHOLOGIC_TUMOR_STAGE", "stage"), ("SMOKING_PACK_YEARS", "smoking_pack_years")]:
    if src in cpat.columns:
        cpat = cpat.rename(columns={src: dst})
        clin_cols.append(dst)
clinical = cpat[[c for c in clin_cols if c in cpat.columns]].copy()
clinical["patient_id"] = clinical["patient_id"].astype(str)

# ---------- 5. 取交集 ----------
expr_patients = set(expr.columns)
common = sorted(expr_patients & set(labels["patient_id"]))
print(f"  expr patients={len(expr_patients)}, clinical patients={len(labels)}, common={len(common)}")
expr_out = expr[common]
labels_out = labels[labels["patient_id"].isin(common)].drop_duplicates("patient_id").set_index("patient_id").loc[common].reset_index()
clinical_out = clinical[clinical["patient_id"].isin(common)].drop_duplicates("patient_id")
clinical_out = clinical_out.set_index("patient_id").reindex(common).reset_index()
bio_out = bio[bio["patient_id"].isin(common)].drop_duplicates("patient_id")
bio_out = bio_out.set_index("patient_id").reindex(common).reset_index()

# ---------- 6. 写出 ----------
expr_out.index.name = "Gene"
expr_out.to_csv(RAW / "expression.csv")
labels_out.to_csv(RAW / "labels.csv", index=False)
clinical_out.to_csv(RAW / "clinical.csv", index=False)
bio_out.to_csv(RAW / "biomarkers.csv", index=False)

print("\n=== TCGA_BLCA done ===")
print("expression.csv:", expr_out.shape)
print("labels.csv:", labels_out.shape, "| os_months non-null:", labels_out["os_months"].notna().sum(),
      "| os_event non-null:", labels_out["os_event"].notna().sum())
print("clinical.csv:", clinical_out.shape, "| biomarkers.csv:", bio_out.shape)
