"""规范化参考文献为 Frontiers 风格（仅处理 ^\d+\. 起头的参考文献行）：
1) 去掉期号：Year;Volume(Issue):pages → Year;Volume:pages
2) 页码范围连字符改半字线 –
3) doi:10. → doi: 10.（加空格）
不触碰正文与图注。"""
from __future__ import annotations
import re
from pathlib import Path
import sys

target = sys.argv[1] if len(sys.argv) > 1 else r"g:\predict\bladder-ici-response-prediction\manuscript_zh.md"
p = Path(target)
lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
out = []
for ln in lines:
    if re.match(r"^\d+\.\s", ln):
        s = ln
        # 去期号
        s = re.sub(r"(\d{4};\d+)\(\d+\):", r"\1:", s)
        # 页码范围 → 半字线（冒号后的 数字-数字，含可能的首字母）
        s = re.sub(r":([A-Z]?\d+[A-Z]?)-(\d+[A-Z]?)", r":\1–\2", s)
        # doi 后加空格
        s = re.sub(r"\bdoi:10\.", "doi: 10.", s)
        out.append(s)
    else:
        out.append(ln)
p.write_text("".join(out), encoding="utf-8")
print("references normalized")
