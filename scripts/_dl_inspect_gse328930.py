"""下载并检查 GSE328930 (DUTRENEO) 是否含可用的 ICI 应答标签；
同时列出 GSE319536 的 supplementary 文件大小，判断下载可行性。"""
import gzip, io, os
import urllib.request
import pandas as pd

RAW = "data/raw"
os.makedirs(os.path.join(RAW, "GSE328930"), exist_ok=True)

def fetch(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        print("exists:", dest, os.path.getsize(dest)); return dest
    print("fetch:", url)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
        f.write(r.read())
    print("  saved", dest, os.path.getsize(dest))
    return dest

base = "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE328nnn/GSE328930"
fetch(base + "/suppl/GSE328930_counts.tsv.gz", os.path.join(RAW, "GSE328930", "GSE328930_counts.tsv.gz"))
fetch(base + "/suppl/GSE328930_metadata.tsv.gz", os.path.join(RAW, "GSE328930", "GSE328930_metadata.tsv.gz"))
fetch(base + "/matrix/GSE328930_series_matrix.txt.gz", os.path.join(RAW, "GSE328930", "GSE328930_series_matrix.txt.gz"))

print("\n=== metadata ===")
md = pd.read_csv(os.path.join(RAW, "GSE328930", "GSE328930_metadata.tsv.gz"), sep="\t")
print("shape:", md.shape)
print(md.to_string())

print("\n=== counts head ===")
with gzip.open(os.path.join(RAW, "GSE328930", "GSE328930_counts.tsv.gz"), "rt") as f:
    for i, line in enumerate(f):
        if i > 3: break
        print(line.rstrip()[:200])
# 列数
import csv
with gzip.open(os.path.join(RAW, "GSE328930", "GSE328930_counts.tsv.gz"), "rt") as f:
    reader = csv.reader(f, delimiter="\t")
    header = next(reader)
    print("counts columns:", len(header), "| 前5:", header[:5], "| 后3:", header[-3:])

print("\n=== series_matrix: 找 response/responder characteristics ===")
with gzip.open(os.path.join(RAW, "GSE328930", "GSE328930_series_matrix.txt.gz"), "rt", errors="replace") as f:
    txt = f.read()
print("size:", len(txt))
# 打印所有 !Sample_characteristics_ch1 相关行
for line in txt.splitlines():
    if line.startswith("!Sample_characteristics") or "response" in line.lower() or "responder" in line.lower() or "tumor inflammation" in line.lower() or "tis" in line.lower() or "hot" in line.lower() or "cold" in line.lower() or "pCR" in line.lower() or "treatment" in line.lower():
        print(line[:400])
