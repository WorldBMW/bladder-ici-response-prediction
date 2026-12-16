"""步骤 6：空间生态位层（计划书 3.3.7）。

假说：高危（signature 高）spots 的 CAF / SPP1+ 巨噬 score 是否显著高于低危组。
阴性对照：同一切片内 toroidal shift 空间置换（不跨切片随机化）。

真实空间数据（GSE171351/GSE319536 Visium）需下载并经 RCTD/Cell2location 反卷积
得到 spots 水平的 CAF / SPP1+ 巨噬 score 后接入；本脚本在演示 spots 上运行该
统计检验骨架以验证流程正确性，结果不得作为真实空间结论。
"""
import _bootstrap  # noqa: F401

import warnings
from pathlib import Path
import importlib.util

from bladder_ici.config import load_config
from bladder_ici.spatial import colocalization_test, generate_demo_spots
from bladder_ici.utils import io, logging as blog

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]


def _try_real_spatial(log):
    """若已下载 GSE171351 真实 Visium 空间数据，运行真实空间分析。
    返回 True 表示已跑真实分析（不再跑骨架）。"""
    h5 = ROOT / "data" / "raw" / "spatial" / "GSE171351_combined_visium.h5ad.gz"
    script = ROOT / "scripts" / "run_spatial_gse171351.py"
    if not (h5.exists() and script.exists()):
        return False
    try:
        log.info("检测到 GSE171351 真实空间数据，运行真实空间生态位分析……")
        spec = importlib.util.spec_from_file_location("run_spatial_real", str(script))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.main()
        log.info("真实空间分析完成（见 spatial_* 结果文件）。")
        return True
    except Exception as e:  # noqa: BLE001
        log.warning("真实空间分析失败（回退骨架）：%s: %s", type(e).__name__, e)
        return False


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())

    if _try_real_spatial(log):
        log.info("步骤 6 完成（真实空间数据）。")
        return

    # 骨架：在演示 spots 上验证流程（数据缺失时的回退）
    spots = generate_demo_spots(random_state=cfg.project.random_seed)
    n_perm = cfg.negative_controls.spatial_toroidal_shift.n_permutations
    res = colocalization_test(
        spots, signature_col="signature_score",
        target_cols=["caf_score", "spp1_score"],
        n_permutations=n_perm, random_state=cfg.project.random_seed)
    io.save_df(res, cfg.path("out_metrics") / "spatial_niche_colocalization.csv")
    log.info("空间共定位检验（toroidal 置换骨架，n_perm=%d）:\n%s",
             n_perm, res.to_string(index=False))
    log.info("流程验证完成。真实分析需在 data/raw/spatial/ 放入反卷积后的 spots 表，"
             "包含 section/x/y/signature_score/caf_score/spp1_score 列。")
    log.info("步骤 6 完成（骨架）。")


if __name__ == "__main__":
    main()
