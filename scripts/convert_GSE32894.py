"""转换 GSE32894（膀胱癌队列，external_prognosis）到标准格式。

输入:
  GSE32894_series_matrix.txt.gz  (含 !series_matrix_table 表达矩阵 + !Sample_ 表型)
  下载 GPL6947 平台注释映射探针 ILMN_xxxx -> Gene symbol
输出:
  expression.csv / labels.csv / clinical.csv
"""
import io
import re
import sys
import urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd

from geo_parse import load_series_matrix

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "GSE32894"
SM = RAW / "GSE32894_series_matrix.txt.gz"

# ---------- 1. 下载 GPL6947 注释（缓存到本地）----------
print("[1] fetching GPL6947 annotation ...")
annot_cache = RAW / "_gpl6947_annot.tsv"
if not annot_cache.exists():
    url = "https://ftp.ncbi.nlm.nih.gov/geo/platforms/GPL6nnn/GPL6947/annot/GPL6947.annot.gz"
    import ssl
    import gzip as _gz
    data = None
    last_err = None
    for attempt in range(4):
        try:
            ctx = ssl.create_default_context() if attempt < 2 else ssl._create_unverified_context()
            data = urllib.request.urlopen(url, timeout=120, context=ctx).read()
            break
        except Exception as e:  # noqa
            last_err = e
            print(f"  download attempt {attempt+1} failed: {e}")
    if data is None:
        raise RuntimeError(f"无法下载 GPL6947 注释: {last_err}")
    txt = _gz.decompress(data).decode("utf-8", "replace")
    # 去掉以 ! # ^ 开头的注释行，保留表头(ID...) + 数据行
    kept = [ln for ln in txt.splitlines() if not ln.startswith(("!", "#", "^"))]
    annot_cache.write_text("\n".join(kept), encoding="utf-8")
    print(f"  downloaded & cached ({len(kept)} lines)")
annot = pd.read_csv(annot_cache, sep="\t", low_memory=False)
print("  annot cols:", list(annot.columns)[:5], "| rows:", len(annot))
# 探针 -> symbol（取第一个 symbol，空则留探针 ID）
sym_col = "Gene symbol" if "Gene symbol" in annot.columns else annot.columns[1]
id_col = "ID" if "ID" in annot.columns else annot.columns[0]
probe2sym = {}
ids = annot[id_col].fillna("").astype(str)
syms = annot[sym_col].fillna("").astype(str)
for pid, s in zip(ids, syms):
    if s and s.lower() not in ("nan", "none", ""):
        # 多个 symbol 用 /// 分隔，取第一个
        first = re.split(r"///|//| ", s.strip())[0].strip()
        if first:
            probe2sym[pid] = first
print(f"  probe->symbol map: {len(probe2sym)}")

# ---------- 2. 读取表达矩阵 ----------
print("[2] parsing series_matrix expression table ...")
with __import__("gzip").open(SM, "rt", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()
begin = next(i for i, l in enumerate(lines) if l.startswith("!series_matrix_table_begin"))
end = next(i for i, l in enumerate(lines) if l.startswith("!series_matrix_table_end"))
print(f"  table: line {begin+1} .. {end-1} ({end-begin-2} data rows)")
table = "".join(lines[begin + 1:end])
expr = pd.read_csv(io.StringIO(table), sep="\t", index_col=0)
print(f"  expr raw: {expr.shape}, index[:3]={list(expr.index[:3])}, ncol_samples={expr.shape[1]}")

# 探针 -> symbol
syms = [probe2sym.get(str(p), str(p)) for p in expr.index]
expr.index = [str(s).upper().strip() for s in syms]
unmapped = sum(1 for s in syms if s in probe2sym.values() or s.startswith("ILMN"))
# 重新统计未映射（索引仍以 ILMN 开头的）
n_unmapped = sum(1 for x in expr.index if x.startswith("ILMN"))
print(f"  probes mapped to symbol: {len(expr)-n_unmapped}/{len(expr)} | unmapped kept as ILMN id: {n_unmapped}")
# 基因去重取均值
expr = expr.groupby(level=0).mean()
print(f"  expr after dedupe: {expr.shape}")

# ---------- 3. 表型 / 生存 ----------
print("[3] parsing phenotype & survival ...")
gsms, fields, chars = load_series_matrix(SM)
sources = fields.get("source_name_ch1", [])

# patient_id: source_name "Bladder Tumor UC_0001_1" -> "UC_0001_1"
def extract_pid(s):
    m = re.search(r"(UC_\d+_\d+)", str(s))
    return m.group(1) if m else None

records = []
for gsm, src in zip(gsms, sources):
    pid = extract_pid(src)
    c = chars.get(gsm, {})
    os_months = pd.to_numeric(c.get("time_to_dod_(months)", np.nan), errors="coerce")
    ev = c.get("dod_event_(yes/no)", None)
    os_event = 1 if (ev and ev.strip().lower() == "yes") else (0 if (ev and ev.strip().lower() == "no") else np.nan)
    records.append({
        "patient_id": pid,
        "os_months": os_months,
        "os_event": os_event,
        "gender": c.get("gender", np.nan),
        "age": pd.to_numeric(c.get("age", np.nan), errors="coerce"),
        "molecular_subtype": c.get("molecular_subtype", np.nan),
        "tumor_stage": c.get("tumor_stage", np.nan),
        "tumor_grade": c.get("tumor_grade", np.nan),
        "node_status": c.get("node_status", np.nan),
    })
pheno = pd.DataFrame(records, index=gsms)
print("  os_months non-null:", pheno["os_months"].notna().sum(),
      "| os_event non-null:", pheno["os_event"].notna().sum(), "/", len(pheno))
print("  os_event dist:\n", pheno["os_event"].value_counts(dropna=False))
print("  molecular_subtype uniq:", pheno["molecular_subtype"].dropna().unique()[:8])

# ---------- 4. 表达列 GSM -> patient_id，取交集 ----------
gsm2pid = dict(zip(gsms, pheno["patient_id"]))
expr_cols_pid = [gsm2pid.get(c) for c in expr.columns]
expr.columns = expr_cols_pid
# 去掉无 patient_id 的列，同患者多样本取均值
expr = expr.loc[:, [c is not None for c in expr.columns]]
expr = expr.T.groupby(level=0).mean().T

common = sorted(set(expr.columns) & set(pheno["patient_id"].dropna()))
print(f"  expr patients={len(expr.columns)}, pheno patients={pheno['patient_id'].notna().sum()}, common={len(common)}")
expr_out = expr[common]
labels_out = pheno[pheno["patient_id"].isin(common)].drop_duplicates("patient_id").set_index("patient_id").loc[common].reset_index()
labels = labels_out[["patient_id", "os_months", "os_event"]].copy()
labels["response"] = np.nan  # 无应答标签
labels = labels[["patient_id", "response", "os_months", "os_event"]]
clinical = labels_out[["patient_id", "gender", "age", "molecular_subtype", "tumor_stage", "tumor_grade", "node_status"]].copy()

# ---------- 5. 写出 ----------
expr_out.index.name = "Gene"
expr_out.to_csv(RAW / "expression.csv")
labels.to_csv(RAW / "labels.csv", index=False)
clinical.to_csv(RAW / "clinical.csv", index=False)

print("\n=== GSE32894 done ===")
print("expression.csv:", expr_out.shape)
print("labels.csv:", labels.shape, "| os_months non-null:", labels["os_months"].notna().sum(),
      "| os_event non-null:", labels["os_event"].notna().sum())
print("clinical.csv:", clinical.shape)
