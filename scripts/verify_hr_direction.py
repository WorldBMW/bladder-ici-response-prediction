"""实证核验 survival HR 方向：UC_GENOME / GSE32894 的 resistance_score 高分组 vs 低分组，
到底是高分→差预后 还是 高分→好预后。直接用 Cox 拟合二值 high 变量。"""
import sys; sys.path.insert(0, "pipelines"); import _bootstrap
import pandas as pd, numpy as np
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.features.pathways import pathway_scores
from bladder_ici.features.gene_sets import GENE_SETS
import bladder_ici.utils.logging as blog
from lifelines import CoxPHFitter, KaplanMeierFitter
from lifelines.statistics import logrank_test

cfg = load_config(); log = blog.get_logger(demo=cfg.is_demo())

def check(cohort_id, cohort_role):
    try:
        co = load_cohort(cohort_id, cfg, log)
    except Exception as e:
        print(f"[{cohort_id}] load failed: {e}"); return
    expr = co.expr
    labels = co.labels.dropna(subset=["os_months","os_event"])
    common = expr.columns.intersection(labels["patient_id"].astype(str))
    expr = expr[common]; labels = labels.set_index("patient_id").loc[common]
    # resistance_score: 用耐药/屏障程序
    score = pathway_scores(expr, gene_set_names=["fibroblast_caf","endothelial","immune_exclusion","myeloid"]).mean(axis=1)
    df = pd.DataFrame({"score": score, "time": labels["os_months"].values, "event": labels["os_event"].values}).dropna()
    thr = df["score"].median()
    df["high"] = (df["score"] > thr).astype(int)
    # Cox 二值 high (参照=low)
    cph = CoxPHFitter(); cph.fit(df[["time","event","high"]], duration_col="time", event_col="event")
    hr_high = float(np.exp(cph.params_["high"]))
    p = float(cph.summary.loc["high","p"])
    # 中位生存
    km = KaplanMeierFitter()
    med_high = km.fit(df[df.high==1]["time"], df[df.high==1]["event"]).median_survival_time_
    km2 = KaplanMeierFitter()
    med_low = km2.fit(df[df.high==0]["time"], df[df.high==0]["event"]).median_survival_time_
    print(f"\n[{cohort_id}] n={len(df)}  high={int(df.high.sum())} low={int((df.high==0).sum())}")
    print(f"  Cox high(vs low) HR={hr_high:.3f}  p={p:.3g}")
    print(f"  中位生存: high组={med_high}  low组={med_low}")
    print(f"  结论: 高分→{'差预后(HR>1)' if hr_high>1 else '好预后(HR<1)'}")
    return hr_high

for cid in ["UC_GENOME","GSE32894","TCGA_BLCA"]:
    check(cid, None)
