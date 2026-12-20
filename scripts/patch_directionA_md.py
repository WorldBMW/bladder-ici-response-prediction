# -*- coding: utf-8 -*-
"""按 directionA_rules 修改 manuscript_zh_revised_v2.md。"""
import importlib.util
import shutil
import sys
from pathlib import Path

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
MD = ROOT / 'manuscript_zh_revised_v2.md'

spec = importlib.util.spec_from_file_location('rules', ROOT / 'scripts' / 'directionA_rules.py')
rules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rules)

INSERT_RULES = [
    ('第三，本文遇到的', rules.D41_4_NEW),
    ('与近期报道的 SPP1+ 巨噬细胞参与免疫耐药的结论方向一致', rules.D42_NEW_PARA),
]

text = MD.read_text(encoding='utf-8')
shutil.copyfile(MD, str(MD) + '.bak_Aprime')
lines = text.split('\n')

# 1) 整行替换
for key, new in rules.LINE_RULES:
    hits = [i for i, ln in enumerate(lines) if key in ln]
    if len(hits) != 1:
        print('FAIL line rule, hits=%d: %s' % (len(hits), key[:40]))
        sys.exit(1)
    lines[hits[0]] = new

# 2) 子串替换
for old, new in rules.SUB_RULES:
    joined = '\n'.join(lines)
    cnt = joined.count(old)
    if cnt != 1:
        print('FAIL sub rule, count=%d: %s' % (cnt, old[:40]))
        sys.exit(1)
    joined = joined.replace(old, new)
    lines = joined.split('\n')

# 3) 插入新段
for anchor, new_para in INSERT_RULES:
    hits = [i for i, ln in enumerate(lines) if anchor in ln]
    if len(hits) != 1:
        print('FAIL insert, hits=%d: %s' % (len(hits), anchor[:40]))
        sys.exit(1)
    lines.insert(hits[0] + 1, '')
    lines.insert(hits[0] + 2, new_para)

MD.write_text('\n'.join(lines), encoding='utf-8')
print('OK lines=%d' % len(lines))
