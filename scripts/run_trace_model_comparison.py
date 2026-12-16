"""减分2：对比 TRACE 多个 slide-level 嵌入模型在 TCGA-BLCA 生存上的表现，选最优。
候选：gigapath_slide(当前) / chief(10x) / titan(20x) / 三模型集成。
指标：单变量最高 C-index（>0.60 为达标线）+ 临床增量 C-index + LRT p。
最优者写回 morphology.csv 并更新 config。"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys, shutil
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import chi2
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA

PIPE = Path(__file__).resolve().parents[1] / "pipelines"
sys.path.insert(0, str(PIPE))
import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort, preprocess
from bladder_ici.models import SurvivalExperiment
from bladder_ici.utils import io, logging as blog

ROOT = Path(__file__).resolve().parents[1]
cfg = load_config()
log = blog.get_logger(demo=cfg.is_demo())
OUT_M = ROOT / "outputs" / "metrics"

REPO = "IUCompPath/TRACE"
CANDIDATES = {
    "gigapath_slide_20x": "data/TCGA-BLCA/gigapath_slide/20x/part-00000.parquet",
    "chief_10x": "data/TCGA-BLCA/chief/10x/part-00000.parquet",
    "titan_20x": "data/TCGA-BLCA/titan/20x/part-00000.parquet",
}
MAX_PCS = 25
TARGET_VAR = 0.85


def _unpack(v):
    a = np.array(v, dtype=object)
    return np.concatenate([np.asarray(x).ravel() for x in a.ravel()]).astype(np.float32)


def load_embedding(relpath):
    from huggingface_hub import hf_hub_download
    raw = ROOT / "data" / "raw" / "TCGA_BLCA" / "_trace"
    local = hf_hub_download(REPO, relpath, repo_type="dataset", local_dir=str(raw))
    df = pd.read_parquet(local)
    pids, embs = [], []
    for _, r in df.iterrows():
        pids.append(str(r["case_submitter_id"]))
        embs.append(_unpack(r["embeddings"]))
    emat = np.vstack(embs)
    # 患者均值聚合
    up = sorted(set(pids)); mp = {p: i for i, p in enumerate(up)}
    P = np.zeros((len(up), emat.shape[1])); cnt = np.zeros(len(up), int)
    for p, e in zip(pids, emat):
        i = mp[p]; P[i] += e; cnt[i] += 1
    P = P / cnt[:, None]
    log.info("  %s: 患者级 %s", relpath.split("/")[2], P.shape)
    return up, P


def pca_features(pids, mat, prefix):
    Xs = StandardScaler().fit_transform(mat)
    pca = PCA(n_components=min(MAX_PCS, Xs.shape[1] - 1), random_state=0)
    Z = pca.fit_transform(Xs)
    cum = np.cumsum(pca.explained_variance_ratio_)
    npc = min(max(int(np.searchsorted(cum, TARGET_VAR)) + 1, 5), MAX_PCS)
    cols = [f"{prefix}{i:02d}" for i in range(1, npc + 1)]
    return pd.DataFrame(Z[:, :npc], columns=cols, index=pids), pca, cum


def eval_survival(df_full, morph_cols, surv, time_col, event_col):
    """返回 (best_univariate_c, increment, lrt_p, n)。"""
    clinical_base = ["age"] + [c for c in ["stage", "grade"] if c in df_full.columns]
    # 单变量
    best_c = -1.0
    for col in morph_cols:
        r = surv.univariate_score(df_full, col, time_col, event_col)
        if np.isfinite(r.c_index):
            best_c = max(best_c, float(r.c_index))
    # 增量
    base = preprocess.encode_categorical(
        df_full[clinical_base + [time_col, event_col]].dropna())
    cph0 = surv.fit_cox(base, [c for c in base.columns if c not in (time_col, event_col)],
                        time_col, event_col)
    c0 = float(cph0.concordance_index_)
    mdf = preprocess.encode_categorical(
        df_full[clinical_base + morph_cols + [time_col, event_col]].dropna())
    feat1 = [c for c in mdf.columns if c not in (time_col, event_col)]
    cph1 = surv.fit_cox(mdf, feat1, time_col, event_col)
    c1 = float(cph1.concordance_index_)
    df_lrt = cph1.params_.shape[0] - cph0.params_.shape[0]
    D = -2 * (float(cph0.log_likelihood_) - float(cph1.log_likelihood_))
    p_lrt = float(1 - chi2.cdf(D, df_lrt)) if df_lrt > 0 else np.nan
    n = int(df_full[[time_col, event_col] + morph_cols].dropna().shape[0])
    return best_c, c1 - c0, p_lrt, n, c0, c1


def main():
    log.info("===== 减分2：TRACE 多模型形态学对比 =====")
    # 加载 TCGA
    tcga = load_cohort("TCGA_BLCA", cfg, log)
    surv = SurvivalExperiment(cfg)
    time_col, event_col = cfg.survival.time_col, cfg.survival.event_col
    df = tcga.labels.merge(tcga.clinical, on="patient_id", how="left")
    df["patient_id"] = df["patient_id"].astype(str)
    df = df.set_index("patient_id")

    # 下载并 PCA 各模型
    feats = {}
    for name, rel in CANDIDATES.items():
        pids, mat = load_embedding(rel)
        fdf, _, _ = pca_features(pids, mat, "mp_")
        feats[name] = fdf
        log.info("  %s PCA: %s", name, fdf.shape)

    # 集成：拼接三模型后再 PCA
    common_pids = sorted(set(feats["gigapath_slide_20x"].index) &
                         set(feats["chief_10x"].index) & set(feats["titan_20x"].index))
    cat = np.hstack([feats[n].loc[common_pids].values for n in CANDIDATES])
    ens_df, _, _ = pca_features(common_pids, cat, "me_")
    feats["ensemble_3model"] = ens_df
    log.info("  ensemble PCA: %s", ens_df.shape)

    # 评估每个
    rows = []
    results = {}
    for name, fdf in feats.items():
        d = df.copy()
        cols = list(fdf.columns)
        d = d.join(fdf, how="inner")
        best_c, inc, plrt, n, c0, c1 = eval_survival(d.reset_index(), cols, surv, time_col, event_col)
        rows.append({"model": name, "n_patients": n, "best_univariate_cindex": best_c,
                     "cindex_baseline": c0, "cindex_full": c1, "cindex_increment": inc,
                     "LRT_p": plrt, "meets_0.60": best_c > 0.60})
        results[name] = (fdf, d, cols)
        log.info("%-22s  n=%d  best_uni_C=%.3f  ΔC=%.3f  LRT_p=%.3g  %s",
                 name, n, best_c, inc, plrt, "达标✓" if best_c > 0.60 else "未达✗")

    comp = pd.DataFrame(rows)
    io.save_df(comp, OUT_M / "trace_model_survival_comparison.csv")
    log.info("\n%s", comp.to_string(index=False))

    # 选最优（优先达标且增量最大）
    comp["score"] = comp["cindex_increment"].where(comp["meets_0.60"], -99)
    best = comp.sort_values("score", ascending=False).iloc[0]["model"]
    log.info("选中最优模型: %s", best)

    # 写回 morphology.csv（保留全集患者，无特征→NaN）
    fdf_best = results[best][0]
    morph_path = ROOT / "data" / "raw" / "TCGA_BLCA" / "morphology.csv"
    old = pd.read_csv(morph_path)
    full = old[["patient_id"]].astype(str).merge(
        fdf_best.reset_index().rename(columns={"index": "patient_id"}),
        on="patient_id", how="left")
    shutil.copy2(morph_path, str(morph_path) + ".bak")
    full.to_csv(morph_path, index=False)
    new_cols = list(fdf_best.columns)
    log.info("写回 morphology.csv: %d 患者, 其中 %d 有形态学特征", len(full),
             int(full[new_cols].notna().all(axis=1).sum()))

    # 更新 config
    cfg_path = ROOT / "configs" / "config.yaml"
    txt = cfg_path.read_text(encoding="utf-8")
    import re
    txt2 = re.sub(r"fields:\s*\[[^\]]*\]",
                  "fields: [" + ", ".join(f'"{c}"' for c in new_cols) + "]", txt, count=1)
    if txt2 == txt:
        log.warning("config fields 正则未匹配，请手动更新")
    else:
        cfg_path.write_text(txt2, encoding="utf-8")
        log.info("config morphology.fields 已更新为 %s 的 %d 个主成分", best, len(new_cols))
    log.info("===== TRACE 模型对比完成 =====")


if __name__ == "__main__":
    main()
