# -*- coding: utf-8 -*-
"""生成 Canvas block_replace / str_replace 所需的 XML 与文本片段。"""
import os
import sys

sys.path.insert(0, r"G:\predict\bladder-ici-response-prediction\scripts")
from patch_round3_conclusion import ABS_CONC_NEW, ABS_RES_NEW_1, ABS_RES_NEW_2, C1, C2, C3, C4  # noqa

OUT = os.path.join(os.environ["TEMP"], "canvas_patch")
os.makedirs(OUT, exist_ok=True)

P_ATTR = 'first-line-indent="24pt" line-height="1.5" spacing-after="10pt"'
S_ATTR = ('bold="false" italic="false" font-size="12pt" font-family-ascii="Arial" '
          'font-family-east-asia="微软雅黑" font-family-h-ansi="Arial" font-family-cs-theme="minorBidi"')

SEC5 = [
    ("doxKu6qs4aSq7ckGiYpiRj4kGio", C1),
    ("dox3u7bX3dG7U2CgPwJxdY2op4V", C2),
    ("doxOSdxsl1uePGoE2s472teusoV", C3),
    ("dox0uCBA4Rg1xB7yzoIM5wlrTwh", C4),
]

for i, (bid, text) in enumerate(SEC5, 1):
    xml = '<p id="%s" %s><span %s>%s</span></p>' % (bid, P_ATTR, S_ATTR, text)
    path = os.path.join(OUT, "sec5_p%d.xml" % i)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(xml)
    print("wrote", path, len(xml))


def dump(name, text):
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("wrote", path, len(text))


dump("abs_res_1.txt", ABS_RES_NEW_1)
dump("abs_res_2.txt", ABS_RES_NEW_2)


# 摘要结论段：保留“结论：”加粗前缀
def abs_conc_xml(bid):
    return ('<p id="%s" %s><span bold="true" %s>结论：</span>'
            '<span bold="false" %s> %s</span></p>') % (bid, P_ATTR, S_ATTR, S_ATTR, ABS_CONC_NEW)


dump("abs_conc_tpl.xml", abs_conc_xml("__BID__"))
