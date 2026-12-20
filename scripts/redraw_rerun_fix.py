"""重跑轻量分析修图：SF6 箱线（须线颜色统一）+ SF9A SHAP 蜂群（左标签裁切）。
复现 run_extra_experiments 的数据加载，仅改绘图样式，不改动分析逻辑。导出 PNG+PDF。"""
from __future__ import annotations
import warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np, pandas as pd, joblib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sys
sys.path.insert(0, str(Path(__file__).parent))
import fig_style as fs
fs.apply()
OI = fs.OKABE_ITO; P = fs.PALETTE
from matplotlib import font_manager
avail = {f.name for f in font_manager.fontManager.ttflist}
FONT = "Arial" if "Arial" in avail else "DejaVu Sans"
plt.rcParams["font.family"] = FONT

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipelines"))
import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.features import pathway_scores, resistance_program_score
from bladder_ici.utils import logging as blog
from bladder_ici.pipeline import build_response_table
OUT = ROOT / "outputs" / "figures"


def redraw_sf6(cfg, log):
    log.info("===== SF6 boxplot redraw =====")
    dist = {}
    for cid in ["IMvigor210", "UC_GENOME", "GSE32894", "TCGA_BLCA"]:
        c = load_cohort(cid, cfg, log)
        pw = pathway_scores(c.expr)
        rp = cfg.features.resistance_program
        res = resistance_program_score(pw, include=list(rp.include),
                                       exclude=list(rp.exclude), combine=rp.combine)
        dist[cid] = res.dropna().values
    cohorts = list(dist.keys())
    fig, ax = plt.subplots(figsize=(6.27, 4.18))
    data = [dist[k] for k in cohorts]
    bp = ax.boxplot(data, tick_labels=cohorts, patch_artist=True, showfliers=False,
                    medianprops=dict(color=P["dark"], lw=1.8),
                    whiskerprops=dict(color=P["dark"], lw=1.3),
                    capprops=dict(color=P["dark"], lw=1.3),
                    boxprops=dict(edgecolor=P["dark"], lw=1.2))
    palette = [OI["blue"], OI["green"], OI["orange"], OI["pink"]]
    for patch, c in zip(bp["boxes"], palette):
        patch.set_facecolor(c); patch.set_alpha(0.78)
    ax.set_ylabel("Resistance program score", fontsize=11)
    ax.axhline(0, color="#9CA3AF", ls="--", lw=0.9)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    ax.grid(True, axis="y", color="#E2E8F0", lw=0.7, alpha=0.8)
    fig.subplots_adjust(left=0.12, right=0.96, top=0.96, bottom=0.12)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"resistance_score_cohort_boxplot.{ext}", dpi=300,
                    facecolor="white")
    plt.close(fig); print("sf6 saved")


def redraw_sf9a_beeswarm(cfg, log):
    log.info("===== SF9A SHAP beeswarm redraw =====")
    model = joblib.load(ROOT / "outputs" / "models" / "response_final.joblib")
    feat_names = joblib.load(ROOT / "outputs" / "models" / "response_feature_names.joblib")
    train = load_cohort("IMvigor210", cfg, log)
    table = build_response_table(cfg, train)
    X = table.X[feat_names]; y = table.y
    import shap
    from sklearn.pipeline import Pipeline
    from _sklearn_compat import patch_legacy_model
    inner = model.calibrated_classifiers_[0].estimator if hasattr(model, "calibrated_classifiers_") else model
    pre = Pipeline(inner.steps[:-1]); clf = inner.steps[-1][1]
    patch_legacy_model(model, X)
    X_in = pre.transform(X)
    sel = getattr(inner, "named_steps", {}).get("feat")
    if sel is not None and hasattr(sel, "get_support"):
        mask = sel.get_support()
        selected_names = [feat_names[i] for i, ok in enumerate(mask) if ok]
    else:
        selected_names = list(feat_names)
    explainer = shap.TreeExplainer(clf)
    sv = explainer.shap_values(X_in)
    if isinstance(sv, list): sv = sv[1]
    elif isinstance(sv, np.ndarray) and sv.ndim == 3: sv = sv[:, :, 1]
    sv = np.asarray(sv)
    X_in_df = pd.DataFrame(X_in, columns=selected_names)
    plt.figure(figsize=(11, 7))
    shap.summary_plot(sv, X_in_df, feature_names=selected_names, show=False, max_display=15)
    plt.gcf().subplots_adjust(left=0.32, right=0.96, top=0.96, bottom=0.10)
    for ext in ("png", "pdf"):
        plt.savefig(OUT / f"shap_beeswarm.{ext}", dpi=300, facecolor="white")
    plt.close("all"); print("sf9a beeswarm saved")


if __name__ == "__main__":
    cfg = load_config()
    log = blog.get_logger("redraw_rerun_fix")
    redraw_sf6(cfg, log)
    redraw_sf9a_beeswarm(cfg, log)
    print("RERUN FIX DONE")
