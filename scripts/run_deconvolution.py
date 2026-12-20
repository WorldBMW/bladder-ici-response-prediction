"""第一步：IMvigor210 内验证「程序分是细胞组成的读数」。

用 GSE135337 单细胞（ad.raw counts）作参考，对 IMvigor210 bulk（原始 counts）
做参考约束最小二乘（NNLS）去卷积，估计每例的细胞谱系比例（髓系/上皮/淋巴系）。

检验：
  1. resistance_score 与各谱系比例的 Spearman ρ
  2. 控制上皮（及淋巴系）后的偏相关是否仍成立
  3. （见 run_deconv_model_ablation.py）髓系比例加入模型后通路是否仍零增量

输出：
  results/metrics/deconvolution_fractions.csv
  results/metrics/deconv_correlation.csv
  results/figures/deconv_resistance_vs_fractions.png
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/"src"))
sys.path.insert(0, str(ROOT/"pipelines"))

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.optimize import nnls
from scipy.stats import spearmanr, pearsonr
from sklearn.linear_model import LinearRegression

import _bootstrap  # noqa
from bladder_ici.config import load_config
from bladder_ici.data import load_cohort
from bladder_ici.features.pathways import pathway_scores
from bladder_ici.features.signatures import resistance_program_score
from bladder_ici.utils import io, logging as blog
import anndata

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

cfg = load_config()
log = blog.get_logger(demo=cfg.is_demo())
OUT_M = ROOT / "results" / "metrics"
OUT_F = ROOT / "results" / "figures"
OUT_M.mkdir(parents=True, exist_ok=True)
OUT_F.mkdir(parents=True, exist_ok=True)

LINEAGE_MAP = {
    "myeloid":   ["Macrophage", "SPP1_macrophage", "Neutrophil"],
    "epithelial": ["Epithelial_tumor"],
    "lymphoid":  ["T_cell", "Plasma"],
}
MIN_CELLS = 50
N_INFORMATIVE = 1500  # 参考谱系间方差最高的基因数


# ============== 1. 加载 ==============
log.info("加载 IMvigor210 bulk counts 与 GSE135337 参考……")
bulk_counts = pd.read_csv(ROOT/"data"/"raw"/"IMvigor210"/"expression.csv", index_col=0)
bulk_counts.index = bulk_counts.index.astype(str)
def _clean_ids(idx):
    return [str(int(float(c))) for c in idx]
bulk_counts.columns = pd.Index(_clean_ids(bulk_counts.columns))
dup = bulk_counts.columns.duplicated()
if dup.any():
    log.warning("bulk 含重复列名，去重保留首个: %s",
                bulk_counts.columns[dup].unique().tolist())
    bulk_counts = bulk_counts.loc[:, ~dup]
log.info("bulk counts shape=%s", bulk_counts.shape)

ad = anndata.read_h5ad(ROOT/"data"/"processed"/"scrna_gse135337_reannotated.h5ad")
rawX = ad.raw.X.tocsr()  # sparse counts (n_cells x n_genes)
raw_var = np.array(ad.raw.var_names, dtype=object)
cell_type = ad.obs["cell_type"].astype(str).values
log.info("scRNA: n_cells=%d n_genes(raw)=%d", ad.n_obs, len(raw_var))

# 谱系 mask
masks = {}
for lin, cts in LINEAGE_MAP.items():
    m = np.isin(cell_type, cts)
    n = int(m.sum())
    log.info("  lineage %-12s n_cells=%d %s", lin, n, cts)
    if n >= MIN_CELLS:
        masks[lin] = m
lineages = list(masks.keys())

# ============== 2. 参考：每谱系均值线性 CPM（稀疏，廉价） ==============
log.info("计算每谱系均值 CPM（稀疏）……")
totals = np.asarray(rawX.sum(axis=1)).ravel()  # (n_cells,)
inv = (1e6 / np.maximum(totals, 1))
# cpm 仍稀疏；按谱系求列均值
mean_cpm_by_lin = {}
for lin, m in masks.items():
    sub = rawX[m]                      # sparse (n_cells_lin x n_genes)
    # mean CPM = (counts / libsize * 1e6).mean(axis=0)
    w = inv[m]
    sub_cpm = sub.multiply(w[:, None])
    colmean = np.asarray(sub_cpm.mean(axis=0)).ravel()  # (n_genes,)
    mean_cpm_by_lin[lin] = colmean
ref_cpm = pd.DataFrame(mean_cpm_by_lin, index=raw_var)  # genes x lineages
log.info("ref mean CPM shape=%s", ref_cpm.shape)

# ============== 3. 选候选/信息基因 ==============
common = ref_cpm.index.intersection(bulk_counts.index)
log.info("bulk∩ref common genes=%d", len(common))
ref_cpm = ref_cpm.loc[common]
# 信息基因：在至少一个谱系均值 CPM > 0.5，且跨谱系变异大
expr_ok = (ref_cpm > 0.5).any(axis=1)
var_across = ref_cpm.std(axis=1) / (ref_cpm.mean(axis=1) + 1e-6)  # CV
cand = ref_cpm.index[expr_ok]
var_sorted = var_across.loc[cand].sort_values(ascending=False)
info_genes = list(var_sorted.head(N_INFORMATIVE).index)
log.info("informative genes=%d (top CV from %d expressed)", len(info_genes), len(cand))

# ============== 4. 对信息基因 densify，求 per-cell log2(CPM+1) 谱系均值 ==============
log.info("densify 信息基因，计算参考 log2(CPM+1) 谱……")
gpos = {g: i for i, g in enumerate(raw_var)}
col_idx = np.array([gpos[g] for g in info_genes])
sub_mat = rawX[:, col_idx]                      # (n_cells x N_INFO) sparse
sub_dense = sub_mat.toarray().astype(np.float32)
sub_tot = np.asarray(sub_mat.sum(axis=1)).ravel()  # 这些基因的总和，近似 libsize
# 用全细胞 totals 做 CPM 更准（不是信息基因子集总和）
logcpm = np.log2(sub_dense * (1e6 / np.maximum(totals[:, None], 1)) + 1.0)
del sub_dense, sub_mat
ref_log = {}
for lin, m in masks.items():
    ref_log[lin] = logcpm[m].mean(axis=0)
ref_log = pd.DataFrame(ref_log, index=info_genes)  # N_INFO x lineages
log.info("ref_log shape=%s  range=[%.2f, %.2f]", ref_log.shape,
         float(ref_log.min().min()), float(ref_log.max().max()))

# ============== 5. bulk log2(CPM+1)（信息基因） ==============
log.info("计算 bulk log2(CPM+1) ……")
bc = bulk_counts.loc[info_genes]
bulk_tot = bc.sum(axis=0).values  # 用全基因组 totals 更准 → 改用全 bulk totals
# 重新用全 bulk counts 的列总和作为 libsize
all_tot = bulk_counts.sum(axis=0).reindex(bc.columns).values
bulk_log = np.log2(bc.values * (1e6 / np.maximum(all_tot[None, :], 1)) + 1.0)  # (N_INFO x n_samples)
bulk_log = pd.DataFrame(bulk_log, index=info_genes, columns=bc.columns)
log.info("bulk_log shape=%s", bulk_log.shape)

# ============== 6. NNLS 去卷积 ==============
log.info("NNLS 去卷积（%d 样本）……", bulk_log.shape[1])
A = ref_log.values  # (G, K)
frac_rows = []
for s in bulk_log.columns:
    b = bulk_log[s].values
    coef, _ = nnls(A, b)
    ssum = coef.sum()
    norm = coef / ssum if ssum > 0 else coef
    row = {"patient_id": s}
    for k, lin in enumerate(lineages):
        row[f"{lin}_frac"] = float(norm[k])
        row[f"{lin}_coef"] = float(coef[k])
    row["coef_sum"] = float(ssum)
    frac_rows.append(row)
frac = pd.DataFrame(frac_rows)
io.save_df(frac, OUT_M / "deconvolution_fractions.csv")
log.info("fractions saved. head:\n%s", frac[[f"{l}_frac" for l in lineages]].describe().to_string())
log.info("均值比例: %s", {l: float(frac[f"{l}_frac"].mean()) for l in lineages})

# ============== 7. 检验1：Spearman resistance_score ~ 各比例 ==============
log.info("计算通路程序分与 resistance_score ……")
train = load_cohort("IMvigor210", cfg, log)
pw = pathway_scores(train.expr)  # samples x programs
# 耐药程序分定义（来自 configs/config.yaml: resistance_program）
RES_INCLUDE = ["myeloid", "fibroblast_caf", "endothelial", "immune_exclusion"]
RES_EXCLUDE = ["immune_effector", "apm"]
res_score = resistance_program_score(pw, include=RES_INCLUDE, exclude=RES_EXCLUDE)
frac["patient_id"] = frac["patient_id"].astype(str)
frac_u = frac.drop_duplicates("patient_id").set_index("patient_id")
pw_u = pw.copy()
pw_u.index = pd.Index(_clean_ids(pw_u.index))
pw_u = pw_u[~pw_u.index.duplicated()]
res_u = res_score.copy()
res_u.index = pd.Index(_clean_ids(res_u.index))
res_u = res_u[~res_u.index.duplicated()]
common = frac_u.index.intersection(res_u.index)
df = frac_u.loc[common].join(res_u.rename("resistance_score").loc[common])
for prog in ["myeloid", "fibroblast_caf", "endothelial", "immune_exclusion", "immune_effector"]:
    if prog in pw_u.columns:
        df[prog] = pw_u.loc[common, prog].values
log.info("joined n=%d", len(df))

corr_rows = []
for col in [f"{l}_frac" for l in lineages] + ["myeloid", "fibroblast_caf", "endothelial",
                                              "immune_exclusion", "immune_effector"]:
    if col not in df.columns:
        continue
    rho, p = spearmanr(df["resistance_score"], df[col])
    corr_rows.append({"predictor": col, "spearman_rho": float(rho), "p_value": float(p),
                      "n": int(df[["resistance_score", col]].dropna().shape[0])})
corr = pd.DataFrame(corr_rows)
log.info("=== Spearman (resistance_score) ===\n%s", corr.to_string(index=False))


# ============== 8. 检验2：偏相关（控制上皮 / 上皮+淋巴系） ==============
def partial_corr(x, y, controls):
    """x,y 与 controls 皆为 Series；返回 (rho_p, p) via residual Pearson + 近似 t 检验。"""
    dat = pd.concat([x, y, controls], axis=1).dropna()
    Xc = dat.iloc[:, 2:].values
    rx = LinearRegression().fit(Xc, dat.iloc[:, 0].values).predict(Xc)
    ry = LinearRegression().fit(Xc, dat.iloc[:, 1].values).predict(Xc)
    ex = dat.iloc[:, 0].values - rx
    ey = dat.iloc[:, 1].values - ry
    r, p = pearsonr(ex, ey)
    return float(r), float(p)


part_rows = []
# resistance ~ myeloid_frac | epithelial_frac
r, p = partial_corr(df["resistance_score"], df["myeloid_frac"], df[["epithelial_frac"]])
part_rows.append({"target": "resistance_score", "predictor": "myeloid_frac",
                  "controls": "epithelial_frac", "partial_r": r, "p_value": p})
# resistance ~ myeloid_frac | epithelial + lymphoid
r, p = partial_corr(df["resistance_score"], df["myeloid_frac"],
                    df[["epithelial_frac", "lymphoid_frac"]])
part_rows.append({"target": "resistance_score", "predictor": "myeloid_frac",
                  "controls": "epithelial_frac+lymphoid_frac", "partial_r": r, "p_value": p})
# 也对各程序分做控制上皮的偏相关
for prog in ["myeloid", "fibroblast_caf", "endothelial", "immune_exclusion"]:
    if prog in df.columns:
        r, p = partial_corr(df[prog], df["myeloid_frac"], df[["epithelial_frac"]])
        part_rows.append({"target": prog, "predictor": "myeloid_frac",
                          "controls": "epithelial_frac", "partial_r": r, "p_value": p})
part = pd.DataFrame(part_rows)
log.info("=== 偏相关 ===\n%s", part.to_string(index=False))

corr_full = pd.concat([corr.assign(test="spearman"), part.assign(test="partial")], ignore_index=True)
io.save_df(corr_full, OUT_M / "deconv_correlation.csv")

# ============== 9. 散点图 ==============
log.info("绘图……")
y = df["resistance_score"].values
fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
for ax, col, lab in zip(axes, [f"{l}_frac" for l in lineages],
                        ["髓系比例 (myeloid)", "上皮比例 (epithelial)", "淋巴系比例 (lymphoid)"]):
    x = df[col].values
    rho, p = spearmanr(x, y)
    ax.scatter(x, y, s=18, alpha=0.6, color="#4C72B0", edgecolors="none")
    # 拟合线
    ok = ~(np.isnan(x) | np.isnan(y))
    if ok.sum() > 2:
        z = np.polyfit(x[ok], y[ok], 1)
        xs = np.linspace(x[ok].min(), x[ok].max(), 100)
        ax.plot(xs, np.polyval(z, xs), color="#C44E52", lw=1.5)
    ax.set_xlabel(lab); ax.set_ylabel("resistance_score")
    ax.set_title(f"ρ={rho:.3f}, p={p:.2e}", fontsize=10)
fig.suptitle("IMvigor210: resistance_score vs deconvolved cell-type fractions (GSE135337 ref, NNLS)", y=1.02)
fig.tight_layout()
fig.savefig(OUT_F / "deconv_resistance_vs_fractions.png", dpi=300, bbox_inches="tight")
plt.close(fig)
log.info("图已保存: deconv_resistance_vs_fractions.png")
log.info("===== 第一步（去卷积 + 检验1/2）完成 =====")
