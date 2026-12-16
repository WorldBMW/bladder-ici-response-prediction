"""把 OpenTME 下载的 BLCA 形态学特征映射为管线可用的 morphology.csv。

输入：data/raw/TCGA_BLCA/_opentme/combined_features/*.csv (及可选 .xlsx)
输出：data/raw/TCGA_BLCA/morphology.csv  (覆盖原占位文件，备份为 morphology.csv.bak)

逻辑（因 OpenTME 列名在申请前无法预知，采用通用发现式映射）：
  1. 逐个读 csv，自动识别含 "TCGA" 的 slide barcode 列 → 截取前 12 字符为 patient_id
  2. 保留所有数值列；多 slide 同 patient 取均值
  3. 合并各表；尽量把语义列重命名为管线期望字段（tls_density / tls_maturity / tsr /
     stroma_ratio / infiltration_pattern 等），匹配不到的保留原名
  4. 与现有 labels/clinical 的 patient_id 取交集（保证 join 有效）
"""
from pathlib import Path
import re
import shutil
import warnings
warnings.filterwarnings("ignore")
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "TCGA_BLCA" / "_opentme" / "combined_features"
DST = ROOT / "data" / "raw" / "TCGA_BLCA" / "morphology.csv"

# 语义列软映射：(管线字段名, 正则匹配 OpenTME 列名关键词)
SEMANTIC_MAP = [
    ("tls_density",      r"tls.*density|density.*tls|tertiary.*density"),
    ("tls_maturity",     r"tls.*matur|matur.*tls|mature.*tls"),
    ("tsr",              r"\btsr\b|tumor.?stroma.?ratio|stroma.?tumor"),
    ("stroma_ratio",     r"stroma.*ratio|stroma.*fraction|ratio.*stroma"),
    ("infiltration_pattern", r"infiltrat|immune.?contexture|contexture"),
    ("invasive_front",   r"invasive.?front|invasion.?front"),
]

NUMERIC_ONLY = True  # 只保留数值列进 morphology（分类列暂不纳入，管线 step3 用数值做 Cox）


def find_barcode_col(df):
    """找含 TCGA barcode 的列。"""
    for c in df.columns:
        vals = df[c].dropna().astype(str).head(50)
        if vals.str.contains(r"^TCGA-", regex=True).any():
            return c
    return None


def to_patient_id(series):
    s = series.astype(str).str.upper()
    return s.str.extract(r"(TCGA-[A-Z0-9]{2}-[A-Z0-9]{4})")[0]


def load_one(path):
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path, low_memory=False)
    elif path.suffix.lower() == ".xlsx":
        df = pd.read_excel(path, sheet_name=0)
    else:
        return None
    bc = find_barcode_col(df)
    if bc is None:
        print(f"  [skip] {path.name}: 未找到 TCGA barcode 列 (cols={list(df.columns)[:6]})")
        return None
    df["patient_id"] = to_patient_id(df[bc])
    df = df.dropna(subset=["patient_id"])
    # 保留数值列 + patient_id
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    keep = [c for c in num_cols if c != bc]
    sub = df[["patient_id"] + keep].copy()
    # 同一 patient 多张 slide → 均值
    sub = sub.groupby("patient_id", as_index=False).mean(numeric_only=True)
    return sub


def main():
    files = sorted(SRC.glob("*")) if SRC.exists() else []
    if not files:
        print(f"ERROR: 未找到 {SRC}，请先运行 download_opentme_blca.py")
        raise SystemExit(1)

    print(f"读取 {len(files)} 个文件: {SRC}")
    frames = []
    for f in files:
        if f.name.startswith(".") or f.is_dir():
            continue
        if f.suffix.lower() not in (".csv", ".xlsx"):
            continue
        sub = load_one(f)
        if sub is not None and sub.shape[1] > 1:
            print(f"  [ok]  {f.name:55s} -> {sub.shape[0]} patients, {sub.shape[1]-1} numeric cols")
            frames.append(sub)

    if not frames:
        print("ERROR: 没有任何文件成功解析出数值特征")
        raise SystemExit(2)

    # 合并
    merged = frames[0]
    for fr in frames[1:]:
        merged = merged.merge(fr, on="patient_id", how="outer")
    print(f"\n合并后：{merged.shape[0]} patients x {merged.shape[1]-1} features")

    # 语义列重命名（软匹配，第一个命中的数值列）
    renamed = {}
    for target, pat in SEMANTIC_MAP:
        for c in merged.columns:
            if c == "patient_id":
                continue
            if re.search(pat, str(c), re.IGNORECASE):
                renamed[c] = target
                break
    if renamed:
        merged = merged.rename(columns=renamed)
        print(f"语义映射：{renamed}")
    else:
        print("语义映射：未匹配到预设字段，保留全部原列名（管线仍可用所有数值列）")

    # 与现有 patient_id 对齐（保证 join 有效）
    labels = pd.read_csv(ROOT / "data" / "raw" / "TCGA_BLCA" / "labels.csv")
    valid = set(labels["patient_id"].astype(str))
    before = merged.shape[0]
    merged = merged[merged["patient_id"].isin(valid)]
    print(f"对齐到 TCGA_BLCA labels: {before} -> {merged.shape[0]} patients 有形态学特征")

    # 备份旧占位文件
    if DST.exists():
        bak = DST.with_suffix(".csv.bak")
        shutil.copy2(DST, bak)
        print(f"原 morphology.csv 已备份到 {bak.name}")

    merged = merged.sort_values("patient_id").reset_index(drop=True)
    merged.to_csv(DST, index=False)
    print(f"\n输出 {DST}: {merged.shape}")
    print("列名示例:", list(merged.columns[:8]), "...")
    print("\n下一步：重跑 step3 / step4 以纳入真实形态学特征")
    print("  python pipelines/run_step3_pathology_branch.py")
    print("  python pipelines/run_step4_cross_modal_association.py")


if __name__ == "__main__":
    main()
