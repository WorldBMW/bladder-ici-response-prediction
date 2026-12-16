"""修复 IMvigor210 biomarkers.csv 的 pdl1_ic / pdl1_tc：原始是分类字符串 IC0/IC1/IC2+，
之前 to_numeric 全变 NaN。现映射为有序数值（IC0=0, IC1=1, IC2/IC2+=2, IC3=3）。
保留 tmb/neoantigen/immune_phenotype 不变。"""
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")
import pandas as pd
import rdata
import rdata.conversion._conversion as rc

def conv_env(r_env, f):
    frame = f(r_env.value.frame)
    ht = f(r_env.value.hash_table)
    d = {}
    if ht is not None:
        for x in ht:
            if x is not None and isinstance(x, dict):
                d.update(x)
    return rc.REnvironment(d, None, frame=frame)
rc.convert_env = conv_env

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "data" / "raw" / "IMvigor210" / "_extracted" / "IMvigor210CoreBiologies" / "data"
OUT = ROOT / "data" / "raw" / "IMvigor210"

parsed = rdata.parser.parse_file(str(EXT / "cds.RData"))
conv = rdata.conversion.convert(parsed)
ph = conv["cds"].phenoData.data.copy()
ph["patient_id"] = ph["ANONPT_ID"].astype(str)

def ic_to_int(v):
    if pd.isna(v):
        return float("nan")
    s = str(v).strip().upper().replace("+", "")
    if s.startswith("IC"):
        try:
            return float(s[2:])
        except ValueError:
            return float("nan")
    return float("nan")

def tc_to_int(v):
    if pd.isna(v):
        return float("nan")
    s = str(v).strip().upper().replace("+", "")
    if s.startswith("TC"):
        try:
            return float(s[2:])
        except ValueError:
            return float("nan")
    return float("nan")

bio = pd.read_csv(OUT / "biomarkers.csv")
bio["patient_id"] = bio["patient_id"].astype(str)
pid_to_row = dict(zip(ph["patient_id"], ph.index))

ic_vals = ph["IC Level"].map(ic_to_int) if "IC Level" in ph.columns else pd.Series(float("nan"), index=ph.index)
tc_vals = ph["TC Level"].map(tc_to_int) if "TC Level" in ph.columns else pd.Series(float("nan"), index=ph.index)

bio["pdl1_ic"] = bio["patient_id"].map(lambda p: ic_vals.loc[pid_to_row[p]] if p in pid_to_row else float("nan"))
bio["pdl1_tc"] = bio["patient_id"].map(lambda p: tc_vals.loc[pid_to_row[p]] if p in pid_to_row else float("nan"))
bio.to_csv(OUT / "biomarkers.csv", index=False)

print("IC Level raw:", ph["IC Level"].dropna().unique() if "IC Level" in ph.columns else "N/A")
print("pdl1_ic non-null:", bio["pdl1_ic"].notna().sum(), "| dist:\n", bio["pdl1_ic"].value_counts(dropna=False).sort_index())
print("pdl1_tc non-null:", bio["pdl1_tc"].notna().sum(), "| dist:\n", bio["pdl1_tc"].value_counts(dropna=False).sort_index())
print("done")
