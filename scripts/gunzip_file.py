# -*- coding: utf-8 -*-
"""解压 .gz 文件（用于 h5ad.gz），保留原文件。输出同名去掉 .gz。"""
import sys, gzip, shutil
from pathlib import Path
for src in sys.argv[1:]:
    src=Path(src)
    if src.suffix!=".gz":
        print(f"skip (not .gz): {src}"); continue
    dst=src.with_suffix("")  # 去掉 .gz
    if dst.exists() and dst.stat().st_size>0:
        print(f"exists, skip: {dst.name} ({dst.stat().st_size/1e6:.1f} MB)"); continue
    print(f"decompressing {src.name} -> {dst.name} ...", flush=True)
    with gzip.open(src,"rb") as fi, open(dst,"wb") as fo:
        shutil.copyfileobj(fi, fo, length=1024*1024)
    print(f"done: {dst.name} ({dst.stat().st_size/1e6:.1f} MB)")
