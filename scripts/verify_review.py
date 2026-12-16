"""核验审稿意见中的数据层硬错误。"""
import pandas as pd, json, os, re
from pathlib import Path
M = Path("outputs/metrics")
R = Path("results/metrics")

def rd(name):
    for base in [M, R]:
        p = base/name
        if p.exists(): return pd.read_csv(p)
    return None

print("="*70)
print("【1】图11 vs 表4：CHIEF/GigaPath 是否数值互换？")
t4 = rd("trace_model_survival_comparison.csv")
print(t4[["model","univariate_c_index"]].to_string(index=False) if t4 is not None else "FILE MISSING")

print("\n【2】图21/表9/正文：SHAP 值是否一致？")
sh = rd("feature_importance_shap.csv")
print(sh.head(10).to_string(index=False) if sh is not None else "FILE MISSING")

print("\n【3】图6 vs 图7：GSE328930 数值是否对不上？")
cm = rd("external_validation_combat_comparison.csv")
print(cm[cm.cohort=="GSE328930"][["model","auc","auc_lower","auc_upper"]].to_string(index=False) if cm is not None else "MISSING")

print("\n【4】置换检验 p=0.000 问题（应 p<0.002）")
for fn in ["scrna_enrichment_nulltest.csv","spatial_barrier_specificity_nulltest.csv"]:
    d = rd(fn)
    if d is not None:
        pcols = [c for c in d.columns if "p" in c.lower()]
        print(f"  {fn}: 列={list(d.columns)}")
        print(f"     p值样例: {d[pcols].head(8).to_dict('records')}")

print("\n【5】pathway_only 训练 AUC vs 外部 AUC（逻辑矛盾）")
ab = rd("feature_ablation_oof.csv")
if ab is not None:
    print("  训练集消融:", ab[["tag","auc","auprc","auc_lower","auc_upper"]].to_string(index=False))
cm2 = rd("external_validation_combat_comparison.csv")
if cm2 is not None:
    print("  外部 pathway-only/common-feature:", cm2[["cohort","model","auc"]].to_string(index=False))

print("\n【6】免疫表型亚组人数 244 vs 298？")
sg = rd("subgroup_all_extended.csv")
if sg is not None:
    print(sg.to_string(index=False))

print("\n【7】训练集事件数/特征数 EPV")
oof = rd("response_oof.csv")
if oof is not None:
    print(f"  样本 n={len(oof)}, 应答者(事件)={int(oof.y.sum())}, 特征数=42, EPV={int(oof.y.sum())/42:.2f}")

print("\n【8】校准斜率")
cal = json.load(open(M/"calibration_dca_metrics.json"))
print(f"  {json.dumps(cal, indent=2)}")

print("\n【9】图8 是否有奇怪年龄特征？")
gap = rd("external_feature_coverage_gap.csv")
if gap is not None:
    age_feats = [f for f in gap.feature if "age" in str(f).lower()]
    print("  特征列表中含age的:", age_feats)
    print("  全部特征:", gap.feature.tolist())
