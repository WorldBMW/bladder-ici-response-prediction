"""GEO series_matrix.txt.gz 解析工具（支持 characteristics 多行 / key 不对齐）。

被各 convert_<cohort>.py 复用。
"""
import gzip
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd


def strip_quotes(s: str) -> str:
    return s.strip().strip('"').strip()


def load_series_matrix(path: Path) -> Tuple[List[str], Dict[str, List[str]], Dict[str, Dict[str, str]]]:
    """解析 GEO series_matrix。

    返回:
      gsms: 样本 GSM 号列表（顺序）
      fields: dict 字段名 -> 该字段每行最后一次出现的 per-sample 值列表（与 gsms 对齐）
      chars: dict gsm -> {特征key: value}，从所有 !Sample_characteristics_ch1 行按 key 解析
    """
    fields: Dict[str, List[List[str]]] = defaultdict(list)
    order: List[str] = []
    gsms: List[str] = []
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if not line.startswith("!Sample_"):
                continue
            parts = line.rstrip("\n").split("\t")
            key = parts[0][len("!Sample_"):]
            vals = parts[1:]
            if key not in fields:
                fields[key] = []
                order.append(key)
            fields[key].append(vals)
            if key == "geo_accession":
                gsms = [strip_quotes(v) for v in vals]

    fields_last = {k: [strip_quotes(x) for x in fields[k][-1]] for k in order}

    # characteristics: 多行，每行 per-sample 值可能 key 不同 → 按 key 聚合到每个样本
    chars: Dict[str, Dict[str, str]] = {g: {} for g in gsms}
    char_lines = fields.get("characteristics_ch1", [])
    for line in char_lines:
        for j, v in enumerate(line):
            v = strip_quotes(v)
            if not v:
                continue
            if ":" in v:
                k, val = v.split(":", 1)
                chars[gsms[j]][k.strip()] = val.strip()
            else:
                chars[gsms[j]]["_raw"] = v
    return gsms, fields_last, chars


def pheno_dataframe(gsms: List[str], fields: Dict[str, List[str]]) -> pd.DataFrame:
    """把 fields 转成 DataFrame，index=gsm。"""
    df = pd.DataFrame(fields, index=gsms)
    return df
