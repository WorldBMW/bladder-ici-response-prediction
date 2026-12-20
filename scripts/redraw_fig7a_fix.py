"""重画图7A单细胞组成，用 n 列真实计数（修 crosstab 丢计数的 bug），
并打印逐样本计数表与 ST5 核对。"""
from __future__ import annotations
import warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sys
sys.path.insert(0, str(Path(__file__).parent))
import fig_style as fs
fs.apply()
OI = fs.OKABE_ITO

ROOT = Path(r"g:\predict\bladder-ici-response-prediction")
M = ROOT / "outputs" / "metrics"; OUT = ROOT / "outputs" / "figures"
df = pd.read_csv(M / "scrna_celltype_composition.csv")
order_samples = ["BC1","BC2","BC3","BC4","BC5","BC6","BC7","BCN"]
cts = ["Epithelial_tumor","Neutrophil","SPP1_macrophage","Macrophage","T_cell","Plasma","Smooth_muscle"]
ct_nm = {"Epithelial_tumor":"Tumor epithelial","Neutrophil":"Neutrophil",
         "SPP1_macrophage":"SPP1+ macrophage","Macrophage":"Macrophage",
         "T_cell":"T cell","Plasma":"Plasma cell","Smooth_muscle":"Smooth muscle"}
pal = [OI["sky"],OI["orange"],OI["blue"],OI["green"],OI["pink"],OI["vermil"],OI["gray"]]
mat = df.pivot_table(index="sample",columns="cell_type",values="n",fill_value=0,aggfunc="sum")\
        .reindex(index=order_samples,columns=cts,fill_value=0)
# 核对打印
print("=== per-sample counts (verify vs ST5) ===")
print(mat.to_string())
print("Totals:", mat.sum(axis=1).to_dict())
frac = mat.div(mat.sum(axis=1),axis=0)
fig, ax = plt.subplots(figsize=(7.6,3.6))
x = np.arange(len(order_samples)); bottom = np.zeros(len(order_samples))
for j,ct in enumerate(cts):
    vals = frac[ct].values
    ax.bar(x, vals, bottom=bottom, color=pal[j], edgecolor="white", lw=0.4, label=ct_nm[ct])
    bottom += vals
ax.set_xticks(x); ax.set_xticklabels(order_samples, fontsize=10)
ax.set_ylabel("Cell-type fraction"); ax.set_ylim(0,1.0)
ax.legend(fontsize=8, frameon=False, bbox_to_anchor=(1.01,1), loc="upper left")
fs.style_ax(ax,"y")
fig.tight_layout()
fig.savefig(OUT/"scrna_composition.png", dpi=300, bbox_inches="tight", facecolor="white")
print("saved scrna_composition.png (TRUE counts)")
