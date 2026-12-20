# -*- coding: utf-8 -*-
"""E: composition-corrected residual with three compartments instead of eight lineages.

Compartment scores = mean of z-scored lineage marker scores. The resistance score is
regressed on the compartment scores, and the residual is tested against ICI response.
The eight-lineage version is recomputed in the same script as the reference point.
"""
import json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from scipy import stats

ROOT = r'G:\predict\bladder-ici-response-prediction'
lin = pd.read_csv(ROOT + r'\results\metrics\lineage_marker_scores.csv')
res = pd.read_csv(ROOT + r'\results\metrics\resistance_score_imvigor210.csv')
mas = pd.read_csv(ROOT + r'\data\processed\IMvigor210_master.csv')

df = lin.merge(res, on='patient_id', how='inner').merge(
    mas[['patient_id', 'response']], on='patient_id', how='left')
print('merged', df.shape, 'with response', df['response'].notna().sum())

lin_cols = ['Epithelial', 'Fibroblast_CAF', 'Endothelial', 'Myeloid', 'SPP1_macrophage',
            'T_cell', 'B_plasma', 'Neutrophil']
z = df[lin_cols].apply(lambda s: (s - s.mean()) / s.std(ddof=0))

df['c_epi'] = z['Epithelial']
df['c_stromal'] = z[['Fibroblast_CAF', 'Endothelial']].mean(axis=1)
df['c_immune'] = z[['Myeloid', 'SPP1_macrophage', 'T_cell', 'B_plasma', 'Neutrophil']].mean(axis=1)


def residual(design, name):
    X = np.column_stack([np.ones(len(df))] + [df[c].values for c in design])
    y = df['resistance_score'].values
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    df['resid_' + name] = y - X @ beta
    return beta


residual(['c_epi', 'c_stromal', 'c_immune'], 'comp3')
residual(lin_cols, 'lin8')


def test(col):
    d = df[df['response'].notna()].copy()
    y = d['response'].astype(int).values
    x = d[col].values
    xs = (x - x.mean()) / x.std(ddof=1)
    m = LogisticRegression(max_iter=1000)
    m.fit(xs.reshape(-1, 1), y)
    beta = m.coef_[0][0]
    # Wald p via statsmodels-free computation
    p_pred = m.predict_proba(xs.reshape(-1, 1))[:, 1]
    W = np.sum(p_pred * (1 - p_pred))
    se = 1 / np.sqrt(W)
    p = 2 * (1 - stats.norm.cdf(abs(beta / se)))
    auc = roc_auc_score(y, x)
    return dict(n=int(len(d)), n_resp=int(y.sum()), or_per_sd=float(np.exp(beta)),
                beta=float(beta), se=float(se), p=float(p), auc=float(auc))


out = {'comp3': test('resid_comp3'), 'lin8': test('resid_lin8'),
       'raw_score': test('resistance_score')}
for k, v in out.items():
    print(k, {kk: round(vv, 4) if isinstance(vv, float) else vv for kk, vv in v.items()})

# BH over the 11-program family in IMvigor210, replacing the resistance row
fam = pd.read_csv(ROOT + r'\results\metrics\mechanism_program_vs_response.csv')
fam = fam[fam.cohort == 'IMvigor210'].copy()
for key, col in [('comp3', 'resid_comp3'), ('lin8', 'resid_lin8')]:
    p = fam['p_value'].values.astype(float).copy()
    idx = np.where(fam['program'].values == 'resistance_score')[0][0]
    p[idx] = out[key]['p']
    order = np.argsort(p)
    m = len(p)
    q = np.empty(m)
    prev = 1.0
    for rank_pos in range(m - 1, -1, -1):
        i = order[rank_pos]
        val = min(prev, p[i] * m / (rank_pos + 1))
        q[i] = val
        prev = val
    out[key]['fdr_family11'] = float(q[idx])

json.dump(out, open(ROOT + r'\results\metrics\composition_residual_3compartment.json', 'w'),
          indent=2, ensure_ascii=False)
df[['patient_id', 'resistance_score', 'resid_comp3', 'resid_lin8', 'c_epi', 'c_stromal', 'c_immune']].to_csv(
    ROOT + r'\results\metrics\composition_residual_3compartment.csv', index=False)
print(json.dumps({k: {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items()}
                  for k, v in out.items()}, indent=2, ensure_ascii=False))
