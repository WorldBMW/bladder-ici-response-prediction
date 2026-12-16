import gzip, shutil, os
import anndata as ad
import numpy as np

src = "data/raw/spatial/GSE171351_combined_visium.h5ad.gz"
dst = "data/raw/spatial/_tmp_gse171351.h5ad"
if not os.path.exists(dst):
    with gzip.open(src, "rb") as fi, open(dst, "wb") as fo:
        shutil.copyfileobj(fi, fo)
    print("decompressed to", dst)

adata = ad.read_h5ad(dst)
print("=== GSE171351 ===")
print("shape (obs x var):", adata.shape)
print("X type:", type(adata.X), "| dtype:", getattr(adata.X, "dtype", "?"))
print("obs columns:", list(adata.obs.columns))
print("var columns:", list(adata.var.columns)[:8])
print("obsm keys:", list(adata.obsm.keys()))
print("uns keys:", list(adata.uns.keys()))
print()
print("obs head:")
print(adata.obs.head(3).to_string())
print()
# 统计切片数
for c in adata.obs.columns:
    if adata.obs[c].dtype == object or str(adata.obs[c].dtype).startswith("categ"):
        if adata.obs[c].nunique() < 30:
            print(f"  {c} value_counts:"); print(adata.obs[c].value_counts().head(15))
print()
# X 非零比例
X = adata.X
try:
    nz = (X != 0).sum()
    tot = X.shape[0] * X.shape[1]
    print(f"X nonzero frac: {nz}/{tot} = {nz/tot:.4f}")
    print("X min/max/mean:", float(np.min(X)), float(np.max(X)), float(np.mean(X)))
except Exception as e:
    print("X stats err:", e)
print("var index sample (genes):", list(adata.var_names[:5]))
# 是否有空间坐标
for k in adata.obsm:
    v = adata.obsm[k]
    print(f"obsm[{k}] type={type(v).__name__} shape={getattr(v,'shape','?')}")
