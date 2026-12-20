# -*- coding: utf-8 -*-
import h5py
import numpy as np

P1 = r'G:\predict\bladder-ici-response-prediction\data\raw\GSE169379\GSE169379_MIBC_snSeq.h5ad'
P2 = r'G:\predict\bladder-ici-response-prediction\data\raw\GSE169379\GSE169379_non_tumor_snSeq.h5ad'

for p in (P1, P2):
    print('===', p.split('\\')[-1])
    with h5py.File(p, 'r') as f:
        print(' X shape', f['X/indptr'].shape, 'nnz', f['X/data'].shape)
        print(' obs keys', list(f['obs'].keys()))
        print(' obs/__categories keys', list(f['obs/__categories'].keys()))
        for k in ('celltype', 'initial_celltype', 'subtype', 'batch'):
            if k in f['obs/__categories']:
                cats = [c.decode() if isinstance(c, bytes) else c for c in f['obs/__categories'][k][:]]
                codes = f['obs'][k][:]
                print('  %s (%d cats): %s' % (k, len(cats), cats))
                print('    counts', dict(zip(cats, np.bincount(codes, minlength=len(cats)).tolist())))
        print(' var keys', list(f['var'].keys()))
        vk = f['var']
        for k in vk.keys():
            o = vk[k]
            if isinstance(o, h5py.Dataset):
                print('   var/%s %s %s' % (k, o.dtype, o.shape))
                if o.shape and len(o.shape) == 1 and o.dtype.kind in 'SO':
                    print('     ex', [x.decode() if isinstance(x, bytes) else x for x in o[:5]])
        print(' uns keys', list(f['uns'].keys())[:10])
        if 'layers' in f:
            print(' layers', list(f['layers'].keys()))
