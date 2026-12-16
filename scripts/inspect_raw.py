"""检查已下载 GEO 原始文件的结构（表达矩阵 / 临床 / 应答表型），为格式转换提供依据。"""
from pathlib import Path
import pandas as pd
import GEOparse

RAW = Path(r"f:\predict\bladder-ici-response-prediction\data\raw")
pd.set_option("display.max_columns", 40); pd.set_option("display.width", 220)

def show(gse_id, prefix):
    d = RAW / gse_id
    print("\n" + "="*70)
    print("DIR:", gse_id, "files:", [p.name for p in d.iterdir()])
    mx = next(d.glob("*series_matrix.txt.gz"))
    gse = GEOparse.get_GEO(filepath=str(mx), silent=True)
    ph = gse.phenotype_data
    print("phenotype shape:", ph.shape)
    print("phenotype columns:\n  ", list(ph.columns))
    print("phenotype head (first 3 rows, selected):")
    print(ph.head(3).to_string())
    # 打印可能含应答/生存的列的取值
    for c in ph.columns:
        lc = c.lower()
        if any(k in lc for k in ["response","recist","best","survival","os ","pfs","progression","therapy","treatment","anti-pd","pd-l1","tmb","neoantigen","immune","phenotype","cytolytic"]):
            print(f"  >> {c}:", ph[c].dropna().unique()[:8])
    # 矩阵内是否含表达
    if gse.table is not None and len(gse.table):
        t = gse.table
        print("matrix table shape:", t.shape, "cols:", list(t.columns[:6]), "...")
        print(t.head(2).to_string()[:600])

# GSE176307: 额外看 TPM 矩阵与 sample key
print("\n##### GSE176307 #####")
show("GSE176307", "GSE176nnn")
tpm = RAW/"GSE176307/GSE176307_salmon_tpm_gene.matrix.tsv.gz"
df = pd.read_csv(tpm, sep="\t", nrows=5)
print("\n[TPM matrix] shape(head):", df.shape, "first col:", df.columns[0], "| sample cols n=", len(df.columns)-1)
print(df.iloc[:3, :4].to_string())
key = RAW/"GSE176307/GSE176307_BACI_Omniseq_Sample_Name_Key_submitted_GEO_v2.csv.gz"
k = pd.read_csv(key); print("\n[sample key] cols:", list(k.columns), "n=", len(k)); print(k.head(3).to_string())

print("\n##### GSE78220 #####")
show("GSE78220", "GSE78nnn")
xl = pd.ExcelFile(RAW/"GSE78220/GSE78220_PatientFPKM.xlsx")
print("\nxlsx sheets:", xl.sheet_names)
for sh in xl.sheet_names[:2]:
    d = pd.read_excel(xl, sh, nrows=3); print(f"  sheet {sh}: shape~", d.shape, "cols", list(d.columns[:5]))

print("\n##### GSE32894 #####")
show("GSE32894", "GSE32nnn")

print("\n##### GSE223971 #####")
show("GSE223971", "GSE223nnn")
tpm2 = pd.read_csv(RAW/"GSE223971/GSE223971_TPM_matrix.csv.gz", nrows=5)
print("\n[TPM matrix] first col:", tpm2.columns[0], "sample cols n=", len(tpm2.columns)-1)
print(tpm2.iloc[:2, :3].to_string())
