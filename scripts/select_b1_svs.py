"""选定 B1 的 50 张 SVS 子集：
1. 查 GDC 每张 file_size
2. 只留有生存数据 (os_event 非空) 的患者
3. 按 stage 分层，每患者取首张切片 (DX1)
4. 优先 file_size 适中 (<2GB)，避免巨无霸拖慢下载
5. 分层抽 50 张，导出下载清单
"""
import os, sys, requests, pandas as pd
ROOT = r"g:\predict\bladder-ici-response-prediction"
sys.path.insert(0, os.path.join(ROOT, "src"))

man = pd.read_csv(os.path.join(ROOT, "outputs", "metrics", "tcga_svs_manifest.csv"))
labels = pd.read_csv(os.path.join(ROOT, "data", "raw", "TCGA_BLCA", "labels.csv"))
clinical = pd.read_csv(os.path.join(ROOT, "data", "raw", "TCGA_BLCA", "clinical.csv"))

print("manifest:", man.shape, "| labels:", labels.shape, "| clinical:", clinical.shape)
print("labels cols:", list(labels.columns))
print("clinical cols:", list(clinical.columns))

# --- 查 GDC 每张 file_size ---
proxies = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
ids = man["gdc_file_id"].dropna().unique().tolist()
url = "https://api.gdc.cancer.gov/files"
size_map = {}
for i in range(0, len(ids), 200):
    batch = ids[i:i+200]
    body = {"filters": {"op": "in", "content": {"field": "files.file_id", "value": batch}},
            "fields": "file_id,file_name,file_size", "format": "JSON", "size": len(batch)}
    r = requests.post(url, json=body, proxies=proxies, timeout=120)
    for h in r.json().get("data", {}).get("hits", []):
        size_map[h["file_id"]] = int(h.get("file_size", 0) or 0)
print("查到 file_size 数:", len(size_map))
man["file_size"] = man["gdc_file_id"].map(size_map)

# --- 合并生存 + stage ---
df = man.merge(labels[["patient_id", "os_months", "os_event"]],
               left_on="case_submitter_id", right_on="patient_id", how="left")
df = df.merge(clinical[["patient_id", "stage", "age"]],
              on="patient_id", how="left")
print("有生存数据的切片:", df["os_event"].notna().sum(), "/", len(df))
print("stage 分布:")
print(df["stage"].value_counts(dropna=False).to_string())

# --- 过滤：有生存 + 有 stage + 每患者取首张 + size 适中 ---
df = df[df["os_event"].notna() & df["stage"].notna()].copy()
df["is_dx1"] = df["svs_filename"].str.contains("-DX1", na=False)
# 每患者优先 DX1，取第一个
df = df.sort_values(["case_submitter_id", "is_dx1"], ascending=[True, False])
one_per_patient = df.groupby("case_submitter_id", as_index=False).first()
print("每患者一张后:", len(one_per_patient))
print("其中 <2GB:", (one_per_patient["file_size"]/1024**3 < 2).sum())

# 排除 >2.5GB 的巨无霸
cand = one_per_patient[one_per_patient["file_size"]/1024**3 <= 2.5].copy()
print("候选 (<=2.5GB):", len(cand), "总大小: %.1f GB" % (cand["file_size"].sum()/1024**3))

# --- 按 stage 分层抽 50 张 ---
N = 50
stages = sorted(cand["stage"].dropna().unique())
print("候选 stage:", stages)
# 按 stage 患者数比例分配，至少每 stage 1 张
counts = cand["stage"].value_counts()
props = counts / counts.sum()
alloc = (props * N).round().astype(int)
alloc = alloc.clip(lower=1)
# 修正总数到 N
while alloc.sum() != N:
    if alloc.sum() < N:
        alloc[props.idxmax()] += 1
    else:
        # 从样本最多的 stage 减
        s = alloc[alloc > 1].idxmax()
        alloc[s] -= 1
print("各 stage 分配:"); print(alloc.to_string())

selected = []
for st, k in alloc.items():
    sub = cand[cand["stage"] == st]
    # 固定随机种子，按文件大小升序（优先小文件，下载快）
    sub = sub.sort_values("file_size")
    selected.append(sub.head(k))
sel = pd.concat(selected).reset_index(drop=True)
print("\n选定:", len(sel), "张, 总大小: %.1f GB" % (sel["file_size"].sum()/1024**3))
print("stage 分布:"); print(sel["stage"].value_counts().to_string())
print("os_event 分布:", sel["os_event"].value_counts().to_dict())
print("平均大小: %.1f GB" % ((sel["file_size"].mean())/1024**3))

out = os.path.join(ROOT, "outputs", "metrics", "b1_svs_selection_50.csv")
sel[["slide_id", "case_submitter_id", "svs_filename", "gdc_file_id",
     "file_size", "stage", "age", "os_months", "os_event"]].to_csv(out, index=False)
print("导出:", out)
print("DONE")
