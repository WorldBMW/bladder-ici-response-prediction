# -*- coding: utf-8 -*-
"""md 同步括号修整（容错：md 与 docx 结构差异处跳过）。"""
from pathlib import Path
import importlib.util

spec = importlib.util.spec_from_file_location('fp', r'G:\predict\bladder-ici-response-prediction\scripts\fix_parens.py')
# 不执行 fix_parens（它需要 argv），直接复用其 PAIRS 定义
src = Path(r'G:\predict\bladder-ici-response-prediction\scripts\fix_parens.py').read_text(encoding='utf-8')
ns = {}
start = src.index('PAIRS = [')
end = src.index(']\n', start) + 2
exec(src[start:end], ns)
PAIRS = ns['PAIRS']

MD = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
t = MD.read_text(encoding='utf-8')
done, skip = 0, []
for old, new in PAIRS:
    c = t.count(old)
    if c == 0:
        skip.append(old[:26])
        continue
    t = t.replace(old, new)
    done += c
MD.write_text(t, encoding='utf-8')
print('replaced', done)
print('skipped', len(skip))
for s in skip:
    print('  -', s)
