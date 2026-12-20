# -*- coding: utf-8 -*-
"""清理 author–year 替换后产生的嵌套/相邻括号"""
import re
from pathlib import Path

MD = Path(r"G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md")
text = MD.read_text(encoding="utf-8")

PAIRS = [
    ("（ssGSEA）（Subramanian et al., 2005; Hänzelmann et al., 2013; Barbie et al., 2009）",
     "（ssGSEA；Subramanian et al., 2005; Hänzelmann et al., 2013; Barbie et al., 2009）"),
    ("pyComBat（Johnson et al., 2007）（以队列为 batch", "pyComBat（Johnson et al., 2007；以队列为 batch"),
    ("TRACE（Thakur et al., 2026）（IUCompPath/TRACE，无需授权）", "TRACE（Thakur et al., 2026；IUCompPath/TRACE，无需授权）"),
    ("GigaPath（Xu et al., 2024）（slide-level，20x）", "GigaPath（Xu et al., 2024；slide-level，20x）"),
    ("CHIEF（Wang et al., 2024）（10x）", "CHIEF（Wang et al., 2024；10x）"),
    ("TiTAN（Ding et al., 2025）（20x）（三者泛癌诊断性能经独立基准评估（Campanella et al., 2025））",
     "TiTAN（Ding et al., 2025；20x；三者泛癌诊断性能经独立基准评估，Campanella et al., 2025）"),
    ("GSE32894（Sjödahl et al., 2012）（n=308，224 例可评估生存）", "GSE32894（Sjödahl et al., 2012；n=308，224 例可评估生存）"),
    ("GSE135337（Lai et al., 2021）（7 例患者", "GSE135337（Lai et al., 2021；7 例患者"),
    ("GSE171351（Gouin et al., 2021）（10x Visium", "GSE171351（Gouin et al., 2021；10x Visium"),
    ("SHAP（SHapley Additive exPlanations）（Lundberg and Lee, 2017）", "SHAP（SHapley Additive exPlanations；Lundberg and Lee, 2017）"),
    ("DeLong 检验（DeLong et al., 1988）（midrank 方差-协方差估计）", "DeLong 检验（DeLong et al., 1988；midrank 方差-协方差估计）"),
    ("（IDI，近似正态检验）（Pencina et al., 2008）", "（IDI，近似正态检验；Pencina et al., 2008）"),
    ("（TIDE-exclusion，ssGSEA；（Jiang et al., 2018））", "（TIDE-exclusion，ssGSEA；Jiang et al., 2018）"),
    ("签名（（Mariathasan et al., 2018））", "签名（Mariathasan et al., 2018）"),
    ("签名（（Auslander et al., 2018））", "签名（Auslander et al., 2018）"),
    ("Wu et al., 2026）（本研究亦为阴性，见 3.10）", "Wu et al., 2026；本研究亦为阴性，见 3.10）"),
    ("转录组签名 （Jiang et al., 2018）", "转录组签名（Jiang et al., 2018）"),
    ("转录组签名 （Auslander et al., 2018）", "转录组签名（Auslander et al., 2018）"),
    ("转录组签名 （Mariathasan et al., 2018）", "转录组签名（Mariathasan et al., 2018）"),
]

miss = []
for old, new in PAIRS:
    if old not in text:
        miss.append(old[:45])
    text = text.replace(old, new)

MD.write_text(text, encoding="utf-8")
left = [(text[max(0, m.start() - 25): m.start() + 25]) for m in re.finditer(r"）（|（（", text)]
print({"missed": miss, "left_pairs": len(left), "samples": left[:6]})
