"""配置加载测试。"""
from bladder_ici.config import load_config, PROJECT_ROOT


def test_load_config_basic():
    cfg = load_config(reload=True)
    assert cfg.project.random_seed > 0
    assert cfg.is_demo() is True
    # 路径应解析为绝对路径并指向项目内
    assert PROJECT_ROOT in cfg.path("data_raw").parents or cfg.path("data_raw").exists()


def test_datasets_present():
    cfg = load_config()
    ids = [d.id for d in cfg.datasets]
    assert "IMvigor210" in ids
    assert "TCGA_BLCA" in ids
