"""第二轮核验：引用完整性、图片存在性、HR方向、关键队列计数。"""
import re, os, json
import pandas as pd

text = open("manuscript_zh.md", encoding="utf-8").read()

# 1. 正文引用编号
cites = sorted(set(int(x) for x in re.findall(r"\[(\d{1,2})\]", text)))
print("正文引用的编号:", cites)
print("最大编号:", max(cites))
# 参考文献列表
ref_section = text.split("## 参考文献")[1]
ref_nums = sorted(set(int(x) for x in re.findall(r"^(\d+)\.\s", ref_section, re.M)))
print("参考文献列表编号:", ref_nums)
print("引用了但列表中没有的:", sorted(set(cites) - set(ref_nums)))
print("列表中有但正文没引用的:", sorted(set(ref_nums) - set(cites)))

# 2. 图片路径存在性
figs = re.findall(r"!\[.*?\]\((.*?)\)", text)
print("\n图片引用数:", len(figs))
missing = [f for f in figs if not os.path.exists(f)]
print("缺失图片:", missing if missing else "无")

# 3. GSE78220 应答者数
for f in ["papers/metrics/cross_cancer_validation.csv", "outputs/metrics/cross_cancer_validation.csv"]:
    if os.path.exists(f):
        d = pd.read_csv(f); print("\n跨癌种:", d[["cohort","n","n_responders","auc"]].to_string(index=False))
        break

# 4. HR 方向核验
for c in ["papers/metrics/external_survival_ucgenome.json","papers/metrics/external_survival_gse32894.json"]:
    if os.path.exists(c):
        s=json.load(open(c)); print(f"\n{c}:", {k:s[k] for k in s if k in ['c_index','hr','hr_ci_lower','hr_ci_upper','logrank_p','n','n_events','direction','hr_group']})
        print("  全部keys:", list(s.keys()))

# 5. calibration brier_skill key
calp="papers/metrics/calibration_dca_metrics.json"
if os.path.exists(calp):
    cal=json.load(open(calp)); print("\ncalibration keys:", list(cal.keys()))
    print({k:round(v,4) if isinstance(v,float) else v for k,v in cal.items()})

# 6. 特征数合计 24+7+11=42 核验
print("\n临床+生物标志物+通路 = 24+7+11 =", 24+7+11, "(应=42)")
