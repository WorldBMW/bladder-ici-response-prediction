"""探索 data/raw 下各原始文件结构，为格式转换提供依据。"""
import gzip
import tarfile
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
pd.set_option("display.max_columns", 50)
pd.set_option("display.width", 240)


def head_lines(path, n=40):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as f:
        for i, line in enumerate(f):
            if i >= n:
                break
            print(f"    {line.rstrip()[:200]}")


def section(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


# 1. IMvigor210 tar.gz
section("1. IMvigor210 (tar.gz 内容)")
tar = RAW / "IMvigor210" / "IMvigor210CoreBiologies_1.0.1.tar.gz"
with tarfile.open(tar, "r:gz") as t:
    members = t.getnames()
    print(f"  total members: {len(members)}")
    for m in members:
        info = t.getmember(m)
        print(f"    {info.size:>12}  {m}")

# 2. GSE176307
section("2. GSE176307 TPM matrix (head)")
df = pd.read_csv(RAW / "GSE176307" / "GSE176307_salmon_tpm_gene.matrix.tsv.gz", sep="\t", nrows=5)
print("  shape(head):", df.shape, "| first col:", df.columns[0], "| n sample cols:", df.shape[1] - 1)
print(df.iloc[:3, :4].to_string())
section("2b. GSE176307 sample key")
k = pd.read_csv(RAW / "GSE176307" / "GSE176307_BACI_Omniseq_Sample_Name_Key_submitted_GEO_v2.csv.gz")
print("  cols:", list(k.columns), "| n:", len(k))
print(k.head(4).to_string())

# 3. GSE223971
section("3. GSE223971 TPM matrix")
tpm2 = pd.read_csv(RAW / "GSE223971" / "GSE223971_TPM_matrix.csv.gz", nrows=5)
print("  first col:", tpm2.columns[0], "| sample cols:", tpm2.shape[1] - 1)
print(tpm2.iloc[:2, :3].to_string())

# 4. GSE78220
section("4. GSE78220 xlsx sheets")
xl = pd.ExcelFile(RAW / "GSE78220" / "GSE78220_PatientFPKM.xlsx")
print("  sheets:", xl.sheet_names)
for sh in xl.sheet_names[:2]:
    d = pd.read_excel(xl, sh, nrows=3)
    print(f"  sheet {sh}: shape~{d.shape} cols={list(d.columns[:5])}")

# 5. GSE32894 series_matrix (看表型列)
section("5. GSE32894 series_matrix (sample 表型行)")
head_lines(RAW / "GSE32894" / "GSE32894_series_matrix.txt.gz", n=80)

# 6. UC_GENOME
section("6. UC_GENOME expression (head)")
uc = pd.read_csv(RAW / "UC_GENOME" / "data_RNA_Seq_v2_mRNA_median_Zscores.txt", sep="\t", nrows=3)
print("  shape(head):", uc.shape, "| first col:", uc.columns[0])
print(uc.iloc[:2, :4].to_string())
section("6b. UC_GENOME clinical_patient (head)")
head_lines(RAW / "UC_GENOME" / "data_clinical_patient.txt", n=12)
section("6c. UC_GENOME clinical_sample (head)")
head_lines(RAW / "UC_GENOME" / "data_clinical_sample.txt", n=12)

# 7. TCGA_BLCA
section("7. TCGA_BLCA mrna (head)")
tc = pd.read_csv(RAW / "TCGA_BLCA" / "data_mrna_seq_v2_rsem.txt", sep="\t", nrows=3)
print("  shape(head):", tc.shape, "| first 3 cols:", list(tc.columns[:3]))
print(tc.iloc[:2, :4].to_string())
section("7b. TCGA_BLCA clinical_patient (head)")
head_lines(RAW / "TCGA_BLCA" / "data_clinical_patient.txt", n=12)
section("7c. TCGA_BLCA clinical_sample (head)")
head_lines(RAW / "TCGA_BLCA" / "data_clinical_sample.txt", n=12)

# 8. GEO series_matrix 表型列（统一探测 response/os 字段）
for gse in ["GSE176307", "GSE78220", "GSE223971", "GSE135337", "GSE171351"]:
    section(f"8. {gse} series_matrix sample 字段行")
    head_lines(RAW / gse / f"{gse}_series_matrix.txt.gz", n=70)
