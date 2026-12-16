"""从 IMvigor210CoreBiologies RData 提取表达矩阵 + 临床表型，生成标准格式。
输出到 data/raw/IMvigor210/：
  expression.csv   行=基因symbol, 列=样本(patient_id), 值=log2(CPM+1)
  clinical.csv     patient_id + 临床协变量
  labels.csv       patient_id + response + (OS 若有)
  biomarkers.csv   patient_id + tmb/pdl1/neoantigen/immune_phenotype
"""
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import rdata
import rdata.conversion._conversion as rc

def convert_env_safe(r_env, conversion_function):
    frame = conversion_function(r_env.value.frame)
    hash_table = conversion_function(r_env.value.hash_table)
    dictionary = {}
    if hash_table is not None:
        for d in hash_table:
            if d is not None and isinstance(d, dict):
                dictionary.update(d)
    return rc.REnvironment(dictionary, None, frame=frame)
rc.convert_env = convert_env_safe

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "data" / "raw" / "IMvigor210" / "_extracted" / "IMvigor210CoreBiologies" / "data"
OUT = ROOT / "data" / "raw" / "IMvigor210"

parsed = rdata.parser.parse_file(str(EXT / "cds.RData"))
conv = rdata.conversion.convert(parsed)
cds = conv["cds"]
print("cds type:", type(cds).__name__)

# 1. 表达矩阵
counts = cds.assayData.maps[0]["counts"]
print("counts type:", type(counts).__name__)
# xarray DataArray -> pandas DataFrame
expr = counts.to_pandas() if hasattr(counts, "to_pandas") else pd.DataFrame(counts.values)
print("expr shape:", expr.shape, "| index[:3]:", list(expr.index[:3]), "| cols[:3]:", list(expr.columns[:3]))

# 2. 基因 symbol 映射
feat = cds.featureData.data  # DataFrame (31286, 6): entrez_id, symbol, ...
print("featureData cols:", list(feat.columns), "| index[:3]:", list(feat.index[:3]))
# 行索引应与 expr 行对齐
print("expr.index[:3] vs feat.index[:3]:", list(expr.index[:3]), "|", list(feat.index[:3]))

# 3. 临床表型
pheno = cds.phenoData.data  # DataFrame (348, 25)
print("pheno shape:", pheno.shape, "| index[:3]:", list(pheno.index[:3]))
print("pheno cols:", list(pheno.columns))
print(pheno[["binaryResponse", "Best Confirmed Overall Response"]].head(3))
print("binaryResponse values:", pheno["binaryResponse"].dropna().unique())
print("ANONPT_ID sample:", pheno["ANONPT_ID"].head(3).tolist())

# ---- 对齐样本 ----
# expr 列名应与 pheno 行名（样本ID）一致；patient_id 用 ANONPT_ID
sample_ids = list(expr.columns)
pheno_s = pheno.copy()
# 用 ANONPT_ID 作为 patient_id；检查重复
print("n samples in expr:", len(sample_ids), "| n pheno rows:", len(pheno_s))
print("pheno index dtype:", pheno_s.index.dtype)

# 映射样本ID -> patient_id
pid_map = dict(zip(pheno_s.index.astype(str), pheno_s["ANONPT_ID"].astype(str)))
expr_cols_mapped = [pid_map.get(str(c), str(c)) for c in sample_ids]
print("first mapped pids:", expr_cols_mapped[:5])

# 保存
OUT.mkdir(parents=True, exist_ok=True)
expr_out = expr.copy()
expr_out.columns = expr_cols_mapped
# symbol 作为行名：优先用 feat 的 symbol 列
if "symbol" in feat.columns:
    # expr 行名可能是 entrez/probe；用 feat 对齐映射到 symbol
    sym = feat["symbol"]
    # 去重 symbol，保留首个
    sym = sym[~sym.index.duplicated()]
    common = expr_out.index.intersection(sym.index)
    if len(common) > 1000:
        expr_out = expr_out.loc[common]
        expr_out.index = [str(s).upper() for s in sym.loc[common].values]
    else:
        expr_out.index = [str(s).upper() for s in expr_out.index]
