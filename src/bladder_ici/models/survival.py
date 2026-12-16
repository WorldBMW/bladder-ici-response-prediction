"""生存分析：Cox 比例风险模型、C-index、风险分层与 log-rank（计划书次要终点）。

用于：
- TCGA-BLCA 上以形态学/耐药程序分构建预后模型；
- GSE32894/GSE31684 等无影像外部队列中验证转录组程序分与生存的关联。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from ..config import Config


@dataclass
class SurvivalResult:
    c_index: float
    hr_high_vs_low: Optional[float]
    p_value_logrank: Optional[float]
    summary: Dict
    strata: Optional[pd.Series] = None  # patient_id → 1=高风险


class SurvivalExperiment:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def fit_cox(self, df: pd.DataFrame, feature_cols: List[str],
                time_col: Optional[str] = None, event_col: Optional[str] = None):
        """拟多变量 Cox；df 含 patient_id + 特征 + 时间/事件列。返回 cph 对象。"""
        from lifelines import CoxPHFitter
        time_col = time_col or self.cfg.survival.time_col
        event_col = event_col or self.cfg.survival.event_col
        cols = [c for c in feature_cols if c in df.columns] + [time_col, event_col]
        sub = df[cols].dropna()
        cph = CoxPHFitter(penalizer=0.1)
        cph.fit(sub, duration_col=time_col, event_col=event_col)
        return cph

    def univariate_score(self, df: pd.DataFrame, score_col: str,
                         time_col: Optional[str] = None,
                         event_col: Optional[str] = None) -> SurvivalResult:
        """单变量：连续 score 的 C-index + 中位数分层的 log-rank 与 HR。"""
        from lifelines import CoxPHFitter
        from lifelines.statistics import logrank_test
        time_col = time_col or self.cfg.survival.time_col
        event_col = event_col or self.cfg.survival.event_col

        sub = df[["patient_id", score_col, time_col, event_col]].dropna().copy()
        cph = CoxPHFitter(penalizer=0.1)
        cph.fit(sub[[score_col, time_col, event_col]],
                duration_col=time_col, event_col=event_col)
        c_index = float(cph.concordance_index_)

        thr = sub[score_col].median()
        strata = (sub[score_col] > thr).astype(int)
        sub = sub.assign(high=strata.values)
        high = sub[sub["high"] == 1]
        low = sub[sub["high"] == 0]
        hr = float(np.exp(cph.params_[score_col]))  # 单位 score 的 HR
        if len(high) > 0 and len(low) > 0:
            lr = logrank_test(high[time_col], low[time_col],
                              high[event_col], low[event_col])
            p = float(lr.p_value)
        else:
            p = float("nan")

        strata_series = sub.set_index("patient_id")["high"].astype(int)
        return SurvivalResult(
            c_index=c_index, hr_high_vs_low=hr, p_value_logrank=p,
            summary={"score_col": score_col, "n": int(len(sub)),
                     "n_high": int(len(high)), "n_low": int(len(low))},
            strata=strata_series,
        )
