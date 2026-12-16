"""空间生态位共定位检验（计划书步骤 6）。

假说：高危（signature 高）spots 的 CAF / SPP1+ 巨噬 score 是否显著高于低危组。
阴性对照：在同一张切片内做空间置换（toroidal shift），保留切片特有组织架构，
不跨切片随机化；经验 p 值判定共定位是否区别于随机分布。

说明：本实现提供可运行的统计检验骨架。正式发表建议补充混合效应模型
（切片作为随机截距）并调整空间自相关，可在此基础上扩展。
"""
from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd


def generate_demo_spots(n_spots: int = 600, n_sections: int = 4,
                        random_state: int = 0) -> pd.DataFrame:
    """生成演示用 spots 数据（仅用于代码自检，非真实空间结果）。

    注入信号：高 signature 的 spots 倾向与高 caf / spp1 共定位。
    """
    rng = np.random.default_rng(random_state)
    rows = []
    for s in range(n_sections):
        n = n_spots // n_sections
        x = rng.uniform(0, 10, n)
        y = rng.uniform(0, 10, n)
        sig = rng.standard_normal(n)
        # 让 caf/spp1 与 sig 正相关 + 噪声
        caf = 0.6 * sig + rng.standard_normal(n)
        spp1 = 0.5 * sig + rng.standard_normal(n)
        for i in range(n):
            rows.append({"section": f"sec_{s}", "x": float(x[i]), "y": float(y[i]),
                         "signature_score": float(sig[i]),
                         "caf_score": float(caf[i]), "spp1_score": float(spp1[i])})
    return pd.DataFrame(rows)


def toroidal_shift(xy: np.ndarray, max_shift: float, rng: np.random.Generator) -> np.ndarray:
    """同一切片内的环形平移（toroidal shift）：坐标越界则绕回，保持空间结构。"""
    xy = np.asarray(xy, dtype=float)
    out = xy.copy()
    xmin, xmax = xy[:, 0].min(), xy[:, 0].max()
    ymin, ymax = xy[:, 1].min(), xy[:, 1].max()
    sx, sy = rng.uniform(-max_shift, max_shift, size=2)
    out[:, 0] = xmin + np.mod(xy[:, 0] - xmin + sx, xmax - xmin + 1e-9)
    out[:, 1] = ymin + np.mod(xy[:, 1] - ymin + sy, ymax - ymin + 1e-9)
    return out


def _group_contrast(spots: pd.DataFrame, high_mask, target: str) -> float:
    """高分组 target 均值 - 低分组 target 均值。"""
    return float(spots.loc[high_mask, target].mean() - spots.loc[~high_mask, target].mean())


def colocalization_test(spots: pd.DataFrame,
                        signature_col: str = "signature_score",
                        target_cols: List[str] = ("caf_score", "spp1_score"),
                        section_col: str = "section",
                        coord_cols=("x", "y"),
                        n_permutations: int = 1000,
                        random_state: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(random_state)
    spots = spots.copy()
    thr = spots[signature_col].median()
    spots["high"] = (spots[signature_col] > thr).astype(int)

    rows = []
    for target in target_cols:
        # 观测：各切片内高-低对比，汇总均值
        obs_per_section = []
        for sec, g in spots.groupby(section_col):
            if g["high"].nunique() < 2:
                continue
            obs_per_section.append(_group_contrast(g, g["high"].astype(bool).values, target))
        observed = float(np.mean(obs_per_section)) if obs_per_section else float("nan")

        null_vals = []
        for _ in range(n_permutations):
            # 每个切片内对 signature 做 toroidal shift 后重新划分高/低
            perm_parts = []
            for sec, g in spots.groupby(section_col):
                xy = g[list(coord_cols)].values
                if len(xy) < 2:
                    perm_parts.append(g.copy())
                    continue
                span = max(xy[:, 0].max() - xy[:, 0].min(), xy[:, 1].max() - xy[:, 1].min())
                shifted = toroidal_shift(xy, max_shift=span * 0.3, rng=rng)
                gp = g.copy()
                # 用平移后坐标的排序重排 signature 值（保留边缘分布，破坏空间关联）
                order = np.lexsort((shifted[:, 1], shifted[:, 0]))
                gp[signature_col] = gp[signature_col].values[order]
                perm_parts.append(gp)
            perm = pd.concat(perm_parts, ignore_index=True)
            perm["high"] = (perm[signature_col] > thr).astype(int)
            vals = []
            for sec, g in perm.groupby(section_col):
                if g["high"].nunique() < 2:
                    continue
                vals.append(_group_contrast(g, g["high"].astype(bool).values, target))
            if vals:
                null_vals.append(np.mean(vals))
        null_vals = np.array(null_vals)
        p = float(np.mean(null_vals >= observed)) if len(null_vals) else float("nan")
        rows.append({
            "target": target, "observed_high_minus_low": observed,
            "null_mean": float(null_vals.mean()) if len(null_vals) else float("nan"),
            "null_std": float(null_vals.std()) if len(null_vals) else float("nan"),
            "p_value": p, "n_perm": int(len(null_vals)),
        })
    return pd.DataFrame(rows)
