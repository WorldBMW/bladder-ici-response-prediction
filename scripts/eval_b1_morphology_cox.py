# -*- coding: utf-8 -*-
"""B1 可解释形态学特征的 Cox 预后增量评估（与 me_01..me_25 同口径可比）。
读 outputs/metrics/b1_morphology_features.csv + TCGA labels/clinical，
对每个形态特征(连续)做: 单变量 C-index + 临床基线(age/stage)之上的 ΔC-index + LRT p。
输出: outputs/metrics/b1_morphology_cox.csv
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import chi2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort, preprocess
from bladder_ici.models import SurvivalExperiment

FEAT = ROOT / "outputs" / "metrics" / "b1_morphology_features.csv"
OUT = ROOT / "outputs" / "metrics" / "b1_morphology_cox.csv"
# 候选连续形态特征
MORPH_COLS = ["tsr", "nuclear_density_per_mm2", "nuclear_density_cv",
              "hema_mean", "hema_std", "dens_mean", "tissue_fraction",
              "nuclear_area_mean_px2"]


def main():
    cfg = load_config()
    surv = SurvivalExperiment(cfg)
    tcga = load_cohort("TCGA_BLCA", cfg, __import__("bladder_ici.utils.logging", fromlist=["get_logger"]).get_logger(demo=False))
    time_col, event_col = cfg.survival.time_col, cfg.survival.event_col

    df = tcga.labels.merge(tcga.clinical, on="patient_id", how="left")
    df["patient_id"] = df["patient_id"].astype(str)
    df = df.set_index("patient_id")

    feat = pd.read_csv(FEAT)
    feat["patient_id"] = feat["patient_id"].astype(str)
    # 每患者取首张（选片已是一张/患者；多片取均值）
    feat = feat.groupby("patient_id", as_index=False)[MORPH_COLS].mean()
    feat = feat.set_index("patient_id")

    df = df.join(feat, how="inner")
    print("配对患者数:", len(df), "有生存:", df[event_col].notna().sum())

    clinical_base = ["age"] + [c for c in ["stage", "grade"] if c in df.columns]
    base_df = preprocess.encode_categorical(df[clinical_base + [time_col, event_col]].dropna())
    cph0 = surv.fit_cox(base_df, [c for c in base_df.columns if c not in (time_col, event_col)],
                        time_col, event_col)
    c0 = float(cph0.concordance_index_)
    print(f"临床基线 C-index = {c0:.3f}  (n={len(base_df)})")

    rows = []
    for col in MORPH_COLS:
        sub = df[[col, time_col, event_col]].dropna()
        if len(sub) < 30 or sub[col].std() == 0:
            print(f"  {col}: 跳过 (n={len(sub)})")
            continue
        # 单变量 C-index
        r = surv.univariate_score(df.reset_index(), col, time_col, event_col)
        uni_c = float(r.c_index) if np.isfinite(r.c_index) else np.nan
        # 增量
        mdf = preprocess.encode_categorical(
            df[clinical_base + [col, time_col, event_col]].dropna())
        feat_cols = [c for c in mdf.columns if c not in (time_col, event_col)]
        cph1 = surv.fit_cox(mdf, feat_cols, time_col, event_col)
        c1 = float(cph1.concordance_index_)
        df_lrt = cph1.params_.shape[0] - cph0.params_.shape[0]
        D = -2 * (float(cph0.log_likelihood_) - float(cph1.log_likelihood_))
        p_lrt = float(1 - chi2.cdf(D, df_lrt)) if df_lrt > 0 else np.nan
        rows.append({"feature": col, "n": len(mdf), "univariate_cindex": uni_c,
                     "baseline_cindex": c0, "cindex_with_feature": c1,
                     "delta_cindex": c1 - c0, "LRT_p": p_lrt})
        print(f"  {col:30s} n={len(mdf):3d}  uni_C={uni_c:.3f}  ΔC={c1-c0:+.3f}  LRT_p={p_lrt:.3g}")

    # 全形态特征联合增量
    avail = [c for c in MORPH_COLS if df[c].notna().sum() >= 30]
    mdf = preprocess.encode_categorical(df[clinical_base + avail + [time_col, event_col]].dropna())
    feat_cols = [c for c in mdf.columns if c not in (time_col, event_col)]
    cph1 = surv.fit_cox(mdf, feat_cols, time_col, event_col)
    c1 = float(cph1.concordance_index_)
    df_lrt = cph1.params_.shape[0] - cph0.params_.shape[0]
    D = -2 * (float(cph0.log_likelihood_) - float(cph1.log_likelihood_))
    p_lrt = float(1 - chi2.cdf(D, df_lrt)) if df_lrt > 0 else np.nan
    rows.append({"feature": "ALL_morphology_joint", "n": len(mdf),
                 "univariate_cindex": np.nan, "baseline_cindex": c0,
                 "cindex_with_feature": c1, "delta_cindex": c1 - c0, "LRT_p": p_lrt})
    print(f"  {'ALL_morphology_joint':30s} n={len(mdf):3d}  ΔC={c1-c0:+.3f}  LRT_p={p_lrt:.3g}")

    pd.DataFrame(rows).to_csv(OUT, index=False)
    print("输出:", OUT)
    print("DONE")


if __name__ == "__main__":
    main()
