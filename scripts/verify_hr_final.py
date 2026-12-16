"""最终核验：用管线完全一致的 resistance_score 定义，算每个队列的连续HR + 二值high-vs-low HR + 中位生存，
确定真实方向。"""
import sys; sys.path.insert(0, "pipelines"); import _bootstrap
import pandas as pd, numpy as np
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.features.pathways import pathway_scores
from bladder_ici.features.signatures import resistance_program_score
import bladder_ici.utils.logging as blog
from lifelines import CoxPHFitter, KaplanMeierFitter
from lifelines.statistics import logrank_test

cfg = load_config(); log = blog.get_logger(demo=cfg.is_demo())
INC = ["myeloid","fibroblast_caf","endothelial","immune_exclusion"]
EXC = ["immune_effector","apm"]

def check(cid):
    co = load_cohort(cid, cfg, log)
    expr = co.expr
    labels = co.labels.dropna(subset=["os_months","os_event"])
    common = expr.columns.intersection(labels["patient_id"].astype(str))
    expr = expr[common]; labels = labels.set_index("patient_id").loc[common]
    pw = pathway_scores(expr)
    score = resistance_program_score(pw, include=INC, exclude=EXC, combine="mean")
    df = pd.DataFrame({"score": score.values, "time": labels["os_months"].values,
                       "event": labels["os_event"].values}).dropna()
    # 连续 score Cox → 每+1单位HR（与管线保存的一致）
    cph = CoxPHFitter(); cph.fit(df[["time","event","score"]], duration_col="time", event_col="event")
    hr_cont = float(np.exp(cph.params_["score"])); p_cont = float(cph.summary.loc["score","p"])
    # 二值 high vs low
    thr = df["score"].median(); df["high"]=(df["score"]>thr).astype(int)
    cph2=CoxPHFitter(); cph2.fit(df[["time","event","high"]], duration_col="time", event_col="event")
    hr_bin=float(np.exp(cph2.params_["high"])); p_bin=float(cph2.summary.loc["high","p"])
    km=KaplanMeierFitter(); mh=km.fit(df[df.high==1].time, df[df.high==1].event).median_survival_time_
    km2=KaplanMeierFitter(); ml=km2.fit(df[df.high==0].time, df[df.high==0].event).median_survival_time_
    cidx = float(cph.concordance_index_)
    print(f"\n[{cid}] n={len(df)}")
    print(f"  连续score HR(+1单位)={hr_cont:.3f} p={p_cont:.3g}  C-index={cidx:.3f}")
    print(f"  二值 high(vs low) HR={hr_bin:.3f} p={p_bin:.3g}")
    print(f"  中位生存: high={mh}  low={ml}")
    print(f"  方向: 连续HR<1→高分{'好' if hr_cont<1 else '差'}; 二值HR>1→高分差")

for c in ["UC_GENOME","GSE32894","TCGA_BLCA"]:
    try: check(c)
    except Exception as e: print(f"[{c}] ERR {e}")
