"""用 rdata 解析 IMvigor210 的 ExpressionSet，递归打印对象结构。"""
from pathlib import Path
import rdata
import pandas as pd

ext = Path(r"g:\predict\bladder-ici-response-prediction\data\raw\IMvigor210\_extracted\IMvigor210CoreBiologies\data")

def describe(obj, depth=0, max_depth=6, name="root"):
    indent = "  " * depth
    t = type(obj).__name__
    if depth > max_depth:
        print(f"{indent}{name}: <{t}> (max depth)")
        return
    # pandas DataFrame
    if isinstance(obj, pd.DataFrame):
        print(f"{indent}{name}: DataFrame {obj.shape} cols={list(obj.columns)[:15]}")
        return
    # dict / R list
    if isinstance(obj, dict):
        print(f"{indent}{name}: dict keys={list(obj.keys())[:20]}")
        for k in list(obj.keys())[:25]:
            describe(obj[k], depth + 1, max_depth, str(k))
        return
    # list
    if isinstance(obj, list):
        print(f"{indent}{name}: list len={len(obj)}")
        for i, v in enumerate(obj[:8]):
            describe(v, depth + 1, max_depth, f"[{i}]")
        return
    # numpy array
    try:
        import numpy as np
        if isinstance(obj, np.ndarray):
            print(f"{indent}{name}: ndarray shape={obj.shape} dtype={obj.dtype}")
            if obj.size <= 20:
                print(f"{indent}   values={obj.ravel()[:10]}")
            return
    except Exception:
        pass
    # rdata 自定义对象（RObject等）— 看其属性
    attrs = getattr(obj, "__dict__", None)
    if attrs:
        keys = list(attrs.keys())
        print(f"{indent}{name}: <{t}> attrs={keys[:25]}")
        for k in keys[:25]:
            try:
                describe(attrs[k], depth + 1, max_depth, f".{k}")
            except Exception as e:
                print(f"{indent}   .{k}: ERROR {e}")
        return
    print(f"{indent}{name}: <{t}> = {repr(obj)[:120]}")


for fn in ["cds.RData", "fmone.RData"]:
    fp = ext / fn
    print(f"\n{'='*60}\n{fn}\n{'='*60}")
    if not fp.exists():
        print("  missing"); continue
    try:
        parsed = rdata.parser.parse_file(str(fp))
        converted = rdata.conversion.convert(parsed)
        print("converted type:", type(converted), "keys:", list(converted.keys()) if isinstance(converted, dict) else "n/a")
        for k, v in converted.items():
            describe(v, name=k)
    except Exception as e:
        import traceback; traceback.print_exc()
