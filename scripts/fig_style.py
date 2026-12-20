"""统一论文配图风格（英文、科研标准）。

用法：在绘图脚本顶部
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import fig_style; fig_style.apply()
此后所有 ax 调用 fig_style.style_ax(ax) 即可获得一致外观。

设计原则（对照用户反馈的三类问题）：
  - 全英文 + DejaVu Sans/Arial，避免中文字体缺失渲染成方框；
  - 统一配色 token，禁止各脚本各写各的颜色；
  - 去右上边框、浅色网格、统一字号与线宽；
  - 面板标签 (A)/(B) 统一锚点与字号，禁止手调。
"""
from __future__ import annotations
import matplotlib
import matplotlib.pyplot as plt

PALETTE = {
    "blue":   "#2B6CB0",   # 主色 / 模型
    "red":    "#C44E52",   # 显著 / zero-filled / 阴性
    "green":  "#55A868",   # real / 阳性 / NRI
    "orange": "#DD6B20",   # 参照
    "purple": "#8172B3",   # IDI 非显著
    "gray":   "#9CA3AF",   # 参考线 / 随机
    "dark":   "#1A202C",   # 文字
}
GRID = "#E2E8F0"
FONTS = ["Arial", "DejaVu Sans"]

# Okabe-Ito 色盲友好定性配色（多分类图优先用此，替代红绿组合）
OKABE_ITO = {
    "blue":   "#0072B2",
    "orange": "#D55E00",
    "green":  "#009E73",
    "pink":   "#CC79A7",
    "yellow": "#F0E442",
    "sky":    "#56B4E9",
    "vermil": "#E69F00",
    "gray":   "#999999",
}

BASE_FS = 11          # 正文刻度
LABEL_FS = 12         # 轴标签
TITLE_FS = 13         # 子图标题
PANEL_FS = 15         # (A)(B) 面板标签
LINEW = 2.2


def apply():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": FONTS,
        "axes.unicode_minus": False,
        "font.size": BASE_FS,
        "axes.labelsize": LABEL_FS,
        "axes.titlesize": TITLE_FS,
        "xtick.labelsize": BASE_FS,
        "ytick.labelsize": BASE_FS,
        "legend.fontsize": BASE_FS,
        "figure.dpi": 300,
        "savefig.dpi": 300,
        # savefig.bbox 保持默认(standard)：输出物理尺寸精确 = figsize，
        # 便于统一所有图的源宽（单图 6.27in，嵌入 docx 1:1 不缩放，字号达标）。
        # 需要紧凑边距的图在 savefig 前调用 fig.tight_layout()。
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.7,
        "grid.alpha": 0.8,
    })


def style_ax(ax, grid_axis: str = "both"):
    """统一去边框 + 网格 + 文字颜色。grid_axis: 'x'|'y'|'both'|'none'。"""
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=PALETTE["dark"])
    if grid_axis == "none":
        ax.grid(False)
    else:
        ax.grid(True, axis=grid_axis, color=GRID, lw=0.7, alpha=0.8)


def panel_label(ax, label: str, x: float = -0.10, y: float = 1.03):
    """在子图左上角放 (A)/(B) 粗体面板标签。统一锚点。"""
    ax.text(x, y, f"({label})", transform=ax.transAxes,
            fontsize=PANEL_FS, fontweight="bold", va="bottom", ha="left",
            color=PALETTE["dark"])


def save(fig, path):
    # standard bbox 下需手动紧凑布局，避免轴标签被裁；同时固定输出尺寸=figsize
    try:
        fig.tight_layout()
    except Exception:
        pass
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    print("saved:", path)
