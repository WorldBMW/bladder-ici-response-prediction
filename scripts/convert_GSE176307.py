"""转换 GSE176307（转移性 UC ICB 队列，external_response）到标准格式。

输入:
  GSE176307_salmon_tpm_gene.matrix.tsv.gz              (TPM 表达矩阵, 行=gene, 列=RS-XXXX)
  GSE176307_BACI_Omniseq_Sample_Name_Key_...csv.gz     (RS-ID -> BACI ID 映射)
  GSE176307_series_matrix.txt.gz                       (表型: io.response / overall survival / tmb ...)
输出:
  expression.csv / labels.csv / clinical.csv / biomarkers.csv
"""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd

from geo_parse import load_series_matrix

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "GSE176307"

# ---------- 1. 表达矩阵 ----------
print("[1] reading TPM matrix ...")
tpm = pd.read_csv(RAW / "GSE176307_salmon_tpm_gene.matrix.tsv.gz", sep="\t", index_col=0)
print(f"  raw: {tpm.shape}, index name={tpm.index.name!r}, max={tpm.max().max():.2f}")
expr = np.log2(tpm.astype(float) + 1.0)
expr.index = [str(g).upper().strip() for g in expr.index]
expr = expr.groupby(level=0).mean()
print(f"  expr after dedupe+log2: {expr.shape}, max={expr.max().max():.3f}")

# ---------- 2. 样本 key: RS -> BACI ----------
print("[2] reading sample key ...")
key = pd.read_csv(RAW / "GSE176307_BACI_Omniseq_Sample_Name_Key_submitted_GEO_v2.csv.gz")
print("  key cols:", list(key.columns))
rs_col = [c for c in key.columns if "RS_ID" in c or "RS" in c][0]
baci_col = [c for c in key.columns if "Sample ID" in c or "BACI" in c][0]
print(f"  rs_col='{rs_col}', baci_col='{baci_col}'")
key[rs_col] = key[rs_col].astype(str).str.strip()
key[baci_col] = key[baci_col].astype(str).str.strip()
rs2baci = dict(zip(key[rs_col], key[baci_col]))
print(f"  key map size: {len(rs2baci)} (e.g. {list(rs2baci.items())[:2]})")

# ---------- 3. 表型 ----------
print("[3] parsing series_matrix phenotype ...")
gsms, fields, chars = load_series_matrix(RAW / "GSE176307_series_matrix.txt.gz")
titles = fields.get("title", [])

def extract_baci(s):
    m = re.search(r"(BACI\d+)", str(s))
    return m.group(1) if m else None

records = []
for gsm, t in zip(gsms, titles):
    baci = extract_baci(t)
    c = chars.get(gsm, {})
    resp_raw = c.get("io.response", None)
    rr = resp_raw.strip().upper() if resp_raw else None
    if rr in ("CR", "PR"):
        resp = 1
    elif rr in ("SD", "PD"):
        resp = 0
    else:
        resp = np.nan
    os_days = pd.to_numeric(c.get("overall survival", np.nan), errors="coerce")
    alive = c.get("alive", None)
    os_event = 0 if (alive and alive.strip().lower() == "yes") else (1 if (alive and alive.strip().lower() == "no") else np.nan)
    records.append({
        "patient_id": baci,
        "response": resp,
        "response_raw": resp_raw,
        "os_months": os_days / 30.44 if pd.notna(os_days) else np.nan,
        "os_event": os_event,
        "gender": c.get("gender", np.nan),
        "age": pd.to_numeric(c.get("age", np.nan), errors="coerce"),
        "ecog": c.get("ecog", np.nan),
        "smoking": c.get("smoking status", np.nan),
        "io_therapy": c.get("io.therapy", np.nan),
        "tmb": pd.to_numeric(c.get("tmb", np.nan), errors="coerce"),
        "tmb_interpretation": c.get("tmb.interpretation", np.nan),
        "fgfr_mutation": c.get("fgfr.mutation.yn", np.nan),
    })
pheno = pd.DataFrame(records, index=gsms)
print("  io.response values:", pheno["response_raw"].dropna().unique())
print("  response dist:\n", pheno["response"].value_counts(dropna=False))
print("  os_months non-null:", pheno["os_months"].notna().sum(), "| os_event non-null:", pheno["os_event"].notna().sum())
print("  BACI matched in pheno:", pheno["patient_id"].notna().sum(), "/", len(pheno))

# ---------- 4. 表达列 RS -> BACI，取交集 ----------
expr_cols_baci = [rs2baci.get(c) for c in expr.columns]
expr.columns = expr_cols_baci
n_kept = sum(c is not None for c in expr.columns)
print(f"  expr RS->BACI matched: {n_kept}/{len(expr.columns)}")
expr = expr.loc[:, [c is not None for c in expr.columns]]
expr = expr.T.groupby(level=0).mean().T

pheno_ok = pheno.dropna(subset=["patient_id"]).drop_duplicates("patient_id")
common = sorted(set(expr.columns) & set(pheno_ok["patient_id"]))
print(f"  expr patients={len(expr.columns)}, pheno patients={len(pheno_ok)}, common={len(common)}")
expr_out = expr[common]
ph = pheno_ok.set_index("patient_id").loc[common].reset_index()

labels = ph[["patient_id", "response", "os_months", "os_event"]].copy()
clinical = ph[["patient_id", "gender", "age", "ecog", "smoking", "io_therapy"]].copy()
biomarkers = ph[["patient_id", "tmb", "tmb_interpretation", "fgfr_mutation"]].copy()

# ---------- 5. 写出 ----------
expr_out.index.name = "Gene"
expr_out.to_csv(RAW / "expression.csv")
labels.to_csv(RAW / "labels.csv", index=False)
clinical.to_csv(RAW / "clinical.csv", index=False)
biomarkers.to_csv(RAW / "biomarkers.csv", index=False)

print("\n=== GSE176307 done ===")
print("expression.csv:", expr_out.shape)
print("labels.csv:", labels.shape,
      "| response non-null:", labels["response"].notna().sum(),
      "(1=", int((labels["response"] == 1).sum()), "0=", int((labels["response"] == 0).sum()), ")",
      "| os_months non-null:", labels["os_months"].notna().sum())
print("clinical.csv:", clinical.shape, "| biomarkers.csv:", biomarkers.shape)
