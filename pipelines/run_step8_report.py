"""步骤 8：成稿与可复现归档（计划书 3.3.9）。

汇总各步骤产出到 outputs/metrics/summary.json，并列出全部产物清单，
供论文图表与可复现归档使用。
"""
import _bootstrap  # noqa: F401

import json
from pathlib import Path

from bladder_ici.config import load_config
from bladder_ici.utils import io, logging as blog


def _try_read_csv(path: Path):
    import pandas as pd
    try:
        return pd.read_csv(path)
    except Exception:
        return None


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    metrics_dir = Path(cfg.path("out_metrics"))
    figs_dir = Path(cfg.path("out_figures"))

    summary = {"demo": cfg.is_demo(), "artifacts": {"metrics": [], "figures": [], "models": []}}
    key_metrics = {}

    # 模型对比
    mc = metrics_dir / "response_model_comparison.csv"
    df = _try_read_csv(mc)
    if df is not None:
        best = df.sort_values("auc", ascending=False).iloc[0]
        key_metrics["best_oof_auc"] = float(best["auc"])
        key_metrics["best_model"] = str(best["tag"])
    # 外部验证
    ev = metrics_dir / "external_validation.csv"
    df = _try_read_csv(ev)
    if df is not None and len(df):
        key_metrics["external_auc"] = {r["cohort"]: float(r["auc"]) for _, r in df.iterrows()}
    # TCGA 生存
    tj = metrics_dir / "tcga_clinical_increment.json"
    if tj.exists():
        inc = io.load_json(tj)
        key_metrics["tcga_c_index_baseline"] = inc.get("c_index_baseline")
        key_metrics["tcga_c_index_full"] = inc.get("c_index_full")
    summary["key_metrics"] = key_metrics

    for p in sorted(metrics_dir.glob("*")):
        if p.is_file():
            summary["artifacts"]["metrics"].append(p.name)
    for p in sorted(figs_dir.glob("*")):
        if p.is_file():
            summary["artifacts"]["figures"].append(p.name)
    for p in sorted(Path(cfg.path("out_models")).glob("*")):
        if p.is_file():
            summary["artifacts"]["models"].append(p.name)

    out = io.save_json(summary, str(metrics_dir / "summary.json"))
    log.info("汇总报告已写入: %s", out)
    log.info("关键指标: %s", json.dumps(key_metrics, ensure_ascii=False, indent=2))
    log.info("步骤 8 完成：请核对 outputs/ 下产物，真实数据切换后重跑全流程。")


if __name__ == "__main__":
    main()
