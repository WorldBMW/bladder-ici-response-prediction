# -*- coding: utf-8 -*-
"""用两个单细胞队列的实测样本组成，锚定 v2 的组成坐标分布（p 与 stromal_share），
并检查 IMvigor210 反卷积结果的可用性（塌缩比例）。"""
from pathlib import Path
import sys
import h5py
import numpy as np
import pandas as pd

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
sys.path.insert(0, str(ROOT / 'scripts'))
from run_factorial_composition import cat_codes  # noqa: E402

rows = []
# GSE169379：25 例患者
p1 = ROOT / 'data/raw/GSE169379/GSE169379_MIBC_snSeq.h5ad'
with h5py.File(p1, 'r') as f:
    ct, ct_names = cat_codes(f, 'celltype')
    pat, _ = cat_codes(f, 'Patient')
for pid in np.unique(pat):
    m = pat == pid
    vc = pd.Series(ct_names)[ct[m]].value_counts()
    epi = vc.get('Epithelial', 0)
    stro = vc.get('Fibroblast', 0) + vc.get('Endothelial', 0)
    imm = vc.get('Myeloid', 0) + vc.get('Lymphocyte', 0)
    tot = epi + stro + imm
    rows.append(dict(cohort='GSE169379', sample=str(pid), n=int(m.sum()), epi=epi, stroma=stro,
                     immune=imm, p=epi / tot, stromal_share=stro / (stro + imm) if stro + imm else np.nan))

# GSE135337：8 个样本
p2 = ROOT / 'data/processed/scrna_gse135337_reannotated.h5ad'
with h5py.File(p2, 'r') as f:
    ct2, ct2_names = cat_codes(f, 'cell_type')
    samp, _ = cat_codes(f, 'sample')
for sid in np.unique(samp):
    m = samp == sid
    vc = pd.Series(ct2_names)[ct2[m]].value_counts()
    epi = vc.get('Epithelial_tumor', 0)
    stro = vc.get('Smooth_muscle', 0)
    imm = vc.sum() - epi - stro
    tot = epi + stro + imm
    rows.append(dict(cohort='GSE135337', sample=str(sid), n=int(m.sum()), epi=epi, stroma=stro,
                     immune=imm, p=epi / tot, stromal_share=stro / (stro + imm) if stro + imm else np.nan))

d = pd.DataFrame(rows)
d.to_csv(ROOT / 'results/metrics/scrna_sample_composition.csv', index=False, encoding='utf-8-sig')
print(d.round(3).to_string(index=False))
print('\n各队列 p / stromal_share 分位：')
for coh, g in d.groupby('cohort'):
    print(coh, 'p', g.p.quantile([0, .25, .5, .75, 1]).round(3).tolist(),
          'stromal_share', g.stromal_share.quantile([0, .25, .5, .75, 1]).round(3).tolist())

fr = pd.read_csv(ROOT / 'results/metrics/deconv_v2c_fractions.csv')
collapsed = ((fr['Fibroblast_CAF_frac'] > 0.95) | (fr['rel_residual'] > 0.5)).mean()
print(f'\nIMvigor210 反卷积塌缩/低拟合比例：{collapsed:.1%} (n={len(fr)})')
