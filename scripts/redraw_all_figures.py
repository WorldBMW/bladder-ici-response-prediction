"""按统一科研风格（fig_style）重绘全稿图：纯英文、色盲友好配色、误差棒、无图内标题。
所有数值从 outputs/metrics/*.csv 读取，不重跑分析。运行后需同步到 results/figures 并重生成 docx。"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score

import sys
sys.path.insert(0, str(Path(__file__).parent))
import fig_style as fs
fs.apply()

ROOT = Path(r"g:\predict\bladder-ici-response-prediction")
M = ROOT / "outputs" / "metrics"
OUT = ROOT / "outputs" / "figures"
OI = fs.OKABE_ITO
P = fs.PALETTE
rng = np.random.default_rng(2024)


def boot_auc_ci(y, score, n_boot=2000):
    y = np.asarray(y); s = np.asarray(score)
    if len(np.unique(y)) < 2:
        return (np.nan, np.nan)
    aucs = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        yb, sb = y[idx], s[idx]
        if len(np.unique(yb)) < 2:
            continue
        aucs.append(roc_auc_score(yb, sb))
    if not aucs:
        return (np.nan, np.nan)
    lo, hi = np.percentile(aucs, [2.5, 97.5])
    return (lo, hi)


def fmt_p(p):
    if pd.isna(p):
        return "ns"
    if p < 0.001:
        return "p<0.001"
    return f"p={p:.3f}"


# ---------------------------------------------------------------- SF1 特征消融
def redraw_sf1():
    df = pd.read_csv(M / "feature_ablation_oof.csv")
    names = {"clinical_only": "Clinical", "biomarkers_only": "Biomarkers",
             "pathway_only": "Pathway", "clinical+biomarkers": "Clinical +\nbiomarkers",
             "clinical+pathway": "Clinical +\npathway", "biomarkers+pathway": "Biomarkers +\npathway",
             "full": "Full model"}
    df["label"] = df["tag"].map(names)
    order = ["clinical_only", "biomarkers_only", "pathway_only",
             "clinical+biomarkers", "clinical+pathway", "biomarkers+pathway", "full"]
    df = df.set_index("tag").loc[order].reset_index()
    fig, ax = plt.subplots(figsize=(6.27, 3.48))
    colors = [OI["gray"]] * 6 + [OI["blue"]]
    x = np.arange(len(df))
    yerr = np.array([df["auc"] - df["auc_lower"], df["auc_upper"] - df["auc"]])
    ax.bar(x, df["auc"], color=colors, edgecolor="white", lw=0.5, yerr=yerr,
           capsize=4, error_kw={"ecolor": P["dark"], "lw": 1.2})
    ax.axhline(0.5, ls="--", color=OI["gray"], lw=1.2, label="Chance (AUC=0.5)")
    for i, v in enumerate(df["auc"]):
        ax.text(i, v + 0.015, f"{v:.3f}", ha="center", va="bottom", fontsize=10)
    ax.set_xticks(x); ax.set_xticklabels(df["label"], fontsize=10)
    ax.set_ylim(0, 0.95); ax.set_ylabel("OOF AUC (95% CI)")
    ax.set_xlabel("Feature-block combination")
    ax.legend(loc="upper left", frameon=False)
    fs.style_ax(ax, "y")
    fs.save(fig, OUT / "feature_ablation_oof.png")


# ---------------------------------------------------------------- fig3 已发表方法对比
def redraw_fig3():
    df = pd.read_csv(M / "published_comparison.csv")
    label_map = {"本研究 full_model (OOF)": "This study (full model, OOF)",
                 "TMB": "TMB", "PD-L1 IC": "PD-L1 IC",
                 "TIDE_exclusion (ssGSEA)": "TIDE exclusion (ssGSEA)",
                 "IMPRES (log-space)": "IMPRES (log-space)",
                 "Teff (ssGSEA)": "Teff (ssGSEA)", "IMPRES": "IMPRES"}
    df["label"] = df["method"].map(label_map)
    df = df.sort_values("auc", ascending=False).reset_index(drop=True)
    fig, axes = plt.subplots(1, 2, figsize=(6.27, 2.77), gridspec_kw={"width_ratios": [1, 1]})
    is_ours = df["method"].str.contains("full_model")
    colors = [OI["blue"] if o else OI["gray"] for o in is_ours]
    for axi, metric, xlab in [(axes[0], "auc", "AUC"), (axes[1], "ap", "Average precision")]:
        y = np.arange(len(df))[::-1]
        axi.barh(y, df[metric], color=colors, edgecolor="white")
        # full_model AUC CI（来自 feature_ablation_oof）
        if metric == "auc":
            full_ci = (0.686, 0.817)
            fi = df.index[df["method"].str.contains("full_model")][0]
            yi = y[fi]
            axi.errorbar(df.loc[fi, "auc"], yi,
                         xerr=[[df.loc[fi, "auc"] - full_ci[0]], [full_ci[1] - df.loc[fi, "auc"]]],
                         fmt="none", ecolor=P["dark"], lw=1.6, capsize=5)
        for i, v in enumerate(df[metric]):
            axi.text(v + 0.005, y[i], f"{v:.3f}", va="center", fontsize=10)
        axi.set_yticks(y); axi.set_yticklabels(df["label"], fontsize=10)
        axi.set_xlabel(f"{xlab} (IMvigor210, n=298 paired)")
        axi.set_xlim(0, df[metric].max() * 1.18)
        fs.style_ax(axi, "x")
    axes[0].set_ylabel("Method")
    fs.panel_label(axes[0], "A"); fs.panel_label(axes[1], "B")
    fig.tight_layout(w_pad=3.0)
    fs.save(fig, OUT / "published_comparison.png")


# ---------------------------------------------------------------- SF4 外部 AUC 柱状图（含 CI）
def redraw_sf4():
    df = pd.read_csv(M / "external_validation_combat_comparison.csv")
    nm = {"1_full_baseline": "Full model\n(0-filled)",
          "2_pathway_only_baseline": "Pathway only",
          "3_full_ComBat": "Full model\n+ ComBat",
          "4_common_feature_ComBat": "Common-feature\n+ ComBat"}
    df["label"] = df["model"].map(nm)
    cohorts = ["GSE176307", "GSE328930"]
    models = ["1_full_baseline", "2_pathway_only_baseline", "3_full_ComBat", "4_common_feature_ComBat"]
    fig, ax = plt.subplots(figsize=(6.27, 3.47))
    n_grp, n_cat = len(cohorts), len(models)
    bw = 0.2; xs = np.arange(n_grp)
    palette = [OI["gray"], OI["sky"], OI["blue"], OI["orange"]]
    for j, m in enumerate(models):
        sub = df.set_index("model").loc[m].set_index("cohort")
        vals = [sub.loc[c, "auc"] for c in cohorts]
        lo = [sub.loc[c, "auc"] - sub.loc[c, "auc_lower"] for c in cohorts]
        hi = [sub.loc[c, "auc_upper"] - sub.loc[c, "auc"] for c in cohorts]
        ax.bar(xs + (j - (n_cat - 1) / 2) * bw, vals, bw, color=palette[j],
               edgecolor="white", label=nm[m].replace("\n", " "),
               yerr=[lo, hi], capsize=3, error_kw={"ecolor": P["dark"], "lw": 1.0})
    ax.axhline(0.5, ls="--", color=OI["gray"], lw=1.2)
    ax.set_xticks(xs); ax.set_xticklabels([f"{c} (n={df[df.cohort==c]['n'].iloc[0]})" for c in cohorts])
    ax.set_ylabel("External AUC (95% CI)")
    ax.set_ylim(0.25, 0.92)
    ax.legend(fontsize=9, frameon=False, ncol=2, loc="upper left")
    fs.style_ax(ax, "y")
    fs.save(fig, OUT / "external_combat_auc_bars.png")


# ---------------------------------------------------------------- fig5 形态学（去达标线，报 ΔC-index + LRT p）
def redraw_fig5():
    df = pd.read_csv(M / "trace_model_survival_comparison.csv")
    nm = {"gigapath_slide_20x": "GigaPath (20×)", "chief_10x": "CHIEF (10×)",
          "titan_20x": "TiTAN (20×)", "ensemble_3model": "Three-model ensemble"}
    df["label"] = df["model"].map(nm)
    df = df.sort_values("cindex_increment", ascending=True).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(6.27, 3.31))
    y = np.arange(len(df))
    sig = df["LRT_p"] < 0.05
    colors = [OI["blue"] if s else OI["gray"] for s in sig]
    ax.barh(y, df["cindex_increment"], color=colors, edgecolor="white")
    ax.axvline(0, color=OI["gray"], lw=1.0)
    for i, row in df.iterrows():
        ax.text(row["cindex_increment"] + 0.002, y[i],
                f"Δ={row['cindex_increment']:+.3f}  {fmt_p(row['LRT_p'])}",
                va="center", fontsize=10)
    ax.set_yticks(y); ax.set_yticklabels(df["label"], fontsize=11)
    ax.set_xlabel("Δ C-index when added to clinical baseline (TCGA-BLCA, n=380)")
    fs.style_ax(ax, "x")
    fs.save(fig, OUT / "morphology_univariate_cindex.png")


# ---------------------------------------------------------------- SF7 形态学-耐药相关
def redraw_sf7():
    df = pd.read_csv(M / "cross_modal_correlation.csv").sort_values("rho").reset_index(drop=True)
    df["pc"] = df["feature"].str.replace("me_", "PC ")
    fig, ax = plt.subplots(figsize=(6.27, 2.51))
    def col(fdr):
        if fdr < 0.05: return OI["blue"]
        if fdr < 0.10: return OI["orange"]
        return OI["gray"]
    colors = [col(f) for f in df["fdr"]]
    x = np.arange(len(df))
    ax.bar(x, df["rho"], color=colors, edgecolor="white")
    ax.axhline(0, color=OI["gray"], lw=1.0)
    ax.set_xticks(x); ax.set_xticklabels(df["pc"], rotation=90, fontsize=8)
    ax.set_ylabel("Spearman ρ (vs resistance program score)")
    ax.set_xlabel("Morphological principal component")
    ax.set_ylim(-0.18, 0.30)
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=OI["blue"], label="FDR<0.05"),
               Patch(facecolor=OI["orange"], label="FDR<0.10"),
               Patch(facecolor=OI["gray"], label="FDR≥0.10")]
    ax.legend(handles=handles, frameon=False, fontsize=9, loc="upper left")
    fs.style_ax(ax, "y")
    fs.save(fig, OUT / "cross_modal_correlation_bar.png")


# ---------------------------------------------------------------- SF8 亚组森林图（bootstrap 95% CI）
def redraw_sf8():
    oof = pd.read_csv(M / "response_oof.csv")
    # 统一主键列名
    pid_col = [c for c in oof.columns if c in ("patient_id", "PatientID", "id")][0]
    y_col = [c for c in oof.columns if c in ("response", "y", "Response")][0]
    oof = oof[[pid_col, y_col, "prob"]].rename(columns={pid_col: "patient_id", y_col: "y"})
    master = pd.read_csv(ROOT / "data" / "processed" / "IMvigor210_master.csv")
    master["patient_id"] = master["patient_id"].astype(str)
    oof["patient_id"] = oof["patient_id"].astype(str)
    d = oof.merge(master[["patient_id", "tmb", "immune_phenotype", "prior_bcg", "sex"]],
                  on="patient_id", how="left")
    def mask(sub, strat):
        if strat == "TMB_high":
            return (d["tmb"] < 8) if sub == "TMB<8" else (d["tmb"] >= 8)
        if strat == "immune_phenotype":
            return d["immune_phenotype"] == sub
        if strat == "prior_bcg":
            return d["prior_bcg"] == sub
        if strat == "sex":
            return d["sex"] == sub
    subg = pd.read_csv(M / "subgroup_all_extended.csv")
    rows = []
    for _, r in subg.iterrows():
        m = mask(r["subgroup"], r["stratification"])
        sub = d[m].dropna(subset=["y", "prob"])
        if len(np.unique(sub["y"])) < 2:
            lo = hi = np.nan
        else:
            lo, hi = boot_auc_ci(sub["y"], sub["prob"], 2000)
        rows.append((r["stratification"], r["subgroup"], int(r["n"]), r["auc"], lo, hi))
    res = pd.DataFrame(rows, columns=["strat", "subgroup", "n", "auc", "lo", "hi"])
    strat_nm = {"TMB_high": "TMB", "immune_phenotype": "Immune phenotype",
                "prior_bcg": "Prior BCG", "sex": "Sex"}
    sub_nm = {"TMB<8": "<8 mut/Mb", "TMB>=8": "≥8 mut/Mb",
              "desert": "desert", "excluded": "excluded", "inflamed": "inflamed",
              "N": "No", "Y": "Yes", "F": "Female", "M": "Male"}
    res["label"] = res.apply(lambda r: f"{strat_nm[r['strat']]}: {sub_nm[r['subgroup']]} (n={r['n']})", axis=1)
    res = res.iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(6.27, 4.35))
    y = np.arange(len(res))
    ax.errorbar(res["auc"], y, xerr=[res["auc"] - res["lo"], res["hi"] - res["auc"]],
                fmt="o", color=OI["blue"], ecolor=OI["blue"], elinewidth=1.6, capsize=4, ms=6)
    ax.axvline(0.5, ls="--", color=OI["gray"], lw=1.2, label="Chance (AUC=0.5)")
    ax.set_yticks(y); ax.set_yticklabels(res["label"], fontsize=10)
    ax.set_xlabel("OOF AUC (95% CI, bootstrap)")
    ax.set_xlim(0, 1.02)
    for i, r in res.iterrows():
        ax.text(1.01, i, f"{r['auc']:.3f}", va="center", ha="left", fontsize=9)
    ax.legend(frameon=False, loc="upper left")
    fs.style_ax(ax, "x")
    fs.save(fig, OUT / "subgroup_auc_forest.png")
    # 同时保存带 CI 的表，供补充材料
    res.to_csv(M / "subgroup_auc_bootstrap_ci.csv", index=False)
    print("saved subgroup bootstrap CI table")


# ---------------------------------------------------------------- fig6 程序 AUC（英文 + 显著性标记）
def redraw_fig6():
    df = pd.read_csv(M / "mechanism_program_vs_response.csv")
    progs = ["immune_effector", "tcell_inflamed", "apm", "checkpoint", "myeloid",
             "fibroblast_caf", "endothelial", "immune_exclusion", "proliferation",
             "resistance_score", "response_score"]
    df = df[df["program"].isin(progs)]
    fig, ax = plt.subplots(figsize=(6.27, 2.48))
    x = np.arange(len(progs)); bw = 0.38
    for j, (coh, col) in enumerate([("IMvigor210", OI["blue"]), ("GSE176307", OI["orange"])]):
        sub = df[df["cohort"] == coh].set_index("program").reindex(progs).reset_index()
        ax.bar(x + (j - 0.5) * bw, sub["auc"], bw, color=col, edgecolor="white",
               label=f"{coh} (n={int(sub['n'].iloc[0])})")
        for i, r in sub.iterrows():
            xi = x[i] + (j - 0.5) * bw
            ax.text(xi, r["auc"] + 0.012, f"{r['auc']:.2f}", ha="center", fontsize=7.5, color=P["dark"])
            if r["p_value"] < 0.05:
                ax.text(xi, r["auc"] + 0.030, "*",
                        ha="center", fontsize=13, color=P["dark"], fontweight="bold")
    ax.axhline(0.5, ls="--", color=OI["gray"], lw=1.2, label="Chance (AUC=0.5)")
    ax.set_xticks(x); ax.set_xticklabels([p.replace("_", " ") for p in progs], rotation=40, ha="right", fontsize=9)
    ax.set_ylabel("AUC (program → ICI response)")
    ax.set_ylim(0, 0.85)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    fs.style_ax(ax, "y")
    fs.save(fig, OUT / "mechanism_program_response_auc.png")


# ---------------------------------------------------------------- SF6 耐药程序分分布箱线图（英文标签）
def redraw_sf6():
    df = pd.read_csv(M / "resistance_score_cohort_consistency.csv")
    # 用原始长表画箱线；若仅有汇总则用误差棒
    raw_path = M / "resistance_score_by_cohort.csv"
    fig, ax = plt.subplots(figsize=(6.27, 3.76))
    if raw_path.exists():
        raw = pd.read_csv(raw_path)
        cohorts = ["IMvigor210", "UC_GENOME", "GSE32894", "TCGA_BLCA"]
        data = [raw[raw["cohort"] == c]["resistance_score"].dropna().values for c in cohorts]
        bp = ax.boxplot(data, labels=cohorts, patch_artist=True, widths=0.55,
                        showfliers=False)
        for patch in bp["boxes"]:
            patch.set_facecolor(OI["sky"]); patch.set_edgecolor(P["dark"])
        for med in bp["medians"]:
            med.set_color(P["dark"]); med.set_linewidth(1.6)
    else:
        ax.bar(df["cohort"], df["mean"], yerr=df["std"], color=OI["sky"],
               edgecolor="white", capsize=4)
    ax.set_ylabel("Resistance program score")
    fs.style_ax(ax, "y")
    fs.save(fig, OUT / "resistance_score_cohort_boxplot.png")


# ---------------------------------------------------------------- fig7A 单细胞组成（可读英文图例）
def redraw_fig7a():
    df = pd.read_csv(M / "scrna_celltype_composition.csv")
    order_samples = ["BC1", "BC2", "BC3", "BC4", "BC5", "BC6", "BC7", "BCN"]
    cts = ["Epithelial_tumor", "Neutrophil", "SPP1_macrophage", "Macrophage",
           "T_cell", "Plasma", "Smooth_muscle"]
    ct_nm = {"Epithelial_tumor": "Tumor epithelial", "Neutrophil": "Neutrophil",
             "SPP1_macrophage": "SPP1+ macrophage", "Macrophage": "Macrophage",
             "T_cell": "T cell", "Plasma": "Plasma cell", "Smooth_muscle": "Smooth muscle"}
    pal = [OI["sky"], OI["orange"], OI["blue"], OI["green"], OI["pink"], OI["vermil"], OI["gray"]]
    # 必须用 n 列做权重（crosstab 默认计行数会丢计数，导致人工等分）
    mat = df.pivot_table(index="sample", columns="cell_type", values="n",
                         fill_value=0, aggfunc="sum").reindex(index=order_samples, columns=cts, fill_value=0)
    frac = mat.div(mat.sum(axis=1), axis=0)
    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    x = np.arange(len(order_samples)); bottom = np.zeros(len(order_samples))
    for j, ct in enumerate(cts):
        vals = frac[ct].values
        ax.bar(x, vals, bottom=bottom, color=pal[j], edgecolor="white", lw=0.4, label=ct_nm[ct])
        bottom += vals
    ax.set_xticks(x); ax.set_xticklabels(order_samples, fontsize=10)
    ax.set_ylabel("Cell-type fraction")
    ax.set_ylim(0, 1.0)
    ax.legend(fontsize=8, frameon=False, bbox_to_anchor=(1.01, 1), loc="upper left")
    fs.style_ax(ax, "y")
    fig.tight_layout()
    fs.save(fig, OUT / "scrna_composition.png")


# ---------------------------------------------------------------- fig7C 零分布（标清 observed 与 fold）
def redraw_fig7c():
    null = pd.read_csv(M / "scrna_enrichment_nulltest.csv")
    row = null[(null["program"] == "fibroblast_caf") & (null["cell_type"] == "Epithelial_tumor")].iloc[0]
    obs, nm, ns = row["observed"], row["null_mean"], row["null_std"]
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    xs = np.linspace(0, max(obs + 0.5, nm + 4 * ns), 400)
    from math import erf, sqrt
    pdf = np.exp(-0.5 * ((xs - nm) / ns) ** 2) / (ns * np.sqrt(2 * np.pi))
    ax.fill_between(xs, pdf, color=OI["sky"], alpha=0.6, label="Null (500 matched gene sets)")
    ax.axvline(obs, color=OI["orange"], lw=2.2, label=f"Observed = {obs:.4f}")
    ax.axvline(nm, color=OI["gray"], ls="--", lw=1.2, label=f"Null mean = {nm:.3f}")
    fold = row["fold_enrichment"]
    ax.text(0.97, 0.95,
            f"Fold vs null mean = {fold:.3f}\nEmpirical p = {row['p_value']:.3f}\nn = 31,886 epithelial cells",
            transform=ax.transAxes, ha="right", va="top", fontsize=9,
            bbox=dict(boxstyle="round", fc="white", ec=OI["gray"], alpha=0.9))
    ax.set_xlabel("Mean expression of gene set")
    ax.set_ylabel("Density")
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    fs.style_ax(ax, "both")
    fs.save(fig, OUT / "scrna_resistance_null_dist.png")


if __name__ == "__main__":
    redraw_sf1()
    redraw_fig3()
    redraw_sf4()
    redraw_fig5()
    redraw_sf7()
    redraw_sf8()
    redraw_fig6()
    redraw_sf6()
    redraw_fig7a()
    redraw_fig7c()
    print("ALL DONE")
