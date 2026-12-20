# -*- coding: utf-8 -*-
import h5py
import numpy as np
import pandas as pd

P1 = r'G:\predict\bladder-ici-response-prediction\data\raw\GSE169379\GSE169379_MIBC_snSeq.h5ad'

print('=== GSE169379 X value range')
with h5py.File(P1, 'r') as f:
    d = f['X/data']
    n = d.shape[0]
    step = max(1, n // 2000000)
    vals = d[::step].astype(np.float64)
    print(' sampled n', len(vals))
    print(' min %.4f max %.4f mean %.4f' % (vals.min(), vals.max(), vals.mean()))
    print(' integer-like ratio %.4f' % float(np.mean(np.abs(vals - np.round(vals)) < 1e-6)))
    print(' quantiles', np.percentile(vals, [1, 25, 50, 75, 99, 99.99]).round(4).tolist())
    L = f.attrs.get('log1p', None)
    print(' root log1p attr', L)
    print(' uns?', 'uns' in f)

print()
print('=== IMvigor210 expression')
b = pd.read_csv(r'G:\predict\bladder-ici-response-prediction\data\raw\IMvigor210\expression.csv', index_col=0, nrows=200)
print(' shape(head200)', b.shape)
arr = b.values.astype(np.float64)
print(' min %.3f max %.3f mean %.3f' % (arr.min(), arr.max(), arr.mean()))
print(' int ratio %.4f' % float(np.mean(np.abs(arr - np.round(arr)) < 1e-6)))
print(' first genes', list(b.index[:8]))
print(' first samples', list(b.columns[:5]))

full = pd.read_csv(r'G:\predict\bladder-ici-response-prediction\data\raw\IMvigor210\expression.csv', index_col=0, usecols=[0])
print(' full n genes', full.shape[0], 'ex', list(full.index[:5]))
