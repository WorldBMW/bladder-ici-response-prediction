# -*- coding: utf-8 -*-
"""重校准方式比较：线性 vs 保序（isotonic），重点看低占比端是否还有地板效应。"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
rec = pd.read_csv(ROOT / 'results/metrics/spikein_v3_recovery.csv')
N_TUNE = int((rec.set == 'tune').sum())

# 原始 5 区室 NNLS -> 三区室（未重校准）
raw = pd.DataFrame({
    'epithelial': rec['est_Epithelial'],
    'stromal': rec['est_Fibroblast'] + rec['est_Endothelial'],
    'immune': rec['est_Myeloid'] + rec['est_Lymphocyte']})
raw = raw.div(raw.sum(axis=1), axis=0)
true = pd.DataFrame({
    'epithelial': rec.true_epithelial, 'stromal': rec.true_stromal, 'immune': rec.true_immune})

out = {}
tune = slice(0, N_TUNE)
test = slice(N_TUNE, None)
for name in ('epithelial', 'stromal', 'immune'):
    x, y = raw[name].values, true[name].values
    # 线性
    s, i = np.polyfit(x[tune], y[tune], 1)
    lin = np.clip(s * x + i, 0, None)
    # 保序
    iso = IsotonicRegression(y_min=0, y_max=1, increasing=True, out_of_bounds='clip')
    iso.fit(x[tune], y[tune])
    iso_p = iso.predict(x)
    for tag, pred in (('linear', lin), ('isotonic', iso_p)):
        t, e = y[test], pred[test]
        out.setdefault(tag, {})[name] = dict(
            r=round(float(np.corrcoef(t, e)[0, 1]), 4),
            rmse=round(float(np.sqrt(np.mean((t - e) ** 2))), 4),
            bias=round(float(np.mean(e - t)), 4),
            low_frac_rmse=round(float(np.sqrt(np.mean((t[t < 0.15] - e[t < 0.15]) ** 2))), 4),
            low_frac_bias=round(float(np.mean(e[t < 0.15] - t[t < 0.15])), 4),
            min_pred=round(float(np.min(pred[test])), 4))

print(pd.DataFrame({(m, c): [out[m][c]['rmse'], out[m][c]['low_frac_rmse'],
                             out[m][c]['low_frac_bias'], out[m][c]['min_pred']]
                    for m in out for c in out[m]},
                   index=['RMSE', 'RMSE(真值<0.15)', '偏差(真值<0.15)', '最小预测值']).to_string())
(ROOT / 'results/metrics/spikein_v3_recalibration_compare.json').write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
