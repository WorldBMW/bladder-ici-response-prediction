"""重绘图1 v2：修复子卡片文字重叠，子卡片按行数自适应高度、垂直均布，无 card lines。"""
import warnings; warnings.filterwarnings("ignore")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import _fontsetup  # 运行时注册中文字体，避免缓存导致方框
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False

OUT = "outputs/figures/workflow_overview.png"
PAL = {"A":("#2b6cb0","#ebf4fb"),"B":("#2f855a","#e6f4ec"),
       "C":("#dd6b20","#fdf1e6"),"D":("#805ad5","#f0eaff")}
INK = "#1a202c"

fig, ax = plt.subplots(figsize=(16.5, 9.4))
ax.set_xlim(0, 16.5); ax.set_ylim(0, 9.4); ax.axis("off")

def panel(x, y, w, h, title, color, tag):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                 linewidth=1.1, edgecolor=color, facecolor="#fbfcfd", zorder=2))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.58), w, 0.58, boxstyle="round,pad=0.0,rounding_size=0.12",
                 linewidth=0, facecolor=color, zorder=3))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.58), w, 0.30, boxstyle="square,pad=0.0",
                 linewidth=0, facecolor=color, zorder=3))
    ax.text(x + w - 0.18, y + h - 0.29, tag, ha="right", va="center", fontsize=13,
            fontweight="bold", color="white", zorder=4)
    ax.text(x + 0.22, y + h - 0.29, title, ha="left", va="center", fontsize=11.5,
            fontweight="bold", color="white", zorder=4)

def subcard_h(nlines):
    return 0.30 + nlines * 0.30 + 0.22  # 标题栏 + 行 + 内边距

def subcard(x, y, w, h, title, color, lines, fs=7.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                 linewidth=0.8, edgecolor="#cbd5e0", facecolor="white", zorder=3))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.28), w, 0.28, boxstyle="round,pad=0.0,rounding_size=0.08",
                 linewidth=0, facecolor=color, zorder=4))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.28), w, 0.14, boxstyle="square,pad=0.0",
                 linewidth=0, facecolor=color, zorder=4))
    ax.text(x + w/2, y + h - 0.14, title, ha="center", va="center", fontsize=fs + 0.6,
            fontweight="bold", color="white", zorder=5)
    yy = y + h - 0.40
    for t in lines:
        ax.text(x + 0.13, yy, t, ha="left", va="top", fontsize=fs, color=INK, zorder=5)
        yy -= 0.30

def place_subcards(x, y0, y1, w, color, items, fs=7.6):
    """items=[(title,lines)]；从上到下在 [y0,y1] 内垂直均布。"""
    hs = [subcard_h(len(l)) for _, l in items]
    total = sum(hs)
    gap = (y1 - y0 - total) / (len(items) + 1) if len(items) > 1 else 0
    yy = y1  # 从顶往下
    for (title, lines), h in zip(items, hs):
        yy -= h
        subcard(x, yy, w, h, title, color, lines, fs=fs)
        yy -= gap

def arrow(x1, y1, x2, y2, color="#4a5568"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=16,
                 color=color, lw=2.0, zorder=1))

# ===== 顶部研究目标 =====
ax.add_patch(FancyBboxPatch((0.3, 8.35), 15.9, 0.85, boxstyle="round,pad=0.02,rounding_size=0.12",
             linewidth=1.2, edgecolor="#2d3748", facecolor="#1a365d", zorder=2))
ax.text(8.25, 8.92, "研究目标：整合临床·生物标志物·转录组耐药程序·H&E 形态学，构建膀胱癌 ICI 应答多模态预测框架",
        ha="center", va="center", fontsize=12.5, fontweight="bold", color="white", zorder=3)
ax.text(8.25, 8.58, "单细胞与空间转录组刻画耐药相关细胞来源  |  量化外部队列数据缺失所致的泛化偏差",
        ha="center", va="center", fontsize=9.5, color="#bee3f8", zorder=3)

# ===== 四列面板 =====
CW = 3.55; GAP = 0.28; X0 = 0.35; YB = 2.35; YT = 7.95; H = YT - YB
xs = [X0 + i*(CW+GAP) for i in range(4)]
TOP = YT - 0.58  # 内容区上沿

# A
panel(xs[0], YB, CW, H, "A. 数据队列", PAL["A"][0], "A")
place_subcards(xs[0]+0.18, YB+0.12, TOP-0.10, CW-0.36, PAL["A"][0], [
    ("应答建模与验证", ["训练  IMvigor210  n=298（应答 22.8%）",
                       "外部  GSE176307 n=87 / GSE328930 n=63",
                       "跨癌种  GSE78220（黑色素瘤） n=27"]),
    ("生存终点", ["UC_GENOME  n=153（ICI 治疗）",
                  "TCGA-BLCA  n=408（非 ICI 参考）",
                  "GSE32894  n=224"]),
    ("机制与影像", ["单细胞  GSE135337（42,823 细胞）",
                  "空间  GSE171351（4,086 spots）",
                  "H&E  TRACE（TCGA-BLCA 嵌入）"]),
], fs=7.4)

