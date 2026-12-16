import gzip, pandas as pd
md = pd.read_csv("data/raw/GSE328930/GSE328930_metadata.tsv.gz", sep="\t")
print("=== metadata full ===")
print("shape:", md.shape, "| cols:", list(md.columns))
print(md.to_string())
print()
col = md.columns
# 找治疗臂和应答列
arm_col = [c for c in md.columns if 'arm' in c.lower() or 'group' in c.lower() or 'treatment' in c.lower() or 'random' in c.lower()]
resp_col = [c for c in md.columns if 'resp' in c.lower() or 'path' in c.lower() or 'surgery' in c.lower() or 'response' in c.lower()]
print("arm cols:", arm_col, "| resp cols:", resp_col)
