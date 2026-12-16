"""稿件数据一致性核验：把 manuscript 中声明的数值与 metrics 真实结果比对。"""
import json, os
import pandas as pd
import numpy as np

M = "papers/metrics"
issues = []  # (severity, field, claimed, actual, detail)

def near(a, b, tol=0.012):
    try:
        return abs(float(a) - float(b)) <= tol
    except Exception:
        return False

def check(field, claimed, actual, detail=""):
    if actual is None:
        issues.append(("WARN", field, claimed, None, detail + " | 无法核验"))
        return
    if not near(claimed, actual):
        issues.append(("MISMATCH", field, claimed, actual, detail))
    else:
        issues.append(("OK", field, claimed, actual, detail))

# ---- 表1 队列 ----
def csv(name):
    p = os.path.join(M, name)
    return pd.read_csv(p) if os.path.exists(p) else None

manifest = csv("cohort_manifest.csv")
summary = csv("cohort_summary.csv")
print("=== manifest cols ===", list(manifest.columns) if manifest is not None else "MISSING")
print(manifest.to_string(index=False) if manifest is not None else "")
print("=== summary cols ===", list(summary.columns) if summary is not None else "MISSING")
if summary is not None: print(summary.to_string(index=False))

# ---- 训练 ----
mc = csv("response_model_comparison.csv")
fm = mc[mc.tag == "full_model"].iloc[0]
check("训练 OOF AUC", 0.750, fm.auc)
check("训练 OOF AUC_lower", 0.680, fm.auc_lower)
check("训练 OOF AUC_upper", 0.814, fm.auc_upper)
check("训练 AP", 0.465, fm.auprc)
for tag, auc, lo, hi, ap in [("biomarkers_only",0.704,0.630,0.774,0.439),
                             ("clinical_only",0.618,0.543,0.696,0.310),
                             ("pathway_only",0.509,0.434,0.584,0.235)]:
    r = mc[mc.tag==tag].iloc[0]
    check(f"{tag} AUC", auc, r.auc); check(f"{tag} lo", lo, r.auc_lower)
    check(f"{tag} hi", hi, r.auc_upper); check(f"{tag} AP", ap, r.auprc)

# 单标志物
single = csv("single_marker_comparison.csv") or csv("response_model_comparison.csv")
print("=== single markers ===")
print(mc[mc.tag.str.startswith("single")].to_string(index=False) if 'tag' in mc.columns else "")

# ---- 校准 ----
cal = json.load(open(os.path.join(M, "calibration_dca_metrics.json"))) if os.path.exists(os.path.join(M, "calibration_dca_metrics.json")) else {}
print("=== calibration keys ===", list(cal.keys()))
check("Brier", 0.151, cal.get("brier"))
check("Brier skill", 0.143, cal.get("brier_skill"))
check("校准斜率", 0.615, cal.get("calibration_slope"))
check("ECE", 0.049, cal.get("ece"))
check("HL p", 0.380, cal.get("hosmer_lemeshow_p"))

# ---- 外部 ----
ev = csv("external_validation.csv")
print("=== external_validation ===")
print(ev[["cohort","n","n_responders","auc","auc_lower","auc_upper"]].to_string(index=False) if ev is not None else "MISSING")
cm = csv("external_validation_combat_comparison.csv")
print("=== combat comparison ===")
print(cm.to_string(index=False) if cm is not None else "MISSING")

# ---- 跨癌种 ----
cc = csv("cross_cancer_validation.csv")
print("=== cross_cancer ===")
print(cc[["cohort","n","auc","auc_lower","auc_upper"]].to_string(index=False) if cc is not None else "MISSING")

# ---- 生存 ----
for c, C, hr, p, n in [("external_survival_ucgenome.json",0.533,0.437,0.458,153),
                        ("external_survival_gse32894.json",0.551,0.618,None,224)]:
    if os.path.exists(os.path.join(M,c)):
        s=json.load(open(os.path.join(M,c)))
        check(f"{c} C-index", C, s.get("c_index"))
        check(f"{c} HR", hr, s.get("hr"))
        if p: check(f"{c} p", p, s.get("logrank_p"))
        check(f"{c} n", n, s.get("n"))
# TCGA survival
tcgaj = csv("tcga_resistance_survival.csv")
print("=== TCGA survival ===")
if tcgaj is not None: print(tcgaj.to_string(index=False))
# tcga clinical increment
inc = json.load(open(os.path.join(M,"tcga_clinical_increment.json")))
print("=== clinical increment ===", inc)
check("形态学 baseline C", 0.658, inc.get("c_index_baseline"))
check("形态学 full C", 0.736, inc.get("c_index_full"))
check("形态学 ΔC", 0.079, inc.get("c_index_increment"))
check("LRT stat", 147.5, inc.get("LRT_stat"))
check("LRT df", 25, inc.get("LRT_df"))

# ---- 形态学对比 ----
tr = csv("trace_model_survival_comparison.csv")
print("=== trace compare ===")
print(tr.to_string(index=False) if tr is not None else "MISSING")

# ---- 跨模态 ----
cor = csv("cross_modal_correlation.csv")
print("=== cross_modal corr (前6) ===")
if cor is not None: print(cor.head(6).to_string(index=False))
gd = csv("cross_modal_group_diff.csv")
print("=== group diff (me_01) ===")
if gd is not None:
    r=gd[gd.feature=="me_01"].iloc[0] if (gd.feature=="me_01").any() else None
    if r is not None:
        check("me_01 group median_high", 0.741, r.median_high)
        check("me_01 group median_low", -0.016, r.median_low)
        check("me_01 group FDR", 0.0002, r.fdr)

# ---- scRNA ----
sc = csv("scrna_enrichment_nulltest.csv")
print("=== scrna nulltest cols ===", list(sc.columns) if sc is not None else "MISSING")
if sc is not None: print(sc.head(12).to_string(index=False))

# ---- 空间 ----
sp = json.load(open(os.path.join(M,"spatial_barrier_immune_summary.json"))) if os.path.exists(os.path.join(M,"spatial_barrier_immune_summary.json")) else {}
print("=== spatial summary ===", sp)
sbn = csv("spatial_barrier_specificity_nulltest.csv")
print("=== spatial specificity ===")
if sbn is not None: print(sbn.to_string(index=False))

# ---- 亚组 ----
sg = csv("subgroup_all_extended.csv")
print("=== subgroup ===")
if sg is not None: print(sg.to_string(index=False))

# ---- SHAP ----
shap = csv("feature_importance_shap.csv")
print("=== shap top ===")
if shap is not None: print(shap.head(10).to_string(index=False))

print("\n" + "="*60)
print("汇总检查结果（仅显示 MISMATCH/WARN）:")
for sev, field, claimed, actual, detail in issues:
    if sev != "OK":
        print(f"  [{sev}] {field}: 稿件声称={claimed}  实际={actual}  {detail}")
ok = sum(1 for x in issues if x[0]=="OK")
print(f"OK: {ok}  MISMATCH/WARN: {len(issues)-ok}")