# B
panel(xs[1], YB, CW, H, "B. 多模态特征与建模", PAL["B"][0], "B")
place_subcards(xs[1]+0.18, YB+0.12, TOP-0.10, CW-0.36, PAL["B"][0], [
    ("特征构建", ["转录组  ssGSEA 通路程序 ×11",
                  "临床 ×21  +  生物标志物 ×7",
                  "H&E  TRACE 嵌入集成 → PCA 25",
                  "→ full_model 39 维"]),
    ("建模与验证", ["患者级嵌套 5×5 交叉验证",
                  "（防同一患者样本泄漏折间）",
                  "LightGBM + class_weight=balanced",
                  "Bootstrap 1000 × 95% CI"]),
    ("评估与解释", ["概率校准 / Brier / HL / DCA",
                  "特征消融（4 块对比）",
                  "SHAP 特征重要性归因"]),
], fs=7.4)

# C
panel(xs[2], YB, CW, H, "C. 验证与归因", PAL["C"][0], "C")
place_subcards(xs[2]+0.18, YB+0.12, TOP-0.10, CW-0.36, PAL["C"][0], [
    ("外部验证归因", ["full 直接预测（26 列 0 填充）",
                     "   GSE176307 AUC = 0.462",
                     "common-feature（无 0 填充）",
                     "   AUC = 0.741（0.612–0.857）✓",
                     "+ pyComBat 校正 → 0.622"]),
    ("形态学临床增量", ["基线 C-index = 0.658",
                     "+ 形态学 → 0.736（Δ +0.078）",
                     "LRT  p < 0.05",
                     "单变量最高 C-index = 0.611"]),
    ("亚组与跨模态", ["免疫表型 / TMB / BCG / 性别 分层",
                     "me_01 ↔ 耐药分  ρ=0.248**"]),
], fs=7.4)

# D
panel(xs[3], YB, CW, H, "D. 机制层面：细胞来源定位", PAL["D"][0], "D")
place_subcards(xs[3]+0.18, YB+0.12, TOP-0.10, CW-0.36, PAL["D"][0], [
    ("单细胞  40,346 细胞", ["质控 + Scrublet 去双细胞 + Leiden",
                            "500 次置换 + 表达匹配阴性对照",
                            "耐药/屏障程序 → 髓系/基质特异",
                            "  髓系→巨噬 fold 13.5；→SPP1+巨噬 4.33",
                            "  fibroblast_caf→SPP1+巨噬 fold 7.24",
                            "肿瘤上皮 fold 0.033 (p=1.000) 阴性 ✓"]),
    ("空间  4,086 spots", ["切片内随机置换（保空间结构）",
                           "tcell_inflamed 在 barrier-high 富集",
                           "  Δ=+0.349, p=0.017（非循环）",
                           "屏障-免疫 spot 相关  ρ=0.220"]),
    ("阴性对照设计", ["通路富集均设表达匹配零分布",
                     "未解析出独立 CAF/内皮簇，见局限"]),
], fs=7.4)

# 面板间主箭头
for i in range(3):
    arrow(xs[i] + CW, (YB+YT)/2, xs[i+1], (YB+YT)/2)

# ===== 底部核心结论 =====
ax.add_patch(FancyBboxPatch((0.3, 0.25), 15.9, 1.85, boxstyle="round,pad=0.02,rounding_size=0.12",
             linewidth=1.2, edgecolor="#2d3748", facecolor="#f7fafc", zorder=2))
ax.text(8.25, 1.90, "核心结论  Key Findings", ha="center", va="center", fontsize=12,
        fontweight="bold", color="#1a365d", zorder=3)
keys = [
    ("0.755", "训练 OOF AUC\n（CI 0.686–0.817）", PAL["A"][0]),
    ("0.741", "共有特征外部 AUC\n（转录组信号泛化潜力）", PAL["C"][0]),
    ("+0.078", "形态学 C-index 增量\n（LRT p<0.05）", PAL["B"][0]),
    ("细胞来源", "耐药/屏障程序定位于髓系/基质，\n肿瘤上皮阴性 (fold 0.033)", PAL["D"][0]),
]
kw = 3.6; kx0 = 0.75
for i, (big, txt, col) in enumerate(keys):
    cx = kx0 + i*(kw+0.35)
    ax.add_patch(FancyBboxPatch((cx, 0.42), kw, 1.20, boxstyle="round,pad=0.02,rounding_size=0.10",
                 linewidth=0.9, edgecolor=col, facecolor="white", zorder=3))
    ax.text(cx + 0.14, 1.05, big, ha="left", va="center", fontsize=20, fontweight="bold", color=col, zorder=4)
    ax.text(cx + 0.14, 0.55, txt, ha="left", va="center", fontsize=8.3, color=INK, zorder=4)

fig.savefig(OUT, dpi=300, bbox_inches="tight", facecolor="white")
plt.close(fig)
print("saved:", OUT)
