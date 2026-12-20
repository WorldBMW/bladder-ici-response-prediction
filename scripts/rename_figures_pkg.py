# -*- coding: utf-8 -*-
"""按新图号重排投稿包 Figures/：原 S2 升为 Figure2，原 Figure2/3/4 顺延，补充图 S3–S5 前移。"""
import sys, shutil
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
FIG = Path(r"G:\predict\bladder-ici-response-prediction\papers\Frontiers_in_Oncology\Figures")
TMP = FIG / "_rename_tmp"
TMP.mkdir(exist_ok=True)

# 旧名 -> 新名
MAP = {
    "Supplementary_Figure_S2.png": "Figure2.png",        # 覆盖度/重要性图升为正文图 2
    "Figure2.png": "Figure3.png",                        # 单细胞
    "Figure3.png": "Figure4.png",                        # bulk 谱系
    "Figure4.png": "Figure5.png",                        # 空间
    "Supplementary_Figure_S3.png": "Supplementary_Figure_S2.png",  # 生存箱线
    "Supplementary_Figure_S4.png": "Supplementary_Figure_S3.png",  # 形态学相关
    "Supplementary_Figure_S5.png": "Supplementary_Figure_S4.png",  # 亚组森林
}

for old, new in MAP.items():
    src = FIG / old
    if src.exists():
        shutil.move(str(src), str(TMP / old))
        print("搬出", old)
    else:
        print("缺失", old)

for old, new in MAP.items():
    src = TMP / old
    if src.exists():
        shutil.move(str(src), str(FIG / new))
        print("落位", old, "->", new)

TMP.rmdir()
print("\n最终:")
for p in sorted(FIG.glob("*.png")):
    print("  ", p.name)
