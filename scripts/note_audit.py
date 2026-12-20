# -*- coding: utf-8 -*-
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
p = Path(r"G:\predict\bladder-ici-response-prediction\papers\Frontiers_in_Oncology\Peer_Review_Self_Audit_Report.md")
t = p.read_text(encoding="utf-8")
note = ("> **状态提示（2026-12-19 更新）：** 本报告针对改修前版本撰写（原题目、正文 9 表体系、"
        "形态学 3.7/3.8 在正文）。此后稿件已按审稿意见重构：题目改为机制解释型，正文现为 8 幅图、6 张表，"
        "形态学增量与跨模态关联移入补充表 S13、DUTRENEO 队列移入补充表 S14，正文统一为 39 个入模特征。"
        "本报告中的题目与表号请以当前 `manuscript_zh.docx` 为准。\n\n")
lines = t.splitlines(keepends=True)
if "状态提示（2026-12-19" not in t:
    lines.insert(2, note)
    p.write_text("".join(lines), encoding="utf-8")
    print("已加状态提示")
else:
    print("已存在")
