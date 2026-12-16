"""直接 inspect rdata 解析后的 RObject 内部结构。"""
from pathlib import Path
import rdata
import numpy as np

ext = Path(r"g:\predict\bladder-ici-response-prediction\data\raw\IMvigor210\_extracted\IMvigor210CoreBiologies\data")
fp = ext / "cds.RData"
parsed = rdata.parser.parse_file(str(fp))
top = parsed.object

def insp(obj, name, depth=0, maxd=4):
    if depth > maxd:
        return
    ind = "  " * depth
    tn = type(obj).__name__
    print(f"{ind}{name}: {tn}")
    d = [a for a in dir(obj) if not a.startswith("__")]
    print(f"{ind}   dir={d}")
    for attr in d:
        try:
            v = getattr(obj, attr)
        except Exception as e:
            print(f"{ind}   .{attr}: ERR {e}"); continue
        if attr in ("value", "attributes", "info", "tag"):
            vt = type(v).__name__
            extra = ""
            if isinstance(v, np.ndarray):
                extra = f" shape={v.shape}"
            elif isinstance(v, (list, tuple)):
                extra = f" len={len(v)}"
            elif isinstance(v, str):
                extra = f" ={v[:50]}"
            print(f"{ind}   .{attr}: {vt}{extra}")
            if attr == "attributes" and v is not None:
                # 递归看 attributes 的元素
                try:
                    for i, item in enumerate(v.value[:30] if hasattr(v, "value") else v[:30]):
                        tg = getattr(item, "tag", None)
                        print(f"{ind}     attr[{i}] tag={tg} type={type(item).__name__}")
                        if tg in ("class", "names", "dim"):
                            vv = item.value
                            print(f"{ind}        -> {type(vv).__name__} {repr(vv)[:80]}")
                except Exception as e:
                    print(f"{ind}     attr iter ERR: {e}")
        # 对 value 若是 RList 继续
    if depth < maxd:
        val = getattr(obj, "value", None)
        if isinstance(val, (tuple, list)):
            for i, item in enumerate(val[:6]):
                insp(item, f"{name}.value[{i}]", depth + 1, maxd)
        elif type(val).__name__ == "RList":
            try:
                for i, item in enumerate(val.value[:6]):
                    insp(item, f"{name}.value[{i}]", depth + 1, maxd)
            except Exception as e:
                print(f"{ind}   value iter ERR {e}")
        ro = getattr(obj, "referenced_object", None)
        if ro is not None and ro is not obj:
            insp(ro, f"{name}.next", depth + 1, maxd)

insp(top, "top")
