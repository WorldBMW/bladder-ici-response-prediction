# -*- coding: utf-8 -*-
import csv
from pathlib import Path

p = Path(r'G:\predict\bladder-ici-response-prediction\results\metrics\deconvolution_fractions.csv')
rows = list(csv.DictReader(open(p, encoding='utf-8')))
print('n', len(rows))
epi = [float(r['epithelial_frac']) for r in rows]
mye = [float(r['myeloid_frac']) for r in rows]
lym = [float(r['lymphoid_frac']) for r in rows]
print('epi zero', sum(1 for v in epi if v == 0.0), 'epi <0.01', sum(1 for v in epi if v < 0.01))
print('epi median %.3f max %.3f' % (sorted(epi)[len(epi)//2], max(epi)))
print('mye median %.3f' % sorted(mye)[len(mye)//2])
print('lym median %.3f' % sorted(lym)[len(lym)//2])
s = [float(r['coef_sum']) for r in rows]
print('coef_sum median %.3f min %.3f max %.3f' % (sorted(s)[len(s)//2], min(s), max(s)))