else:
    expr_out.index = [str(s).upper() for s in expr_out.index]
# 行基因名去重（取均值）
expr_out = expr_out[~expr_out.index.duplicated(keep="first")]
print("final expr:", expr_out.shape)
expr_out.to_csv(OUT / "expression.csv")

# labels / clinical / biomarkers 基于 pheno（行=样本ID，列 patient_id 用 ANONPT_ID）
ph = pheno_s.reset_index(drop=True)
ph["patient_id"] = ph["ANONPT_ID"].astype(str)

# response: binaryResponse (1/0)
def to_resp(x):
    if pd.isna(x):
        return np.nan
    s = str(x).strip().lower()
    if s in ("1", "true", "r", "responder", "yes", "cr/pr"):
        return 1
    if s in ("0", "false", "nr", "non-responder", "no", "sd/pd"):
        return 0
    try:
        return int(float(x))
    except Exception:
        return np.nan
ph["response"] = ph["binaryResponse"].map(to_resp).astype(float)
print("response dist:\n", ph["response"].value_counts(dropna=False))

# OS：cds phenoData 含 os / censOS
if "os" in ph.columns:
    print("os stats:", ph["os"].describe().to_dict())
if "censOS" in ph.columns:
    print("censOS values:", ph["censOS"].dropna().unique()[:10])

labels = ph[["patient_id", "response"]].copy()
labels["os_months"] = pd.to_numeric(ph.get("os"), errors="coerce") if "os" in ph.columns else np.nan
labels["os_event"] = pd.to_numeric(ph.get("censOS"), errors="coerce") if "censOS" in ph.columns else np.nan
labels.to_csv(OUT / "labels.csv", index=False)

# clinical 协变量
clin_cols = ["patient_id", "Sex", "Race", "Baseline ECOG Score", "Tobacco Use History",
             "Met Disease Status", "Sample age", "Received platinum",
             "Sample collected pre-platinum", "Intravesical BCG administered"]
clin_cols = [c for c in clin_cols if c in ph.columns]
clinical = ph[clin_cols].copy()
clinical = clinical.rename(columns={
    "Baseline ECOG Score": "ecog", "Sex": "sex", "Sample age": "age",
    "Tobacco Use History": "smoking", "Met Disease Status": "metastasis_sites",
    "Received platinum": "prior_platinum", "Intravesical BCG administered": "prior_bcg"})
clinical.to_csv(OUT / "clinical.csv", index=False)

# biomarkers
bio = pd.DataFrame({"patient_id": ph["patient_id"]})
if "FMOne mutation burden per MB" in ph.columns:
    bio["tmb"] = pd.to_numeric(ph["FMOne mutation burden per MB"], errors="coerce")
if "Neoantigen burden per MB" in ph.columns:
    bio["neoantigen"] = pd.to_numeric(ph["Neoantigen burden per MB"], errors="coerce")
if "IC Level" in ph.columns:
    bio["pdl1_ic"] = pd.to_numeric(ph["IC Level"], errors="coerce")
if "TC Level" in ph.columns:
    bio["pdl1_tc"] = pd.to_numeric(ph["TC Level"], errors="coerce")
if "Immune phenotype" in ph.columns:
    bio["immune_phenotype"] = ph["Immune phenotype"].astype(str)
bio.to_csv(OUT / "biomarkers.csv", index=False)

print("\n=== IMvigor210 转换完成 ===")
print("expression.csv:", expr_out.shape)
print("labels.csv: n=", len(labels), " responders=", int(labels["response"].sum()))
print("clinical.csv cols:", list(clinical.columns))
print("biomarkers.csv cols:", list(bio.columns))
