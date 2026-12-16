import pandas as pd, numpy as np
from pathlib import Path
D = Path("data/raw/GSE328930")
md = pd.read_csv(D/"GSE328930_metadata.tsv.gz", sep="\t")
md = md.rename(columns={"ID":"patient_id","Group":"group","Pathological_response":"path_resp"})
md["patient_id"]=md["patient_id"].astype(str)
# clinical.csv 仅 patient_id（避免把分组/应答泄漏进特征；外部对齐时本就会丢弃，但保持干净）
pd.DataFrame({"patient_id": md["patient_id"]}).to_csv(D/"clinical.csv", index=False)
# 单独存分组信息供分层分析
md[["patient_id","group","path_resp"]].to_csv(D/"group.csv", index=False)
print("clinical.csv 列:", list(pd.read_csv(D/'clinical.csv').columns))
print("group.csv 列:", list(pd.read_csv(D/'group.csv').columns))
