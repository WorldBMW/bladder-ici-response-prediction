"""聚焦探索：IMvigor210 RData + 各 GEO series_matrix 表型 + cBioPortal 临床。"""
import gzip
import io
import tarfile
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
pd.set_option("display.max_columns", 60)
pd.set_option("display.width", 260)


def section(t):
    print("\n" + "=" * 70 + "\n" + t + "\n" + "=" * 70)


def parse_series_matrix(path):
    """解析 GEO series_matrix.txt.gz，返回样本表型 DataFrame（行=样本，列=字段）。"""
    rows = {}
    geo_acc = []
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if not line.startswith("!Sample_"):
                continue
            parts = line.rstrip("\n").split("\t")
            key = parts[0][len("!Sample_"):]
            vals = parts[1:]
            if key == "geo_accession":
                geo_acc = vals
            rows[key] = vals
    if not geo_acc:
        return pd.DataFrame()
    df = pd.DataFrame(rows, index=geo_acc)
    return df


# ---------- IMvigor210: 提取 RData 并读取 ----------
section("IMvigor210 RData 结构")
import pyreadr
tar = RAW / "IMvigor210" / "IMvigor210CoreBiologies_1.0.1.tar.gz"
ext = RAW / "IMvigor210" / "_extracted"
ext.mkdir(exist_ok=True)
want = ["data/cds.RData", "data/dat19.RData", "data/dat25.RData",
        "data/dat57.RData", "data/fmone.RData"]
with tarfile.open(tar, "r:gz") as t:
    for m in t.getmembers():
        if any(m.name.endswith(w) for w in want):
            t.extract(m, ext)
for w in want:
    fp = ext / "IMvigor210CoreBiologies" / w
    print(f"\n--- {w} (exists={fp.exists()}) ---")
    if not fp.exists():
        continue
    try:
        res = pyreadr.read_r(str(fp))
        print("  objects:", list(res.keys()))
        for name, obj in res.items():
            if isinstance(obj, pd.DataFrame):
                print(f"  [{name}] DataFrame shape={obj.shape}")
                print("     cols:", list(obj.columns)[:30])
                print(obj.head(2).to_string()[:600])
            else:
                print(f"  [{name}] type={type(obj).__name__} -> {repr(obj)[:200]}")
    except Exception as e:
        print("  ERROR:", repr(e)[:300])

# 也看 SupplementaryTableS1.csv（常含临床）
section("IMvigor210 SupplementaryTableS1.csv")
with tarfile.open(tar, "r:gz") as t:
    m = next((x for x in t.getmembers() if x.name.endswith("SupplementaryTableS1.csv")), None)
    if m:
        data = t.extractfile(m).read()
        df = pd.read_csv(io.BytesIO(data))
        print("  shape:", df.shape, "cols:", list(df.columns)[:30])
        print(df.head(3).to_string()[:800])

# ---------- GSE78220 xlsx ----------
section("GSE78220 xlsx")
xl = pd.ExcelFile(RAW / "GSE78220" / "GSE78220_PatientFPKM.xlsx")
print("  sheets:", xl.sheet_names)
for sh in xl.sheet_names:
    d = pd.read_excel(xl, sh, nrows=3)
    print(f"  [{sh}] shape~{d.shape} cols={list(d.columns)[:8]}")

# ---------- GEO series_matrix 表型 ----------
for gse in ["GSE176307", "GSE78220", "GSE32894", "GSE223971", "GSE135337", "GSE171351"]:
    section(f"{gse} series_matrix 表型")
    df = parse_series_matrix(RAW / gse / f"{gse}_series_matrix.txt.gz")
    if df.empty:
        print("  (无法解析)")
        continue
    print(f"  samples={len(df)}, fields={len(df.columns)}")
    print("  field names:", list(df.columns))
    for c in df.columns:
        lc = c.lower()
        if any(k in lc for k in ["response", "recist", "best", "survival", "os", "pfs",
                                  "progression", "therapy", "treatment", "pd-1", "pd-l1", "pdl1",
                                  "tmb", "neoantigen", "immune", "phenotype", "cytolytic",
                                  "tissue", "source", "characteristics"]):
            u = df[c].dropna().unique()
            print(f"  >> {c}: {list(u)[:6]}")

# ---------- UC_GENOME & TCGA_BLCA clinical ----------
for name, sub in [("UC_GENOME", "UC_GENOME"), ("TCGA_BLCA", "TCGA_BLCA")]:
    for fn in ["data_clinical_patient.txt", "data_clinical_sample.txt"]:
        section(f"{name} {fn}")
        fp = RAW / sub / fn
        # cBioPortal 文件前几行是元数据注释（#），找到表头行
        with open(fp, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        header_idx = None
        for i, ln in enumerate(lines[:8]):
            if ln.startswith("#"):
                continue
            header_idx = i
            break
        if header_idx is None:
            print("  (no header)")
            continue
        df = pd.read_csv(fp, sep="\t", skiprows=header_idx, comment="#", nrows=3, low_memory=False)
        print(f"  header line #{header_idx}, cols={len(df.columns)}")
        print("  cols:", list(df.columns))
        print(df.head(2).to_string()[:700])
