"""空间生态位层：spots 反卷积（需 RCTD/Cell2location 等）与共定位置换检验。"""
from . import niche
from .niche import colocalization_test, toroidal_shift, generate_demo_spots

__all__ = ["niche", "colocalization_test", "toroidal_shift", "generate_demo_spots"]
