# -*- coding: utf-8 -*-
"""命题②证伪检验：形态学(me_01..me_25)的预后增量是否独立于转录组？
管线与 pipelines/run_step3_pathology_branch.py 完全同口径（同基线 age+stage、
同 Cox penalizer=0.1、同 LRT），保证可比、可证伪。

模型（同一批患者，交集非空）:
  M0 = 临床基线 (age + stage)
  M1 = M0 + 转录组通路程序分 (6 个: myeloid/fibroblast_caf/endothelial/
                              immune_exclusion/immune_effector/apm)
  M2 = M1 + 形态学 me_01..me_25

检验:
  - 复现 3.7: M_morph(=M0+me) vs M0 → ΔC 应≈0.078 (自检管线一致)
  - 命题②:   M2 vs M1 → ΔC + LRT p
      证伪判据: p>0.05 → 控制转录组后形态增量消失 → 形态非独立信息源
  - 参照:     M1 vs M0 → 转录组在临床之上的增量
输出: outputs/metrics/proposition2_transcriptome_control.{csv,json}
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import chi2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort, preprocess
from bladder_ici.features import pathway_scores
from bladder_ici.models import SurvivalExperiment
import bladder_ici.utils.logging as blog

OUT_CSV = ROOT / "outputs" / "metrics" / "proposition2_transcriptome_control.csv"
OUT_JSON = ROOT / "outputs" / "metrics" / "proposition2_transcriptome_control.json"
# 与论文一致的 6 个核心通路程序
PROGRAMS = ["myeloid", "fibroblast_caf", "endothelial",
            "immune_exclusion", "immune_effector", "apm"]
MORPH = [f"me_{i:02d}" for i in range(1, 26)]


def lrt(cph0, cph1):
    ll0, ll1 = float(cph0.log_likelihood_), float(cph1.log_likelihood_)
    ddf = cph1.params_.shape[0] - cph0.params_.shape[0]
    D = -2 * (ll0 - ll1)
    p = float(1 - chi2.cdf(D, ddf)) if ddf > 0 else np.nan
    return D, ddf, p


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    tcga = load_cohort("TCGA_BLCA", cfg, log)
    surv = SurvivalExperiment(cfg)
    time_col, event_col = cfg.survival.time_col, cfg.survival.event_col

    pw = pathway_scores(tcga.expr)
    print(f"[自检] pathway_scores 列: {list(pw.columns)}  n={len(pw)}")
    df = tcga.labels.merge(tcga.clinical, on="patient_id", how="left")
    df = df.merge(tcga.morphology, on="patient_id", how="left")
    df = df.merge(pw.reset_index(), on="patient_id", how="left")
    df = df.set_index("patient_id")

    clinical_base = ["age"] + [c for c in ["stage", "grade"] if c in df.columns]
    avail_prog = [c for c in PROGRAMS if c in df.columns]
    avail_morph = [c for c in MORPH if c in df.columns]
    print(f"临床基线: {clinical_base}")
    print(f"通路分(可用): {avail_prog}")
    print(f"形态(可用): {len(avail_morph)} 个 me_01..me_25")

    rows = []

    def fit(feature_cols, label, base_df=None):
        cols = list(dict.fromkeys(clinical_base + feature_cols + [time_col, event_col]))
        sub = (base_df if base_df is not None else df)[cols].dropna()
        enc = preprocess.encode_categorical(sub)
        feats = [c for c in enc.columns if c not in (time_col, event_col)]
        cph = surv.fit_cox(enc, feats, time_col, event_col)
        return cph, len(sub)

    # 严格证伪检验: 所有模型统一在同一患者集上拟合(嵌套模型, LRT 才合法)
    all_cols = list(dict.fromkeys(clinical_base + avail_prog + avail_morph + [time_col, event_col]))
    df_common = df[all_cols].dropna()
    n_common = len(df_common)
    print(f"\n[严格检验] 统一患者集(临床∩通路∩形态∩生存): n={n_common}")
    print("[注] 原 3.7 用 per-model dropna(基线 n=406/形态 n=380)复现出 ΔC≈0.078;")
    print("     此处全部统一到 n_common 做严格嵌套 LRT, 数值可能与原文小数位略有差异。")

    # M0 临床
    cph0, n0 = fit([], "M0 clinical", base_df=df_common)
    # M1 临床+通路
    cph1, n1 = fit(avail_prog, "M1 clinical+pathway", base_df=df_common)
    # M2 临床+通路+形态
    cph2, n2 = fit(avail_prog + avail_morph, "M2 clinical+pathway+morph", base_df=df_common)
    # M_morph 临床+形态 (统一集上的 3.7 口径)
    cphM, nM = fit(avail_morph, "M_morph clinical+morph", base_df=df_common)

    c0 = float(cph0.concordance_index_)
    c1 = float(cph1.concordance_index_)
    c2 = float(cph2.concordance_index_)
    cM = float(cphM.concordance_index_)

    print("\n===== C-index =====")
    print(f"  M0 clinical            : {c0:.3f}  (n={n0})")
    print(f"  M1 clinical+pathway    : {c1:.3f}  (n={n1})")
    print(f"  M2 +morphology         : {c2:.3f}  (n={n2})")
    print(f"  M_morph clinical+morph : {cM:.3f}  (n={nM})  [3.7 复现]")

    def row(name, cph_a, cph_b, na, nb, desc):
        D, ddf, p = lrt(cph_a, cph_b)
        ca = float(cph_a.concordance_index_)
        cb = float(cph_b.concordance_index_)
        r = {"comparison": name, "desc": desc, "n": nb,
             "C_baseline": round(ca, 4), "C_full": round(cb, 4),
             "delta_C": round(cb - ca, 4),
             "LRT_D": round(D, 3), "LRT_df": int(ddf), "LRT_p": p}
        rows.append(r)
        sig = "***" if p < 0.001 else ("**" if p < 0.01 else ("*" if p < 0.05 else "ns"))
        print(f"  {name:28s} ΔC={cb-ca:+.4f}  LRT p={p:.4g} {sig}  ({desc})")
        return r

    print("\n===== 增量检验 =====")
    row("3.7_repro: morph vs clinical", cph0, cphM, n0, nM,
        "复现3.7: 形态在临床之上的增量(应≈+0.078)")
    row("pathway vs clinical", cph0, cph1, n0, n1,
        "转录组通路在临床之上的增量")
    row("PROP2: morph vs (clinical+pathway)", cph1, cph2, n1, n2,
        "★命题②: 控制转录组后,形态的独立增量")

    out = pd.DataFrame(rows)
    out.to_csv(OUT_CSV, index=False)

    # 证伪判定
    prop2 = out[out["comparison"].str.startswith("PROP2")].iloc[0]
    verdict = "PASS(未证伪): 控制转录组后形态仍显著" if prop2["LRT_p"] < 0.05 \
        else "FAIL(证伪): 控制转录组后形态增量消失(p>0.05),形态非独立信息源"
    summary = {"n_common": int(n_common),
               "C_M0": c0, "C_M1": c1, "C_M2": c2, "C_M_morph": cM,
               "delta_morph_over_clinical_37repro": round(cM - c0, 4),
               "delta_morph_over_pathway_PROP2": round(c2 - c1, 4),
               "prop2_LRT_p": float(prop2["LRT_p"]),
               "verdict": verdict}
    OUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # ===== 敏感性: 更强的转录组控制 =====
    print("\n===== 敏感性检验 =====")
    # S1: 控制全部 9 个通路程序(含 proliferation/checkpoint/tcell_inflamed)
    all_prog = [c for c in pw.columns if c in df_common.columns]
    cph1a, _ = fit(all_prog, "M1 all9", base_df=df_common)
    cph2a, _ = fit(all_prog + avail_morph, "M2 all9+morph", base_df=df_common)
    Da, dfa, pa = lrt(cph1a, cph2a)
    c1a = float(cph1a.concordance_index_); c2a = float(cph2a.concordance_index_)
    rows.append({"comparison": "SENS1: morph vs (clinical+ALL9_pathway)",
                 "desc": "控制全部9个通路程序后形态增量", "n": n_common,
                 "C_baseline": round(c1a, 4), "C_full": round(c2a, 4),
                 "delta_C": round(c2a - c1a, 4), "LRT_D": round(Da, 3),
                 "LRT_df": int(dfa), "LRT_p": pa})
    print(f"  S1 控制全部9通路后  ΔC={c2a-c1a:+.4f}  p={pa:.4g}  "
          f"{'*' if pa < 0.05 else 'ns'}")

    # S2: 控制全转录组前10主成分(最强转录组对照)
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler
    expr = tcga.expr
    # expr 可能是 基因×样本 或 样本×基因; 统一成 样本×基因
    if hasattr(expr, "index") and str(expr.index.name) == "patient_id":
        X = expr
    else:
        X = expr.T if expr.shape[0] > expr.shape[1] else expr
    common_patients = df_common.index.intersection(X.index)
    Xc = X.loc[common_patients].fillna(0.0).values
    Xc = StandardScaler().fit_transform(Xc)
    pcs = PCA(n_components=min(10, Xc.shape[0] - 1, Xc.shape[1])).fit_transform(Xc)
    pc_df = pd.DataFrame(pcs, index=common_patients,
                         columns=[f"expr_PC{i+1}" for i in range(pcs.shape[1])])
    df_s2 = df_common.join(pc_df, how="inner")
    pc_cols = list(pc_df.columns)
    cph1b, nb = fit(pc_cols, "M1 exprPC", base_df=df_s2)
    cph2b, _ = fit(pc_cols + avail_morph, "M2 exprPC+morph", base_df=df_s2)
    Db, dfb, pb = lrt(cph1b, cph2b)
    c1b = float(cph1b.concordance_index_); c2b = float(cph2b.concordance_index_)
    rows.append({"comparison": "SENS2: morph vs (clinical+expr_PC1-10)",
                 "desc": "控制全转录组前10主成分后形态增量", "n": nb,
                 "C_baseline": round(c1b, 4), "C_full": round(c2b, 4),
                 "delta_C": round(c2b - c1b, 4), "LRT_D": round(Db, 3),
                 "LRT_df": int(dfb), "LRT_p": pb})
    print(f"  S2 控制全转录组PC1-10后  ΔC={c2b-c1b:+.4f}  p={pb:.4g}  "
          f"{'*' if pb < 0.05 else 'ns'}  (n={nb})")

    out = pd.DataFrame(rows)
    out.to_csv(OUT_CSV, index=False)
    summary["sens1_all9_delta_C"] = round(c2a - c1a, 4)
    summary["sens1_all9_LRT_p"] = float(pa)
    summary["sens2_exprPC_delta_C"] = round(c2b - c1b, 4)
    summary["sens2_exprPC_LRT_p"] = float(pb)
    summary["robust"] = bool(pa < 0.05 and pb < 0.05)
    OUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n===== 命题②判定 =====")
    print(f"  控制6通路后形态增量 ΔC = {c2-c1:+.4f}, LRT p = {prop2['LRT_p']:.4g}")
    print(f"  敏感性: 控制全部9通路 p={pa:.4g}; 控制全转录组PC1-10 p={pb:.4g}")
    print(f"  → {verdict}" + (" (三个对照全部显著, 结论稳健)" if summary["robust"] else " (部分对照不显著, 需谨慎)"))
    print(f"  (3.7 复现 ΔC = {cM-c0:+.4f}, 原文≈+0.078)")
    print(f"输出: {OUT_CSV}")
    print(f"输出: {OUT_JSON}")
    print("DONE")


if __name__ == "__main__":
    main()
