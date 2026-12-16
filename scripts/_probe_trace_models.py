import os
from huggingface_hub import HfApi
TOKEN = os.environ.get("HF_TOKEN")
REPO = "IUCompPath/TRACE"
api = HfApi()
files = api.list_repo_files(REPO, repo_type="dataset")
blca = [f for f in files if "TCGA-BLCA" in f and f.endswith(".parquet")]
from collections import defaultdict
models = defaultdict(list)
for f in blca:
    p = f.split("/")
    if len(p) >= 5:
        models[(p[2], p[3])].append(f)
print("=== BLCA 所有模型 (model, magnification): 文件数 ===")
for k in sorted(models):
    print(f"  {k[0]:22s} {k[1]:6s}  n_files={len(models[k])}")
# 取每个模型第一个文件的 info（大小）
print("\n=== 单文件模型的大小（候选 slide-level）===")
for k, flist in sorted(models.items()):
    if len(flist) == 1:
        try:
            info = api.repo_info(REPO, repo_type="dataset", files_metadata=True)
            # 找对应文件大小
            sizes = {s.rfilename: s.size for s in info.siblings}
            sz = sizes.get(flist[0])
            print(f"  {k[0]:22s} {k[1]:6s}  {sz/1e6:.1f} MB" if sz else f"  {k} ?")
        except Exception as e:
            print(f"  {k} err {str(e)[:50]}")
