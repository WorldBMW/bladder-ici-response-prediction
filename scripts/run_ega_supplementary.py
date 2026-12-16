"""EGA 补充外部验证（受限访问队列落地后一键运行）。

用途
----
当 PCD4989g / IMmotion150 等 EGA 受限队列获批并下载后，把原始数据放入
`data/external/<COHORT_ID>/`（或 `data/raw/<COHORT_ID>/`），运行本脚本即可：

  1. 自动发现落地的 EGA 队列（需含 expression + labels.response）；
  2. 复用论文主管线 build_response_table 构建特征（与 IMvigor210 同口径）；
  3. 用已保存的 full_model 预测（缺失特征→0 填充，复现论文"0 填充伪影"归因）；
  4. 训练 common-feature 通路模型（仅 11 个跨队列共有通路分，参考分位数标准化），
     复现论文 GSE176307 "无 0 填充恢复泛化" 的同一框架；
  5. 输出每队列 AUC/AP + 95% Bootstrap CI、特征覆盖缺口、逐样本预测，供审稿审计。

数据落地约定（与 data/DATA_MANIFEST.md 一致）
--------------------------------------------
  data/external/<COHORT_ID>/
    expression.csv  （必需；第一列=基因 symbol，其余列=样本；值=TPM/count/log2 均可，
                     脚本会自动 log2 标准化；也支持 .tsv/.parquet）
    labels.csv      （必需；含 patient_id、response 两列，response 为 0/1）
    clinical.csv    （可选；含 patient_id + 临床协变量；缺则临床特征全部 0 填充）
    biomarkers.csv  （可选；含 patient_id + tmb/pdl1_ic 等；缺则标志物特征 0 填充）
    （patient_id 必须与 expression 列名一致）

诚实性
------
- 未发现任何 EGA 数据时，脚本写出空结果 + NOTICE，退出码 0，不产生任何虚构数值。
- 所有数值结论只能来自本脚本写出的结构化结果文件，禁止凭印象汇报。
- EGA 数据未脱敏前请勿入库；.gitignore 已排除 data/raw 与 data/external。

输出
----
  results/metrics/ega_supplementary_validation.csv
  results/metrics/ega_feature_coverage_gap.csv
  results/metrics/ega_predictions_<COHORT>.csv
  results/metrics/ega_supplementary_summary.json
  outputs/figures/ega_supplementary_roc.png
  outputs/figures/ega_supplementary_auc_bars.png
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

PIPE = Path(__file__).resolve().parents[1] / "pipelines"
sys.path.insert(0, str(PIPE))
import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import Cohort, preprocess
from bladder_ici.pipeline import build_response_table, align_to_reference
from bladder_ici.features.gene_sets import GENE_SETS
from bladder_ici.evaluation import binary_metrics, bootstrap_binary_metrics
from bladder_ici.utils import io, logging as blog

ROOT = Path(__file__).resolve().parents[1]
OUT_M = ROOT / "results" / "metrics"
OUT_F = ROOT / "outputs" / "figures"
OUT_M.mkdir(parents=True, exist_ok=True)
OUT_F.mkdir(parents=True, exist_ok=True)

# 允许的 EGA / 受限队列目录名（按 config registry 的 id）
EGA_IDS = ["PCD4989g", "IMmotion150"]
EXPR_CANDIDATES = ["expression.csv", "expression.tsv", "expression.parquet",
                   "expr.csv", "expr.tsv", "expr.parquet"]
LABEL_CANDIDATES = ["labels.csv", "labels.parquet"]


def ref_quantile_norm(train_s: pd.Series, ext_s: pd.Series) -> np.ndarray:
    """参考分位数标准化：把外部队列的值按秩映射到训练集分位数值（复现实验D）。"""
    tr = np.sort(train_s.dropna().values)
    n = len(tr)
    if n == 0:
        return ext_s.values
    ranks = ext_s.rank(method="average").values
    idx = np.clip(np.floor(ranks / (len(ext_s) + 1) * n).astype(int), 0, n - 1)
    return tr[idx]


def find_ega_cohorts() -> list:
    """在 data/external/<id>/ 与 data/raw/<id>/ 下寻找已落地的 EGA 队列。"""
    found = []
    bases = [ROOT / "data" / "external", ROOT / "data" / "raw"]
    for cid in EGA_IDS:
        for base in bases:
            d = base / cid
            if not d.exists():
                continue
            expr_f = next((d / n for n in EXPR_CANDIDATES if (d / n).exists()), None)
            lab_f = next((d / n for n in LABEL_CANDIDATES if (d / n).exists()), None)
            if expr_f is None or lab_f is None:
                continue
            found.append({"id": cid, "dir": str(d),
                          "expr": str(expr_f), "labels": str(lab_f),
                          "expr_mb": round(expr_f.stat().st_size / 1e6, 2)})
            break  # 同一 id 只取首个落地位置
    return found


def _read_optional(d: Path, names: list):
    for n in names:
        f = d / n
        if f.exists():
            return pd.read_parquet(f) if f.suffix == ".parquet" else pd.read_csv(f)
    return None


def load_ega_cohort(info: dict, log) -> Cohort:
    """按项目约定读取一个 EGA 队列，返回与 load_cohort 同结构的 Cohort。"""
    d = Path(info["dir"])
    # expression
    ef = Path(info["expr"])
    if ef.suffix == ".parquet":
        expr = pd.read_parquet(ef)
    else:
        sep = "\t" if ef.suffix == ".tsv" else ","
        expr = pd.read_csv(ef, sep=sep)
    # 第一列设为基因 symbol
    if expr.columns[0].lower() not in ("gene", "symbol", "genesymbol") \
            and expr.iloc[:, 0].dtype == object:
        expr = expr.set_index(expr.columns[0])
    elif expr.columns[0].lower() in ("gene", "symbol", "genesymbol"):
        expr = expr.set_index(expr.columns[0])
    expr.index = [str(g).upper() for g in expr.index]
    expr.columns = [str(c) for c in expr.columns]
    if expr.index.duplicated().any():
        expr = expr.groupby(level=0).mean()
    expr = preprocess.log_normalize(expr.astype(float))

    clinical = _read_optional(d, ["clinical.csv", "clinical.parquet"])
    biomarkers = _read_optional(d, ["biomarkers.csv", "biomarkers.parquet"])
    labels = _read_optional(d, ["labels.csv", "labels.parquet"])

    for _df in (clinical, biomarkers, labels):
        if _df is not None and "patient_id" in _df.columns:
            _df["patient_id"] = _df["patient_id"].astype(str)
    if clinical is None:
        clinical = pd.DataFrame({"patient_id": expr.columns})
    if biomarkers is None:
        biomarkers = pd.DataFrame({"patient_id": clinical["patient_id"]})

    co = Cohort(id=info["id"], role="external_response", expr=expr,
                clinical=clinical, biomarkers=biomarkers, labels=labels,
                is_demo=False, source=f"file:{d}")
    log.info("[%s] expr=%s, clinical=%s, biomarkers=%s, labels=%s",
             info["id"], expr.shape,
             "yes" if clinical is not None else "NO(全0填充)",
             "yes" if biomarkers is not None else "NO(全0填充)",
             "yes" if labels is not None else "NO")
    return co


def evaluate_one(cid: str, co: Cohort, train_tab, full_model, feat_names, pw_cols,
                 ref_pw_series: dict, n_boot: int, log) -> tuple:
    """对单个 EGA 队列评估 full_model 与 common-feature 模型，返回 (rows, gap_rows, pred_df)。"""
    ext_tab = build_response_table(load_config(), co)  # 用与论文一致的 cfg
    cfg = load_config()
    epids = [str(p) for p in ext_tab.patient_ids]
    y = np.asarray(ext_tab.y)
    log.info("[%s] 可评估 n=%d, 应答者=%d (%.1f%%)", cid, len(y), int(y.sum()),
             100 * (y.mean() if len(y) else 0))

    # ---- 特征覆盖缺口（复现实验D归因）----
    train_X = train_tab.X[feat_names]
    ext_aligned = align_to_reference(train_X, ext_tab.X)
    gap_rows = []
    for c in feat_names:
        col = ext_aligned[c]
        real = bool(col.notna().any() and float(col.std()) > 0)
        gap_rows.append({"cohort": cid, "feature": c, "real": real,
                         "std": float(col.std()) if real else 0.0})
    n_real = sum(1 for g in gap_rows if g["real"])

    # ---- 模型 1: full_model（缺失特征 0 填充）----
    prob_full = full_model.predict_proba(ext_aligned.values)[:, 1]
    prob_full = np.nan_to_num(prob_full, nan=0.5)

    # ---- 模型 2: common-feature 通路模型（参考分位数标准化，无 0 填充）----
    ext_pw = ext_tab.pathway_df.set_index("patient_id").reindex(epids)
    Xtr_pw = train_tab.pathway_df.set_index("patient_id").reindex(
        [str(p) for p in train_tab.patient_ids])[pw_cols]
    # 参考分位数标准化外部通路分
    ext_pw_q = pd.DataFrame(index=ext_pw.index, columns=pw_cols, dtype=float)
    for c in pw_cols:
        ext_pw_q[c] = ref_quantile_norm(Xtr_pw[c], ext_pw[c])
    common_model = Pipeline([("imp", SimpleImputer(strategy="median")),
                             ("sc", StandardScaler()),
                             ("clf", LogisticRegression(max_iter=3000, class_weight="balanced"))])
    common_model.fit(Xtr_pw.values, np.asarray(train_tab.y))
    prob_cf = common_model.predict_proba(ext_pw_q.values)[:, 1]
    prob_cf = np.nan_to_num(prob_cf, nan=0.5)

    rows = []
    preds = {}
    for tag, prob in [("full_model (0-filled)", prob_full),
                      ("common_feature (pathway, QN)", prob_cf)]:
        if len(np.unique(y)) < 2:
            log.warning("[%s] %s 标签单一，AUC 不可计算", cid, tag)
            rows.append({"cohort": cid, "model": tag, "n": len(y),
                         "n_responders": int(y.sum()), "n_real_features": n_real,
                         "auc": np.nan, "auprc": np.nan,
                         "auc_lower": np.nan, "auc_upper": np.nan})
            continue
        met = binary_metrics(y, prob)
        ci = bootstrap_binary_metrics(y, prob, n_resamples=n_boot, alpha=cfg.evaluation.bootstrap.ci_alpha)
        rows.append({"cohort": cid, "model": tag, "n": len(y),
                     "n_responders": int(y.sum()), "n_real_features": n_real,
                     "auc": float(met["auc"]), "auprc": float(met["auprc"]),
                     "auc_lower": float(ci["auc"]["lower"]),
                     "auc_upper": float(ci["auc"]["upper"])})
        preds[tag] = prob
        log.info("[%s] %-30s AUC=%.3f (%.3f–%.3f) AP=%.3f", cid, tag,
                 met["auc"], ci["auc"]["lower"], ci["auc"]["upper"], met["auprc"])

    pred_df = pd.DataFrame({"patient_id": epids, "y": y,
                            "prob_full": preds.get("full_model (0-filled)", np.nan),
                            "prob_common": preds.get("common_feature (pathway, QN)", np.nan)})
    return rows, gap_rows, pred_df, ext_aligned


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    log.info("===== EGA 补充外部验证 =====")

    found = find_ega_cohorts()
    if not found:
        log.warning("未发现任何已落地的 EGA 队列。请把数据放入 data/external/<COHORT_ID>/ "
                    "(需 expression.* + labels.csv)，再运行本脚本。")
        pd.DataFrame(columns=["cohort", "model", "n", "n_responders", "n_real_features",
                              "auc", "auprc", "auc_lower", "auc_upper"]
                     ).to_csv(OUT_M / "ega_supplementary_validation.csv", index=False)
        io.save_json({"status": "NO_EGA_DATA",
                      "notice": "未发现 EGA 数据落地；结果为空，未生成任何数值。",
                      "expected_dirs": [str(ROOT / "data" / "external" / c) for c in EGA_IDS],
                      "searched_ids": EGA_IDS},
                     OUT_M / "ega_supplementary_summary.json")
        log.info("写出空结果 ega_supplementary_validation.csv 与 summary.json (NO_EGA_DATA)")
        return

    # ---- 加载训练侧（与 run_external_attribution 同口径）----
    from bladder_ici.data import load_cohort
    train = load_cohort("IMvigor210", cfg, log)
    train_tab = build_response_table(cfg, train)
    model_dir = Path(cfg.path("out_models"))
    feat_names = joblib.load(model_dir / "response_feature_names.joblib")
    full_model = joblib.load(model_dir / "response_final.joblib")
    pw_cols = [c for c in (list(GENE_SETS.keys()) + ["resistance_score", "response_score"])
               if c in feat_names]
    n_boot = cfg.evaluation.bootstrap.n_resamples
    log.info("full_model 特征数=%d, 其中通路相关=%d", len(feat_names), len(pw_cols))

    all_rows, all_gap, roc_store = [], [], {}
    summary = {"status": "OK", "n_ega_cohorts": len(found),
               "cohorts": [], "model_feature_count": len(feat_names),
               "pathway_feature_count": len(pw_cols),
               "bootstrap_resamples": n_boot}
    for info in found:
        log.info("----- 处理 %s -----", info["id"])
        try:
            co = load_ega_cohort(info, log)
            rows, gap, pred_df, _ = evaluate_one(
                info["id"], co, train_tab, full_model, feat_names, pw_cols,
                {}, n_boot, log)
            all_rows.extend(rows)
            all_gap.extend(gap)
            pred_df.to_csv(OUT_M / f"ega_predictions_{info['id']}.csv", index=False)
            # 存 ROC 数据用于画图
            for r in rows:
                if not np.isnan(r["auc"]):
                    tag = r["model"]
                    pcol = "prob_full" if tag.startswith("full") else "prob_common"
                    roc_store[(info["id"], tag)] = (pred_df["y"].values, pred_df[pcol].values)
            summary["cohorts"].append({
                "id": info["id"], "dir": info["dir"], "expr_mb": info["expr_mb"],
                "n_evaluable": int(pred_df.shape[0]),
                "n_responders": int(pred_df["y"].sum()),
                "results": [{k: r[k] for k in ["model", "auc", "auprc", "auc_lower", "auc_upper"]}
                             for r in rows]})
        except Exception as e:
            log.exception("[%s] 处理失败: %s", info["id"], e)
            summary["cohorts"].append({"id": info["id"], "error": str(e)})

    res = pd.DataFrame(all_rows)
    io.save_df(res, OUT_M / "ega_supplementary_validation.csv")
    io.save_df(pd.DataFrame(all_gap), OUT_M / "ega_feature_coverage_gap.csv")
    io.save_json(summary, OUT_M / "ega_supplementary_summary.json")

    # ---- 图 ----
    if roc_store:
        cohorts = sorted({k[0] for k in roc_store})
        fig, axes = plt.subplots(1, max(len(cohorts), 1),
                                 figsize=(5.2 * max(len(cohorts), 1), 4.8))
        if len(cohorts) == 1:
            axes = [axes]
        for ax, cid in zip(axes, cohorts):
            for (c, tag), (yy, pp) in roc_store.items():
                if c != cid:
                    continue
                fpr, tpr, _ = roc_curve(yy, pp)
                auc = binary_metrics(yy, pp)["auc"]
                ax.plot(fpr, tpr, lw=1.8, label=f"{tag} (AUC={auc:.3f})")
            ax.plot([0, 1], [0, 1], "k--", alpha=0.4, label="随机")
            ax.set_xlabel("1 - 特异度"); ax.set_ylabel("敏感度")
            ax.set_title(f"{cid}"); ax.legend(fontsize=7.5, loc="lower right")
        fig.suptitle("EGA 补充外部验证 ROC", y=1.02, fontsize=12)
        fig.tight_layout(); fig.savefig(OUT_F / "ega_supplementary_roc.png", dpi=300,
                                       bbox_inches="tight"); plt.close(fig)

        if len(res):
            pivot = res.pivot(index="cohort", columns="model", values="auc")
            fig, ax = plt.subplots(figsize=(8, 4.2))
            pivot.plot(kind="bar", ax=ax)
            ax.axhline(0.5, color="gray", ls="--", lw=0.8)
            ax.set_ylabel("External AUC"); ax.set_ylim(0.3, 0.9)
            ax.legend(fontsize=7); ax.set_title("EGA 补充队列 External AUC")
            fig.tight_layout(); fig.savefig(OUT_F / "ega_supplementary_auc_bars.png", dpi=300)
            plt.close(fig)
    log.info("===== EGA 补充外部验证完成（%d 个队列）=====", len(found))


if __name__ == "__main__":
    main()
