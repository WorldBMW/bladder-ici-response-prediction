# -*- coding: utf-8 -*-
import anndata as ad
import pandas as pd

P1 = r'G:\predict\bladder-ici-response-prediction\data\raw\GSE169379\GSE169379_MIBC_snSeq.h5ad'
P2 = r'G:\predict\bladder-ici-response-prediction\data\raw\GSE169379\GSE169379_non_tumor_snSeq.h5ad'
P3 = r'G:\predict\bladder-ici-response-prediction\data\processed\scrna_gse135337_reannotated.h5ad'

for p in (P1, P2, P3):
    a = ad.read_h5ad(p, backed='r')
    print('===', p.split('\\')[-1])
    print(' shape', a.shape)
    print(' obs cols', list(a.obs.columns)[:20])
    print(' var cols', list(a.var.columns)[:10])
    for c in a.obs.columns:
        if a.obs[c].dtype.name in ('category', 'object') and a.obs[c].nunique() < 30:
            print('  %s: %s' % (c, list(a.obs[c].astype(str).unique())[:15]))
    print(' var names head', list(a.var_names[:5]))
    a.file.close()

b = pd.read_csv(r'G:\predict\bladder-ici-response-prediction\data\raw\IMvigor210\expression.csv', nrows=3, index_col=0)
print('=== IMvigor210 expression head')
print(b.iloc[:3, :4])
