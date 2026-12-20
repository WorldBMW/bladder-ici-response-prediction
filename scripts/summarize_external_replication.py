"""跨数据集复现汇总：读 GSE135337（已发表）+ GSE169379 + GSE222315 的富集结果，
判定用户指定的方向判据在各数据集是否一致，输出汇总表与一致性统计。

判据:
  阴性: fibroblast_caf / endothelial / immune_exclusion 在 Epithelial_tumor 中 fold<1 且 p>0.05
  阳性: myeloid 在 Macrophage / SPP1_macrophage / Monocyte 中 fold>1 且 p<0.05
  主结论门槛: 上述方向在 >=2 个独立数据集中一致

输出:
  results/metrics/external_replication_summary.csv
  results/metrics/external_replication_consistency.json
"""
from __future__ import annotations
import sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/"scripts")); sys.path.insert(0, str(ROOT/"src"))
import warnings; warnings.filterwarnings("ignore")
import pandas as pd
import numpy as np
from bladder_ici.utils import io

OUT_M = ROOT / "results" / "metrics"
PUB = ROOT / "papers" / "metrics" / "scrna_enrichment_nulltest.csv"
EXT = OUT_M / "external_scrna_enrichment.csv"

JUDGE = [
    ("fibroblast_caf", "Epithelial_tumor", "negative"),
    ("endothelial", "Epithelial_tumor", "negative"),
    ("immune_exclusion", "Epithelial_tumor", "negative"),
    ("myeloid", "Macrophage", "positive"),
    ("myeloid", "SPP1_macrophage", "positive"),
    ("myeloid", "Monocyte", "positive"),
]


def load_all():
    dfs = []
    if PUB.exists():
        p = pd.read_csv(PUB)
        p["dataset"] = "GSE135337"
        p["annotation"] = "author(published)"
        dfs.append(p)
    if EXT.exists():
        dfs.append(pd.read_csv(EXT))
    if not dfs:
        raise FileNotFoundError("没有任何富集结果文件")
    df = pd.concat(dfs, ignore_index=True)
    # 统一列
    df["program"] = df["program"].astype(str)
    df["cell_type"] = df["cell_type"].astype(str)
    return df


def direction_ok(row, sign):
    fold = float(row["fold_enrichment"]); p = float(row["p_value"])
    if sign == "negative":
        return bool(fold < 1 and p > 0.05), fold, p
    else:
        return bool(fold > 1 and p < 0.05), fold, p


def main():
    df = load_all()
    datasets = sorted(df["dataset"].unique())
    print("数据集:", datasets)
    rows = []
    for prog, ct, sign in JUDGE:
        rec = {"program": prog, "cell_type": ct, "expected": sign}
        ok_datasets = []
        for ds in datasets:
            sub = df[(df.dataset == ds) & (df.program == prog) & (df.cell_type == ct)]
            if len(sub) == 0:
                rec[f"{ds}_fold"] = np.nan; rec[f"{ds}_p"] = np.nan
                rec[f"{ds}_ok"] = False; rec[f"{ds}_present"] = False
                continue
            r = sub.iloc[0]
            ok, fold, p = direction_ok(r, sign)
            rec[f"{ds}_fold"] = round(fold, 3); rec[f"{ds}_p"] = round(p, 4)
            rec[f"{ds}_ok"] = bool(ok); rec[f"{ds}_present"] = True
            if ok:
                ok_datasets.append(ds)
        rec["n_ok_datasets"] = len(ok_datasets)
        rec["ok_datasets"] = ",".join(ok_datasets)
        rec["pass_2of3"] = len(ok_datasets) >= 2
        rows.append(rec)
    summary = pd.DataFrame(rows)
    io.save_df(summary, OUT_M / "external_replication_summary.csv")
    print(summary.to_string(index=False))

    cons = {
        "datasets": datasets,
        "n_datasets": len(datasets),
        "judgements": rows,
        "any_replicates_2of3": bool(summary["pass_2of3"].any()),
        "all_2of3": bool(summary["pass_2of3"].all()),
        "caveat": "GSE222315/GSE169379 均无 ICI 治疗标签，仅复现信号来源方向，不验证应答预测",
    }
    with open(OUT_M / "external_replication_consistency.json", "w", encoding="utf-8") as f:
        json.dump(cons, f, indent=2, ensure_ascii=False)
    print("\n一致性 JSON 已保存")
    print(json.dumps(cons, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
