# -*- coding: utf-8 -*-
"""生成第 2 部分重建所需的 Canvas DocxXML 片段（h3 标题 + 正文段）。"""
import os
import re
import sys

sys.path.insert(0, r"G:\predict\bladder-ici-response-prediction\scripts")
from patch_methods_restructure import S  # noqa

OUT = os.path.join(os.environ["TEMP"], "canvas_patch", "methods")
os.makedirs(OUT, exist_ok=True)

H3_ATTR = 'spacing-before="10pt" spacing-after="0pt" line-height="1.15" keep-next="true" keep-lines="true"'
H3_SPAN = ('italic="false" text-color="rgb(79,129,189)" font-size="12pt" font-family-ascii="Arial" '
           'font-family-east-asia="微软雅黑" font-family-h-ansi="Arial" font-family-cs-theme="majorBidi"')

P_ATTR = 'first-line-indent="24pt" line-height="1.5" spacing-after="10pt"'
S_ATTR = ('bold="false" italic="false" font-size="12pt" font-family-ascii="Arial" '
          'font-family-east-asia="微软雅黑" font-family-h-ansi="Arial" font-family-cs-theme="minorBidi"')
SB_ATTR = ('italic="false" font-size="12pt" font-family-ascii="Arial" '
           'font-family-east-asia="微软雅黑" font-family-h-ansi="Arial" font-family-cs-theme="minorBidi"')


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


segs = []
for head, paras in S:
    segs.append('<h3 %s><b><span %s>%s</span></b></h3>' % (H3_ATTR, H3_SPAN, esc(head)))
    for p in paras:
        parts = re.split(r"\*\*(.+?)\*\*", p)
        buf = []
        for i, part in enumerate(parts):
            if part == "":
                continue
            if i % 2 == 1:
                buf.append("<b><span %s>%s</span></b>" % (SB_ATTR, esc(part)))
            else:
                buf.append("<span %s>%s</span>" % (S_ATTR, esc(part)))
        segs.append("<p %s>%s</p>" % (P_ATTR, "".join(buf)))

for i, s in enumerate(segs):
    with open(os.path.join(OUT, "seg_%02d.xml" % i), "w", encoding="utf-8", newline="") as f:
        f.write(s)

print("片段数", len(segs))
print("总字符", sum(len(s) for s in segs))
