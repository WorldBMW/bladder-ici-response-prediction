"""用公开数据集 TRACE (IUCompPath/TRACE, gated=False, 无需授权) 替代 OpenTME，
为 TCGA-BLCA 生成真实 H&E 形态学特征。

做法：
  1. 下载 TRACE 中 TCGA-BLCA 的 gigapath_slide 20x 嵌入（每张切片 1 个 768 维向量）
  2. 按 case_submitter_id (=TCGA patient barcode) 聚合到患者（多切片取均值）
  3. 标准化后 PCA 降维（保留解释 ~85% 方差，上限 25 个主成分），避免高维直接进 Cox 过拟合
  4. 写出 morphology.csv（patient_id + morph_pcNN），旧占位文件备份为 .bak
  5. 更新 configs/config.yaml 的 features.morphology.fields 为新列名，供 step3 识别

说明：GigaPath 是病理基础模型；这里是其 slide-level 深度嵌入（非手工可解释形态学）。
若后续 OpenTME 获批，可叠加可解释特征（TLS 密度等）。
"""
from __future__ import annotations
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path
import shutil

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA

PIPE = Path(__file__).resolve().parents[1] / "pipelines"
sys.path.insert(0, str(PIPE))
import _bootstrap  # noqa
from bladder_ici.utils import logging as blog
from bladder_ici.config import load_config

ROOT = Path(__file__).resolve().parents[1]
cfg = load_config()
log = blog.get_logger(demo=cfg.is_demo())

import os
TOKEN = os.environ.get("HF_TOKEN")  # TRACE 本身开放无需 token；设置可提速/提限额
REPO = "IUCompPath/TRACE"
PATTERN = "data/TCGA-BLCA/gigapath_slide/20x/part-00000.parquet"
TARGET_VAR = 0.85
MAX_PCS = 25


def _unpack(v):
    a = np.array(v, dtype=object)
    return np.concatenate([np.asarray(x).ravel() for x in a.ravel()]).astype(np.float32)


def main():
    from huggingface_hub import hf_hub_download, HfApi
    api = HfApi()
    files = [f for f in api.list_repo_files(REPO, repo_type="dataset")
             if "TCGA-BLCA" in f and "gigapath_slide" in f and f.endswith(".parquet")]
    log.info("TRACE gigapath_slide BLCA 文件数: %d", len(files))

    raw_dir = ROOT / "data" / "raw" / "TCGA_BLCA" / "_trace"
    raw_dir.mkdir(parents=True, exist_ok=True)

    all_rows = []
    for f in files:
        local = hf_hub_download(REPO, f, repo_type="dataset", token=TOKEN, local_dir=str(raw_dir))
        df = pd.read_parquet(local)
        log.info("读取 %s: %d 行", f, len(df))
        for _, r in df.iterrows():
            emb = _unpack(r["embeddings"])
            all_rows.append((str(r["case_submitter_id"]), emb))
    if not all_rows:
        log.error("未取到任何嵌入"); return

    emat = np.vstack([x[1] for x in all_rows])
    pids = np.array([x[0] for x in all_rows])
    log.info("总切片嵌入: %d x %d, 唯一患者: %d", emat.shape[0], emat.shape[1], len(set(pids)))

    # 按患者聚合（均值）
    uniq = sorted(set(pids))
    pid2idx = {p: i for i, p in enumerate(uniq)}
    patient_mat = np.zeros((len(uniq), emat.shape[1]), dtype=np.float64)
    cnt = np.zeros(len(uniq), dtype=int)
    for p, e in zip(pids, emat):
        i = pid2idx[p]
        patient_mat[i] += e
        cnt[i] += 1
    patient_mat = patient_mat / cnt[:, None]
    log.info("患者级矩阵: %d x %d (单切片患者占比 %.1f%%)",
             patient_mat.shape[0], patient_mat.shape[1], 100 * (cnt == 1).mean())

    # 标准化 + PCA
    scaler = StandardScaler()
    Xs = scaler.fit_transform(patient_mat)
    pca = PCA(n_components=min(MAX_PCS, Xs.shape[1] - 1), random_state=0)
    pca.fit(Xs)
    cum = np.cumsum(pca.explained_variance_ratio_)
    n_pc = int(np.searchsorted(cum, TARGET_VAR) + 1)
    n_pc = min(max(n_pc, 5), MAX_PCS)
    log.info("PCA: 前 %d 个主成分解释 %.1f%% 方差 (目标 %d%%)",
             n_pc, 100 * cum[n_pc - 1], int(TARGET_VAR * 100))
    Xp = pca.transform(Xs)[:, :n_pc]

    cols = [f"morph_pc{i:02d}" for i in range(1, n_pc + 1)]
    new_morph = pd.DataFrame(Xp, columns=cols)
    new_morph.insert(0, "patient_id", uniq)

    # 与现有 morphology 的患者全集对齐（无切片的患者保留 NaN）
    morph_path = ROOT / "data" / "raw" / "TCGA_BLCA" / "morphology.csv"
    if morph_path.exists():
        old = pd.read_csv(morph_path)
        full = old[["patient_id"]].astype(str).merge(new_morph, on="patient_id", how="left")
    else:
        full = new_morph
    # 备份
    if morph_path.exists():
        shutil.copy2(morph_path, str(morph_path) + ".bak")
    full.to_csv(morph_path, index=False)
    log.info("写出 %s: shape=%s, 有形态学特征的患者数=%d/%d",
             morph_path, full.shape, int(full[cols].notna().all(axis=1).sum()), len(full))

    # 保存 PCA 方差解释表，供报告引用
    ev = pd.DataFrame({
        "component": cols,
        "explained_variance_ratio": pca.explained_variance_ratio_[:n_pc],
        "cumulative": cum[:n_pc],
    })
    ev.to_csv(ROOT / "outputs" / "metrics" / "trace_pca_variance.csv", index=False)
    log.info("PCA 方差表已保存")

    # 更新 config 的 morphology.fields
    cfg_path = ROOT / "configs" / "config.yaml"
    txt = cfg_path.read_text(encoding="utf-8")
    import re
    # 找到 fields: [...] 行并替换（支持跨行）
    new_fields = "[" + ", ".join(f'"{c}"' for c in cols) + "]"
    txt2 = re.sub(r"fields:\s*\[[^\]]*\]", "fields: " + new_fields, txt, count=1)
    if txt2 == txt:
        log.warning("未能替换 config fields（正则未匹配），请手动更新")
    else:
        cfg_path.write_text(txt2, encoding="utf-8")
        log.info("已更新 configs/config.yaml morphology.fields -> %d 个主成分", n_pc)
    log.info("===== TRACE 形态学特征准备完成 =====")


if __name__ == "__main__":
    main()
