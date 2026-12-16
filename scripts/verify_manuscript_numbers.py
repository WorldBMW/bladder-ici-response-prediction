"""核验 manuscript_zh.md 中的关键数字是否与 outputs/metrics/ 真实数据一致。
用法: python scripts/verify_manuscript_numbers.py
输出: PASS / FAIL 清单，供投稿前最后核对。
"""
import json
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, "manuscript_zh.md")
MET = os.path.join(ROOT, "outputs", "metrics")

with open(MD, encoding="utf-8") as f:
    md = f.read()


def r3(x):
    return f"{round(float(x), 3):.3f}"


def present(val):
    return str(val) in md


checks = []

# --- 1. 主模型对比 response_model_comparison.csv ---
df = pd.read_csv(os.path.join(MET, "response_model_comparison.csv"))
for tag, lbl in [("full_model", "full"), ("clinical_only", "clinical"),
                 ("biomarkers_only", "biomarkers"), ("pathway_only", "pathway"),
                 ("single_tmb", "TMB单变量"), ("single_pdl1_ic", "PD-L1单变量")]:
    r = df[df["tag"] == tag].iloc[0]
    checks.append((f"{lbl} AUC", r3(r["auc"]), True))
    checks.append((f"{lbl} AP", r3(r["auprc"]), True))
    # 仅 full 模型在正文 3.3 报告了 Brier，其余 block 不报 Brier（合理）
    if tag == "full_model" and pd.notna(r["brier"]):
        checks.append((f"{lbl} Brier", r3(r["brier"]), True))

# --- 2. 特征消融 feature_ablation_oof.csv ---
df2 = pd.read_csv(os.path.join(MET, "feature_ablation_oof.csv"))
for tag, lbl in [("full", "ablation full"), ("clinical+biomarkers", "clinical+bio"),
                 ("clinical+pathway", "clinical+pathway"),
                 ("biomarkers+pathway", "bio+pathway")]:
    r = df2[df2["tag"] == tag].iloc[0]
    checks.append((f"{lbl} AUC", r3(r["auc"]), True))

# --- 3. 校准 calibration_dca_metrics.json ---
with open(os.path.join(MET, "calibration_dca_metrics.json")) as f:
    cal = json.load(f)
checks += [
    ("Brier", r3(cal["brier"]), True),
    ("Brier skill", r3(cal["brier_skill_score"]), True),
    ("slope", r3(cal["calibration_slope"]), True),
    ("ECE", r3(cal["ece"]), True),
    ("HL p", f"{cal['hosmer_lemeshow_p']:.3f}", True),
]

# --- 4. 外部验证 external_validation.csv ---
df3 = pd.read_csv(os.path.join(MET, "external_validation.csv"))
for _, r in df3.iterrows():
    checks.append((f"ext {r['cohort']} full AUC", r3(r["auc"]), True))

# --- 5. ComBat 对比 ---
df4 = pd.read_csv(os.path.join(MET, "external_validation_combat_comparison.csv"))
for _, r in df4.iterrows():
    checks.append((f"combat {r['cohort']} {r['model']} AUC", r3(r["auc"]), True))

# --- 6. SHAP top10 ---
df5 = pd.read_csv(os.path.join(MET, "feature_importance_shap.csv")).head(10)
for _, r in df5.iterrows():
    checks.append((f"SHAP {r['feature']}", r3(r["mean_abs_shap"]), True))

# --- 7. 亚组 ---
df6 = pd.read_csv(os.path.join(MET, "subgroup_all_extended.csv"))
for _, r in df6.iterrows():
    checks.append((f"subgroup {r['subgroup']} AUC", r3(r["auc"]), True))

# --- 8. 禁用旧值（必须不存在）---
forbidden = ["42 维", "42 特征", "24 项临床", "24 特征", "×24",
             "0.750", "0.465", "0.531", "0.553", "0.396", "0.639", "p=0.380",
             "0.143", "0.049", "1.169", "0.839", "0.725", "0.754", "0.628",
             "0.792", "0.766", "0.703", "0.079", "闭环验证", "29/42", "29 个",
             "demo=false", "投稿前补充", "本机 Windows"]
# 合法值不列入禁用: 0.615(clinical+pathway AUC), 0.588(TiTAN cindex),
# 0.533(UC_GENOME 生存 cindex)

print("=" * 70)
print("核验 manuscript_zh.md 数字 vs outputs/metrics/（重跑后真实值）")
print("=" * 70)
n_pass = n_fail = 0
for label, val, must in checks:
    ok = present(val) == must
    if not ok:
        n_fail += 1
        print(f"[FAIL] {label}: 预期文中包含 '{val}'  实际={present(val)}")
    else:
        n_pass += 1

print("-" * 70)
print("禁用旧值扫描（应全部不存在）:")
for fb in forbidden:
    if fb in md:
        n_fail += 1
        for i, line in enumerate(md.splitlines(), 1):
            if fb in line:
                print(f"[FAIL] 旧值残留 '{fb}' @ 行 {i}: {line[:95]}")
                break
    else:
        n_pass += 1

print("=" * 70)
print(f"合计: PASS={n_pass}  FAIL={n_fail}")
print("=" * 70)
if n_fail:
    print(">>> 存在不一致，请勿投稿，先修复上述 FAIL 项")
else:
    print(">>> 全部通过，数字与重跑结果一致")
