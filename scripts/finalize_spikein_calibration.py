# -*- coding: utf-8 -*-
"""定稿：保序（isotonic）重校准作为最终估计器，写出可用于后续分析的组成估计表。"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
rec = pd.read_csv(ROOT / 'results/metrics/spikein_v3_recovery.csv')
N_TUNE = int((rec.set == 'tune').sum())

raw = pd.DataFrame({
    'epithelial': rec['est_Epithelial'],
    'stromal': rec['est_Fibroblast'] + rec['est_Endothelial'],
    'immune': rec['est_Myeloid'] + rec['est_Lymphocyte']})
raw = raw.div(raw.sum(axis=1), axis=0)
true = pd.DataFrame({'epithelial': rec.true_epithelial, 'stromal': rec.true_stromal,
                     'immune': rec.true_immune})

out = pd.DataFrame({'set': rec.set})
for name in ('epithelial', 'stromal', 'immune'):
    x, y = raw[name].values, true[name].values
    iso = IsotonicRegression(y_min=0, y_max=1, increasing=True, out_of_bounds='clip')
    iso.fit(x[:N_TUNE], y[:N_TUNE])
    pred = iso.predict(x)
    out[f'true_{name}'] = y
    out[f'est_{name}'] = pred
    out[f'raw_{name}'] = x

out['true_stromal_share'] = out.true_stromal / (out.true_stromal + out.true_immune)
out['est_stromal_share'] = out.est_stromal / (out.est_stromal + out.est_immune)
out.to_csv(ROOT / 'results/metrics/spikein_v3_recovery_isotonic.csv', index=False,
           encoding='utf-8-sig')

te = out[out.set == 'test']
metrics = {}
for name in ('epithelial', 'stromal', 'immune', 'stromal_share'):
    t, e = te[f'true_{name}'].values, te[f'est_{name}'].values
    metrics[name] = dict(r=round(float(np.corrcoef(t, e)[0, 1]), 4),
                         rmse=round(float(np.sqrt(np.mean((t - e) ** 2))), 4),
                         bias=round(float(np.mean(e - t)), 4),
                         p95_abs_err=round(float(np.percentile(np.abs(e - t), 95)), 4))
metrics['resolution_floor_epithelial'] = round(float(np.min(te['est_epithelial'])), 4)
summary = dict(estimator='400 特异基因签名 + NNLS + 保序重校准',
               K=400, tune_n=N_TUNE, test_n=int(len(te)),
               criteria='三区室 r>=0.85 且 RMSE<=0.08',
               test_metrics=metrics,
               pass_overall=bool(all(metrics[n]['rmse'] <= 0.08 and metrics[n]['r'] >= 0.85
                                     for n in ('epithelial', 'stromal', 'immune'))))
(ROOT / 'results/metrics/spikein_final_calibration.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=2))
