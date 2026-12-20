"""探查 GSE222315 单个样本的 mtx + expression 文件格式。"""
import tarfile, gzip, io
import numpy as np
import scipy.sparse as sp
from scipy.io import mmread
import pandas as pd

TAR = r"data\raw\GSE222315\GSE222315_RAW.tar"
SAMPLE = "GSM6919778_p1_BCa"  # p1 肿瘤

tf = tarfile.open(TAR)
members = {m.name: m for m in tf.getmembers()}

# --- 读 expression 注释文件 ---
exp_key = f"{SAMPLE}_expression.txt.gz"
if exp_key not in members:
    exp_key = f"{SAMPLE}_expression.xls.gz"
print("expression file:", exp_key)
raw = gzip.decompress(tf.extractfile(members[exp_key]).read())
# 尝试多种分隔符/表头
df = None
for sep in ["\t", ",", " ", None]:
    try:
        df = pd.read_csv(io.BytesIO(raw), sep=sep, nrows=8, engine="python")
        if df.shape[1] >= 1:
            break
    except Exception as e:
        print("  sep", repr(sep), "fail:", str(e)[:80])
print("expression shape(head):", df.shape, "n_cols:", len(df.columns))
print("first 2 col names:", list(df.columns[:2]), "| last col:", list(df.columns[-1:]))

# 全量行数
df_full = pd.read_csv(io.BytesIO(raw), sep="\t", engine="python", usecols=[0,1])
print("expression gene rows:", len(df_full), "| Name sample:", list(df_full["Name"].iloc[:5]))

# --- 读 matrix ---
mtx_key = f"{SAMPLE}_matrix.mtx.gz"
print("\nmatrix file:", mtx_key)
raw2 = gzip.decompress(tf.extractfile(members[mtx_key]).read())
mat = mmread(io.BytesIO(raw2))
print("matrix shape:", mat.shape, "nnz:", mat.nnz)
print("matrix dtype:", mat.dtype, "max:", float(mat.max()), "min:", float(mat.min()))
print("is sparse:", sp.issparse(mat))
# 判断方向：基因数应 ~2万，细胞数千
print("  row0 nnz:", int((mat[0] > 0).sum()), "col0 nnz:", int((mat[:, 0] > 0).sum()))
tf.close()
print("DONE")
