# -*- coding: utf-8 -*-
"""命题①证伪检验：病理基础模型 embedding(me_01..me_25) 编码的是真实形态信息吗？
逻辑: 3.7 把 me_01..me_25 定位为"形态学证据"。若这些主成分与任何可量化的真实
形态特征(核密度/组织占比/染色强度)都无显著相关 → 证伪: embedding 编码的不是形态,
其预后信号可能来自染色批次/扫描仪伪影。

输入:
  - outputs/metrics/b1_morphology_features.csv  (49例真实形态特征, 缩略图级)
  - data/interim/TCGA_BLCA/morphology.csv  (me_01..me_25)
方法: Spearman 相关, BH-FDR 校正。
输出: outputs/metrics/proposition1_embedding_vs_morphology.{csv,json}
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
FEAT = ROOT / "outputs" / "metrics" / "b1_morphology_features.csv"
MORPH_CSV = ROOT / "data" / "raw" / "TCGA_BLCA" / "morphology.csv"
OUT_CSV = ROOT / "outputs" / "metrics" / "proposition1_embedding_vs_morphology.csv"
OUT_JSON = ROOT / "outputs" / "metrics" / "proposition1_embedding_vs_morphology.json"

# 真实可解释形态特征(排除常量 TSR=0.30)
MORPH_FEATURES = [
    "tissue_fraction",        # 组织占比
    "tissue_area_mm2",        # 组织面积
    "nuclear_density_per_mm2",# 核密度
    "nuclear_density_cv",     # 核密度空间变异(CV)
    "dens_mean",              # 平均苏木精密度
    "hema_mean",              # 染色强度均值(苏木精)
    "hema_std",               # 染色强度标准差
    "nuclear_area_mean_px2",  # 核面积均值
    "nuclear_area_std_px2",   # 核面积标准差
]
ME = [f"me_{i:02d}" for i in range(1, 26)]


def bh_fdr(pvals):
    p = np.asarray(pvals, float)
    n = len(p)
    order = np.argsort(p)
    ranked = p[order] * n / (np.arange(n) + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(n)
    out[order] = ranked
    return np.clip(out, 0, 1)


def main():
    feat = pd.read_csv(FEAT)
    feat = feat[feat["status"] == "ok"].copy()
    feat["patient_id"] = feat["patient_id"].astype(str)
    morph = pd.read_csv(MORPH_CSV)
    pid_col = "patient_id" if "patient_id" in morph.columns else morph.columns[0]
    morph = morph.rename(columns={pid_col: "patient_id"})
    morph["patient_id"] = morph["patient_id"].astype(str)

    avail_me = [c for c in ME if c in morph.columns]
    avail_feat = [c for c in MORPH_FEATURES if c in feat.columns]
    merged = feat[["patient_id"] + avail_feat].merge(
        morph[["patient_id"] + avail_me], on="patient_id", how="inner")
    merged = merged.dropna()
    n = len(merged)
    print(f"===== 命题①: embedding vs 真实形态 (n={n}) =====")
    print(f"可用 me 主成分: {len(avail_me)} | 可用形态特征: {len(avail_feat)}")

    # ---- 相关矩阵 ----
    rows = []
    rho_matrix = pd.DataFrame(index=avail_me, columns=avail_feat, dtype=float)
    p_matrix = pd.DataFrame(index=avail_me, columns=avail_feat, dtype=float)
    for m in avail_me:
        for f in avail_feat:
            x, y = merged[m].values, merged[f].values
            if np.std(x) == 0 or np.std(y) == 0:
                rho, p = np.nan, np.nan
            else:
                rho, p = spearmanr(x, y)
            rho_matrix.loc[m, f] = rho
            p_matrix.loc[m, f] = p
            rows.append({"me": m, "feature": f, "rho": rho, "p_raw": p})
    res = pd.DataFrame(rows)
    res = res.dropna(subset=["p_raw"])
    res["p_fdr"] = bh_fdr(res["p_raw"].values)
    res["rho_abs"] = res["rho"].abs()
    res["sig_fdr"] = res["p_fdr"] < 0.05
    res.to_csv(OUT_CSV, index=False)

    # ---- 汇总 ----
    sig = res[res["sig_fdr"]]
    n_sig = int(len(sig))
    # 每个 me 最大 |rho|
    me_max = res.groupby("me")["rho_abs"].max().sort_values(ascending=False)
    # 有多少 me 与任一特征显著相关
    me_with_sig = res.groupby("me")["sig_fdr"].any()
    n_me_with_sig = int(me_with_sig.sum())
    # 染色相关: hema_mean / hema_std 显著的条数
    stain_sig = int(((res["feature"].isin(["hema_mean", "hema_std"])) & res["sig_fdr"]).sum())
    stain_n = int((res["feature"].isin(["hema_mean", "hema_std"])).sum())

    print(f"\n显著相关(FDR<0.05)对数: {n_sig} / {len(res)}")
    print(f"有显著相关的 me 主成分数: {n_me_with_sig} / {len(avail_me)}")
    print(f"与染色强度相关显著的对数: {stain_sig} / {stain_n}")

    print("\nTop 12 |rho|:")
    top = res.sort_values("rho_abs", ascending=False).head(12)
    for _, r in top.iterrows():
        s = "***" if r["sig_fdr"] else ""
        print(f"  {r['me']:7s} ~ {r['feature']:28s} ρ={r['rho']:+.3f}  p_fdr={r['p_fdr']:.3g} {s}")

    print("\n每个 me 的最大 |rho|:")
    for m, v in me_max.items():
        ns = "sig" if me_with_sig[m] else "ns"
        print(f"  {m}: max|ρ|={v:.3f} ({ns})")

    # ---- 证伪判定 ----
    # 判据1: 若没有任何 me 与真实形态显著相关 → 强证伪
    # 判据2: 若多数显著相关集中在染色强度(而非核密度/组织) → 提示编码的是染色而非形态
    verdict = []
    if n_me_with_sig == 0:
        verdict.append("强证伪: 无任何 me 主成分与真实形态特征显著相关 → embedding 不编码形态")
    elif n_me_with_sig <= 3:
        verdict.append(f"弱证伪/部分: 仅 {n_me_with_sig}/25 个 me 与形态相关 → embedding 大部分不编码可解释形态")
    else:
        verdict.append(f"未证伪: {n_me_with_sig}/25 个 me 与真实形态显著相关 → embedding 确实编码形态信息")
    if stain_sig >= stain_n * 0.5 and stain_sig > 0:
        verdict.append("注意: 显著相关多数集中在染色强度 → embedding 可能部分编码染色/批次信息")
    # 整体最大 |rho| 量级判断
    maxrho = float(me_max.max())
    if maxrho < 0.3:
        verdict.append(f"整体: 最大|ρ|={maxrho:.3f}<0.3, 即使显著效应量也很小 → 形态对 embedding 的解释力弱")

    summary = {
        "n_patients": n,
        "n_me": len(avail_me),
        "n_morph_features": len(avail_feat),
        "n_significant_pairs_fdr05": n_sig,
        "n_me_with_any_significant": n_me_with_sig,
        "stain_significant_pairs": stain_sig,
        "stain_total_pairs": stain_n,
        "max_abs_rho_overall": maxrho,
        "verdict": " | ".join(verdict),
    }
    OUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n===== 命题①判定 =====")
    for v in verdict:
        print(f"  → {v}")
    print(f"输出: {OUT_CSV}\n输出: {OUT_JSON}")
    print("DONE")


if __name__ == "__main__":
    main()
