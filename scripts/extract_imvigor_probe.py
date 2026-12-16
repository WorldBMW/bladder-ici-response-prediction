"""patch rdata 跳过 environment enclosure 递归，提取 IMvigor210 表达+表型。"""
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import rdata
import rdata.conversion._conversion as rc

# ---- monkey-patch: 不递归 environment enclosure（崩溃根源）----
_orig = rc.convert_env
def convert_env_safe(r_env, conversion_function):
    frame = conversion_function(r_env.value.frame)
    hash_table = conversion_function(r_env.value.hash_table)
    dictionary = {}
    if hash_table is not None:
        for d in hash_table:
            if d is not None and isinstance(d, dict):
                dictionary.update(d)
    return rc.REnvironment(dictionary, None, frame=frame)
rc.convert_env = convert_env_safe

# 同时让 Converter 用 patch 后的函数（它通过模块引用）
try:
    from rdata.conversion import _conversion as _c
    _c.convert_env = convert_env_safe
except Exception:
    pass

EXT = Path(r"g:\predict\bladder-ici-response-prediction\data\raw\IMvigor210\_extracted\IMvigor210CoreBiologies\data")


def tree(obj, name="root", depth=0, maxd=5):
    ind = "  " * depth
    if depth > maxd:
        print(f"{ind}{name}: <maxdepth> {type(obj).__name__}")
        return
    t = type(obj).__name__
    if isinstance(obj, np.ndarray):
        print(f"{ind}{name}: ndarray shape={obj.shape} dtype={obj.dtype}")
        if obj.size <= 30:
            print(f"{ind}   {obj.ravel()[:12]}")
        return
    if isinstance(obj, pd.DataFrame):
        print(f"{ind}{name}: DataFrame {obj.shape} cols={list(obj.columns)[:20]}")
        return
    if isinstance(obj, dict):
        print(f"{ind}{name}: dict keys={list(obj.keys())[:20]}")
        for k in list(obj.keys())[:20]:
            tree(obj[k], f"{name}.{k}", depth + 1, maxd)
        return
    if isinstance(obj, (list, tuple)):
        print(f"{ind}{name}: {t} len={len(obj)}")
        for i, v in enumerate(obj[:6]):
            tree(v, f"{name}[{i}]", depth + 1, maxd)
        return
    # REnvironment / 其他
    d = [a for a in dir(obj) if not a.startswith("_")]
    print(f"{ind}{name}: {t} attrs={d[:15]}")
    for attr in d[:12]:
        try:
            v = getattr(obj, attr)
            if not callable(v):
                tree(v, f"{name}.{attr}", depth + 1, maxd)
        except Exception:
            pass

for fn in ["cds.RData", "dat19.RData", "dat25.RData", "dat57.RData", "fmone.RData"]:
    fp = EXT / fn
    print(f"\n{'='*60}\n{fn}\n{'='*60}")
    if not fp.exists():
        print("  missing"); continue
    try:
        parsed = rdata.parser.parse_file(str(fp))
        conv = rdata.conversion.convert(parsed)
        print("converted type:", type(conv).__name__)
        if isinstance(conv, dict):
            print("keys:", list(conv.keys()))
            for k in conv:
                tree(conv[k], k, maxd=4)
        else:
            tree(conv, "conv", maxd=4)
    except Exception as e:
        import traceback; traceback.print_exc(limit=4)
