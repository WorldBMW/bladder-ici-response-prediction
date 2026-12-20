# -*- coding: utf-8 -*-
"""补充图 S2 新版：两列分组清单（左：通路 11 + 生物标志 7；右：临床 21），180 mm 宽 300 dpi。"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["pdf.fonttype"] = 42

CSV = r"G:\predict\bladder-ici-response-prediction\results\metrics\external_feature_coverage_gap.csv"
OUT = r"G:\predict\bladder-ici-response-prediction\results\figures\external_feature_coverage_v2.png"

BIO = {"tmb", "neoantigen", "pdl1_ic", "pdl1_tc",
       "immune_phenotype_desert", "immune_phenotype_excluded", "immune_phenotype_inflamed"}
PATH = {"immune_effector", "apm", "checkpoint", "myeloid", "fibroblast_caf", "endothelial",
        "immune_exclusion", "tcell_inflamed", "proliferation", "resistance_score", "response_score"}

df = pd.read_csv(CSV)
df["grp"] = df["feature"].apply(lambda f: "PATH" if f in PATH else ("BIO" if f in BIO else "CLIN"))
P = df[df["grp"] == "PATH"].reset_index(drop=True)
B = df[df["grp"] == "BIO"].reset_index(drop=True)
C = df[df["grp"] == "CLIN"].reset_index(drop=True)

BLUE, ORANGE = "#2C6FA8", "#C4511F"
W, H = 7.09, 5.42
fig = plt.figure(figsize=(W, H), dpi=300)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

STEP = 0.0395
LX, LW = 0.020, 0.450
RX, RW = 0.530, 0.450


def header(x, w, title, k, n, y):
    ax.text(x, y, title, fontsize=7.2, fontweight="bold", color="#1A1A1A",
            ha="left", va="center")
    ax.text(x + w, y, f"{k}/{n}", fontsize=7.0, fontweight="bold",
            color=BLUE if k == n else ORANGE, ha="right", va="center")
    ax.plot([x, x + w], [y - 0.024, y - 0.024], color="#9A9A9A", lw=0.7)


def rows(d, x, y0, fs=5.6):
    for i, r in d.iterrows():
        y = y0 - i * STEP
        ok = bool(r["in_gse176307"])
        ax.add_patch(Rectangle((x, y - 0.0105), 0.0135, 0.020, fc=BLUE if ok else ORANGE, ec="none"))
        ax.text(x + 0.022, y, str(r["feature"]), fontsize=fs,
                color="#262626" if ok else "#5A5A5A", ha="left", va="center")


# 左列：通路 + 生物标志
header(LX, LW, "Pathway programmes", int(P["in_gse176307"].sum()), len(P), 0.962)
rows(P, LX, 0.895, fs=5.7)
header(LX, LW, "Biomarkers", int(B["in_gse176307"].sum()), len(B), 0.462)
rows(B, LX, 0.395, fs=5.7)

# 右列：临床
header(RX, RW, "Clinical variables", int(C["in_gse176307"].sum()), len(C), 0.962)
rows(C, RX, 0.895, fs=5.4)

ax.plot([0.505, 0.505], [0.105, 0.905], color="#DDDDDD", lw=0.6, ls=(0, (4, 3)))

# 底部总览
ax.add_patch(FancyBboxPatch((0.020, 0.018), 0.960, 0.062,
                            boxstyle="round,pad=0.0,rounding_size=0.012",
                            fc="#F4F4F4", ec="#C8C8C8", lw=0.7))
ax.add_patch(Rectangle((0.036, 0.039), 0.0135, 0.020, fc=BLUE, ec="none"))
ax.text(0.058, 0.049, "available in GSE176307", fontsize=5.6, va="center", color="#262626")
ax.add_patch(Rectangle((0.300, 0.039), 0.0135, 0.020, fc=ORANGE, ec="none"))
ax.text(0.322, 0.049, "absent → zero-filled", fontsize=5.6, va="center", color="#262626")
ax.text(0.962, 0.049, "13 of 39 features available  (11 pathway + TMB + ECOG; 26 zero-filled)",
        fontsize=5.9, fontweight="bold", color="#1A1A1A", ha="right", va="center")

fig.savefig(OUT, dpi=300, facecolor="white")
print("saved", OUT)
