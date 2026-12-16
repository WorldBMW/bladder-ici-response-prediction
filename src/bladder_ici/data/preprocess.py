"""数据预处理：标准化、缺失值、分类编码、跨队列基因对齐。"""
from __future__ import annotations

import numpy as np
import pandas as pd


def log_normalize(expr: pd.DataFrame) -> pd.DataFrame:
    """若数值跨度大（疑似 raw count / TPM），做 log2(x+1)。"""
    if expr.max().max() > 50:
        return np.log2(expr + 1.0)
    return expr


def zscore_rows(expr: pd.DataFrame) -> pd.DataFrame:
    """按基因（行）做 z-score，便于跨批次比较与 ssGSEA。"""
    mu = expr.mean(axis=1)
    sd = expr.std(axis=1).replace(0, np.nan)
    return expr.sub(mu, axis=0).div(sd, axis=0).fillna(0.0)


def quantile_normalize(expr: pd.DataFrame) -> pd.DataFrame:
    """分位数标准化（按列），用于减小跨批次分布差异。"""
    rank_mean = expr.rank(axis=0, method="average").mean(axis=1)
    sorted_vals = np.sort(expr.values, axis=0)
    mean_sorted = sorted_vals.mean(axis=1)
    out = expr.copy()
    for j in range(expr.shape[1]):
        order = np.argsort(expr.iloc[:, j].values)
        ranks = expr.rank(axis=0, method="first").iloc[:, j].astype(int) - 1
        out.iloc[:, j] = mean_sorted[ranks.values]
    out.index = expr.index
    out.columns = expr.columns
    return out


def impute_missing(df: pd.DataFrame, strategy: str = "median") -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        if out[col].isna().any():
            if pd.api.types.is_numeric_dtype(out[col]):
                fill = out[col].median() if strategy == "median" else out[col].mean()
                out[col] = out[col].fillna(fill)
            else:
                out[col] = out[col].fillna(out[col].mode().iloc[0] if not out[col].mode().empty else "unknown")
    return out


def encode_categorical(df: pd.DataFrame, columns=None) -> pd.DataFrame:
    """对指定列（默认所有字符串/类别列）做 one-hot；保留 patient_id 不动。

    兼容 pandas 3.x：字符串列默认 dtype 为 string（而非 object），故用
    is_string_dtype / is_categorical_dtype 判断。
    """
    out = df.copy()
    if columns is None:
        columns = [c for c in out.columns if c != "patient_id"
                   and (pd.api.types.is_string_dtype(out[c])
                        or pd.api.types.is_categorical_dtype(out[c]))]
    if not columns:
        return out
    return pd.get_dummies(out, columns=columns, drop_first=False)


# IMvigor210 公开临床表的 age 列被错误地存为字符串三档
# ("(less than) 1 year" / "1-2 years" / "more than 2 years")，
# one-hot 后产生 3 个对成年膀胱癌患者毫无意义的特征。
# 这类列在所有队列中均应丢弃，避免进入模型与外部对齐（缺失 0 填充）。
GARBAGE_AGE_COLUMNS = {
    "age_(less than) 1 year",
    "age_1-2 years",
    "age_more than 2 years",
}


def drop_garbage_features(df: pd.DataFrame) -> pd.DataFrame:
    """丢弃已知的清洗伪影列（如错误分箱的 age one-hot）。"""
    drop = [c for c in df.columns if c in GARBAGE_AGE_COLUMNS]
    if drop:
        df = df.drop(columns=drop)
    return df


def align_features(reference: pd.DataFrame, target: pd.DataFrame) -> pd.DataFrame:
    """将 target 的列对齐到 reference 的列顺序；缺失列以 0 填充（跨队列基因对齐）。"""
    missing = [c for c in reference.columns if c not in target.columns]
    aligned = target.copy()
    for c in missing:
        aligned[c] = 0.0
    return aligned[reference.columns]
