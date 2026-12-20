# -*- coding: utf-8 -*-
"""量化：外部可用特征 vs 零填充特征各自承担多少 SHAP 重要性。"""
import sys
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
M = r"G:\predict\bladder-ici-response-prediction\results\metrics"
cov = pd.read_csv(M + r"\external_feature_coverage_gap.csv")
shap = pd.read_csv(M + r"\feature_importance_shap.csv")
cov["avail"] = cov["in_gse176307"].astype(str).str.lower() == "true"
m = shap.merge(cov[["feature", "avail"]], on="feature", how="left")
print("SHAP 特征数", len(shap), "| 覆盖度特征数", len(cov))
print("SHAP 中未匹配到覆盖度表:", m[m.avail.isna()].feature.tolist())
print("覆盖度表中有、SHAP 中没有:", sorted(set(cov.feature) - set(shap.feature)))
tot = m.mean_abs_shap.sum()
g = m.groupby("avail").agg(n=("feature", "size"), shap_sum=("mean_abs_shap", "sum"))
g["share"] = g.shap_sum / tot
print("\n总量 %.4f" % tot)
print(g.to_string())
print("\nTOP8 及其可得性:")
print(m.head(8)[["feature", "mean_abs_shap", "avail"]].to_string(index=False))
print("\n可用组中 SHAP 最高的 5 个:")
print(m[m.avail == True].head(5)[["feature", "mean_abs_shap"]].to_string(index=False))
print("\n缺失组中 SHAP 最高的 5 个:")
print(m[m.avail == False].head(5)[["feature", "mean_abs_shap"]].to_string(index=False))
