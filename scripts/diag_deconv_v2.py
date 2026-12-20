# -*- coding: utf-8 -*-
"""诊断 v2 退化原因（CAF 占 91%）：看 marker 在 sc 参考谱与 bulk 的绝对水平是否可比。"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

OUT_M = ROOT / "results" / "metrics"
fr = pd.read_csv(OUT_M / 'deconv_v2_fractions.csv')
bulk = pd.read_csv(ROOT / "data" / "raw" / "IMvigor210" / "expression.csv", index_col=0)
bulk.index = bulk.index.astype(str)
bulk.columns = [str(int(float(c))) for c in bulk.columns]
bulk = bulk.loc[:, ~bulk.columns.duplicated()].groupby(level=0).first()
bulk_cpm = bulk * (1e6 / bulk.sum(axis=0))

probe = ['EPCAM', 'KRT8', 'KRT18', 'KRT19', 'CDH1', 'UPK2', 'UPK3A',
         'COL1A1', 'COL1A2', 'DCN', 'LUM', 'FAP', 'PDGFRB',
         'PECAM1', 'VWF', 'CDH5', 'CD68', 'CSF1R', 'LYZ', 'ITGAM',
         'CD3D', 'CD3E', 'CD2', 'MS4A1', 'CD79A', 'MZB1', 'PTPRC']
probe = [g for g in probe if g in bulk_cpm.index]
sub = bulk_cpm.loc[probe]
print('=== bulk CPM（347 例）中位数 ===')
print(sub.median(axis=1).round(1).to_string())
print('\nbulk 每例 CPM 总和（应 ~1e6）: median %.0f' % bulk_cpm.sum(axis=0).median())

# 与 v1 比例对比
print('\n=== v2 fractions 均值 ===')
print(fr[[c for c in fr.columns if c.endswith("_frac")]].mean().round(3).to_string())

# marker 分与比例的散点关系（用 v2）
logcpm = np.log2(bulk_cpm + 1)
for lin, gl in [('Epithelial_tumor', ['EPCAM', 'KRT8', 'KRT18', 'KRT19']),
                ('Fibroblast_CAF', ['COL1A1', 'COL1A2', 'DCN', 'LUM']),
                ('Endothelial', ['PECAM1', 'VWF', 'CDH5']),
                ('Myeloid', ['CD68', 'CSF1R', 'AIF1', 'LYZ'])]:
    gl2 = [g for g in gl if g in logcpm.index]
    sc = logcpm.loc[gl2].mean()
    v = fr[lin + '_frac'].values
    print('  %-18s frac mean %.3f  vs marker logCPM mean %.2f  (frac>0.5 的样本 %d)'
          % (lin, v.mean(), sc.mean(), int((v > 0.5).sum())))
