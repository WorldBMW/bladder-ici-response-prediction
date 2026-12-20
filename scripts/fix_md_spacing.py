# -*- coding: utf-8 -*-
"""md 排版微调：声明节与参考文献之间的空行"""
import re
from pathlib import Path

MD = Path(r"G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md")
text = MD.read_text(encoding="utf-8")

text = text.replace("## 声明（Statements）\n**伦理声明", "## 声明（Statements）\n\n**伦理声明")

lines = text.splitlines()
ref_i = lines.index("## 参考文献")
out = []
i = 0
while i < len(lines):
    ln = lines[i]
    out.append(ln)
    if i > ref_i and re.match(r"^[A-ZÀ-Ý][^\n]*\(\d{4}\)", ln):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if nxt.strip() and not nxt.startswith("## "):
            out.append("")
    i += 1

MD.write_text("\n".join(out) + "\n", encoding="utf-8")
print({"ok": True, "lines": len(out)})
