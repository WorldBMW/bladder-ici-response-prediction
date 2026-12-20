# -*- coding: utf-8 -*-
"""md 摘要同步（md 用 **标签：** 格式）。"""
from pathlib import Path
import importlib.util

spec = importlib.util.spec_from_file_location('pa', r'G:\predict\bladder-ici-response-prediction\scripts\polish_abstract.py')
pa = importlib.util.module_from_spec(spec)
import sys
sys.argv = ['x', 'noop']
try:
    spec.loader.exec_module(pa)
except SystemExit:
    pass

MD = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
lines = MD.read_text(encoding='utf-8').split('\n')
n = 0
for i, ln in enumerate(lines):
    for k, v in pa.NEW.items():
        tag = '**' + k + '**'
        if ln.startswith(tag) and len(ln) > 40:
            lines[i] = tag + ' ' + v
            n += 1
    if ln.startswith('**关键词：**'):
        lines[i] = '**关键词：** ' + pa.KW.split('：', 1)[1].strip()
        n += 1
assert n == 5, n
MD.write_text('\n'.join(lines), encoding='utf-8')
print('md ok, replaced', n)
print([l[:24] for l in lines[18:27] if l.strip()])
