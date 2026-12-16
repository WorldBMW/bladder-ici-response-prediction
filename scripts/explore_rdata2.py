"""rdata 只 parse 不 convert，手动遍历 R 对象树找 matrix / data.frame。"""
from pathlib import Path
import rdata
import numpy as np

ext = Path(r"g:\predict\bladder-ici-response-prediction\data\raw\IMvigor210\_extracted\IMvigor210CoreBiologies\data")


def walk(obj, path, depth=0, max_depth=8):
    """递归打印 R 对象树，标记 matrix/data.frame。"""
    if depth > max_depth:
        return
    tname = type(obj).__name__
    # 取类属性
    cls = None
    attrs = getattr(obj, "attributes", None)
    if attrs is not None:
        try:
            for a in attrs.value:
                if a.tag == "class":
                    cls = a.value.value if hasattr(a.value, "value") else str(a.value)
        except Exception:
            pass
    tag = f"{tname}" + (f" [class={cls}]" if cls else "")
    info = ""
    # matrix: RObject with value=ndarray? 看 value
    val = getattr(obj, "value", None)
    if val is not None:
        if isinstance(val, np.ndarray):
            info = f" ndarray shape={val.shape} dtype={val.dtype}"
        elif isinstance(val, (str, int, float)):
            info = f" = {repr(val)[:60]}"
    print(f"{'  '*depth}{path}: {tag}{info}")
    # 遍历 attributes
    if attrs is not None:
        try:
            for a in attrs.value:
                tag2 = getattr(a, "tag", None)
                if tag2 in ("names", "dim", "dimnames", "class", "row.names"):
                    # 打印 dim/dimnames 摘要但不深递归
                    v = a.value
                    vv = getattr(v, "value", v)
                    if isinstance(vv, np.ndarray):
                        print(f"{'  '*(depth+1)}@{tag2}: shape={vv.shape} {str(vv.ravel()[:6])[:80]}")
                    continue
                walk(a.value, f"{path}@{tag2}", depth + 1, max_depth)
        except Exception:
            pass
    # value 若是 RList 则遍历
    if val is not None and type(val).__name__ in ("RList", "RDict"):
        try:
            for i, item in enumerate(val.value[:6]):
                walk(item, f"{path}[{i}]", depth + 1, max_depth)
        except Exception:
            pass


for fn in ["cds.RData"]:
    fp = ext / fn
    print(f"\n{'='*60}\n{fn}\n{'='*60}")
    parsed = rdata.parser.parse_file(str(fp))
    print("parsed type:", type(parsed).__name__)
    top = getattr(parsed, "object", None)
    print("top object type:", type(top).__name__)
    walk(top, "top", max_depth=6)
