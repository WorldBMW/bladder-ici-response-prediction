# -*- coding: utf-8 -*-
"""9 图全部作为正文图：重排投稿包 Figures/ 文件名。"""
import sys, shutil
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
FIG = Path(r"G:\predict\bladder-ici-response-prediction\papers\Frontiers_in_Oncology\Figures")
TMP = FIG / "_t"
TMP.mkdir(exist_ok=True)

MAP = {
    "Figure1.png": "Figure1.png",
    "Supplementary_Figure_S1.png": "Figure2.png",   # 校准曲线
    "Figure2.png": "Figure3.png",                    # 特征可得性
    "Supplementary_Figure_S2.png": "Figure4.png",   # 生存 C-index/HR
    "Supplementary_Figure_S3.png": "Figure5.png",   # 形态学相关
    "Figure3.png": "Figure6.png",                    # 单细胞
    "Figure4.png": "Figure7.png",                    # bulk 谱系
    "Figure5.png": "Figure8.png",                    # 空间
    "Supplementary_Figure_S4.png": "Figure9.png",   # 亚组森林
}
for old in MAP:
    src = FIG / old
    if src.exists():
        shutil.move(str(src), str(TMP / old))
    else:
        print("缺失", old)
for old, new in MAP.items():
    src = TMP / old
    if src.exists():
        shutil.move(str(src), str(FIG / new))
shutil.rmtree(TMP)
print("最终:")
for p in sorted(FIG.glob("*.png")):
    print("  ", p.name)
