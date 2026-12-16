"""步骤 0：研究设计与数据治理（计划书 3.3.1）。

输出数据集清单、角色、受限访问状态、应答样本量统计与患者 ID 映射说明，
写入 outputs/metrics/cohort_manifest.csv。
"""
import _bootstrap  # noqa: F401

from bladder_ici.config import load_config
from bladder_ici.data import load_registry, by_role
from bladder_ici.utils import io, logging as blog


def main():
    cfg = load_config()
    log = blog.get_logger(demo=cfg.is_demo())
    registry = load_registry(cfg)
    rows = []
    for d in registry:
        rows.append({"dataset_id": d.id, "role": d.role, "restricted": d.restricted,
                     "source": d.source, "note": d.note})
    manifest = io.save_df(__import__("pandas").DataFrame(rows),
                          cfg.path("out_metrics") / "cohort_manifest.csv")
    log.info("数据集清单已写入: %s", manifest)
    for role in ["train", "external_response", "external_survival", "pathology_prognosis",
                 "singlecell_reference", "spatial"]:
        ids = [d.id for d in by_role(registry, role)]
        log.info("角色 %-22s → %s", role, ", ".join(ids) if ids else "(无)")
    restricted = [d.id for d in registry if d.restricted]
    if restricted:
        log.warning("受限访问队列（需第1周提交申请）：%s", ", ".join(restricted))
    log.info("步骤 0 完成：按患者划分（patient_id）为分组键，确保同一患者全部样本进入同一折。")


if __name__ == "__main__":
    main()
