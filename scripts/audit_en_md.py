import re, sys, io

p = r'G:\predict\bladder-ici-response-prediction\papers\Frontiers_in_Oncology\manuscript_en.md'
txt = open(p, encoding='utf-8').read()
print('EN chars', len(txt), 'words', len(re.findall(r"[A-Za-z][A-Za-z'-]*", txt)))
print('--- headings ---')
for m in re.finditer(r'^(#{1,4})\s*(.+)$', txt, re.M):
    print(m.group(1), m.group(2)[:70])
print('--- figures/tables captions ---')
figs = re.findall(r'\*\*(Figure|Table)\s+(\d+)\.', txt)
from collections import Counter
print(Counter(figs))
print('--- abstract ---')
m = re.search(r'##\s*Abstract(.*?)(##|\Z)', txt, re.S | re.I)
if m:
    seg = m.group(1)
    print('abstract words', len(re.findall(r"[A-Za-z][A-Za-z'-]*", seg)))
    print(seg.strip()[:400])
print('--- refs ---')
refs = re.findall(r'^\s*\d+\.\s', txt, re.M)
print('ref-like lines', len(refs))
