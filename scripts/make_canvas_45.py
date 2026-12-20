# -*- coding: utf-8 -*-
"""生成 4.5 六条段落的 Canvas XML（沿用原段落/字符属性）。"""
import os
import sys

sys.path.insert(0, r"G:\predict\bladder-ici-response-prediction\scripts")
from patch_45_limitations import ITEMS  # noqa

BIDS = [
    "doxTsJTR2NeeiqS3QIEOO5OxT8S",
    "dox8spA3OSfSO7vmrQIC72wTYWW",
    "doxWpStRZqdqIewTbOfMaPYUrcF",
    "dox2VcUnam089IOcT2cDlbR3lAZ",
    "dox5ULvaSGqx1eO8AUiho8I5hoy",
    "doxS0APCKZc3hVnOoiY3Rc64P1X",
]

P_ATTR = 'spacing-after="2pt" line-indent="18pt" line-height="1.15"'
S_ATTR = ('bold="false" italic="false" font-size="12pt" font-family-ascii="Arial" '
          'font-family-east-asia="微软雅黑" font-family-h-ansi="Arial" font-family-cs-theme="minorBidi"')
SB_ATTR = ('italic="false" font-size="12pt" font-family-ascii="Arial" '
           'font-family-east-asia="微软雅黑" font-family-h-ansi="Arial" font-family-cs-theme="minorBidi"')

out = os.path.join(os.environ["TEMP"], "canvas_patch")
os.makedirs(out, exist_ok=True)

for i, (bid, (title, body)) in enumerate(zip(BIDS, ITEMS), 1):
    xml = ('<p id="%s" %s><span %s>%d. </span><b><span %s>%s</span></b>'
           '<span %s>：%s</span></p>') % (bid, P_ATTR, S_ATTR, i, SB_ATTR, title, S_ATTR, body)
    path = os.path.join(out, "lim_p%d.xml" % i)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(xml)
    print("wrote", path, len(xml))
