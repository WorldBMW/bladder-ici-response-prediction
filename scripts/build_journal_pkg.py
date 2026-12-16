"""构建 papers/Frontiers_in_Oncology/ 期刊投稿包。
- 从 manuscript_zh.md 提取实际引用的 21 张图
- 复制稿件、图、补充表、自查报告
- 生成独立 Figure_Legends 清单（Frontiers 要求单独提交）
"""
import re, os, shutil, json
from pathlib import Path

ROOT = Path(r"g:\predict\bladder-ici-response-prediction")
MD = ROOT / "papers" / "manuscript_zh.md"
J = ROOT / "papers" / "Frontiers_in_Oncology"
(J / "Figures").mkdir(parents=True, exist_ok=True)
(J / "Supplementary").mkdir(parents=True, exist_ok=True)
(J / "Source_Data").mkdir(parents=True, exist_ok=True)

text = MD.read_text(encoding="utf-8")

# 1) 提取引用的图：![caption](path)
figs = re.findall(r"!\[(.*?)\]\((.*?)\)", text)
print(f"稿件引用图片: {len(figs)} 张")
copied = []
missing = []
for cap, rel in figs:
    src = ROOT / rel
    if not src.exists():
        missing.append(rel); continue
    dst = J / "Figures" / src.name
    shutil.copy2(src, dst)
    copied.append((cap, dst.name))
print(f"  复制成功 {len(copied)}, 缺失 {len(missing)}")
if missing:
    print("  缺失:", missing)

# 2) 复制稿件与自查报告
for f in ["manuscript_zh.docx", "manuscript_zh.md", "Peer_Review_Self_Audit_Report.md"]:
    shutil.copy2(ROOT / "papers" / f, J / f)

# 3) 复制补充表
sup = ROOT / "papers" / "supplementary" / "Supplementary_Table_S1_gene_sets.csv"
if sup.exists():
    shutil.copy2(sup, J / "Supplementary" / sup.name)

# 4) 复制支撑表格数据的 metrics（按表号对应），方便审稿人核验
table_metrics = {
    "Table1": ["cohort_manifest.csv", "cohort_summary.csv"],
    "Table2": ["feature_ablation_oof.csv"],
    "Table3": ["external_validation_combat_comparison.csv", "external_attribution_auc_comparison.csv"],
    "Table4": ["trace_model_survival_comparison.csv", "tcga_clinical_increment.json"],
    "Table5": ["cross_modal_correlation.csv", "cross_modal_group_diff.csv"],
    "Table6": ["scrna_enrichment_nulltest.csv"],
    "Table7": ["spatial_barrier_specificity_nulltest.csv", "spatial_barrier_immune_summary.json"],
    "Table8": ["subgroup_all_extended.csv"],
    "Table9": ["feature_importance_shap.csv"],
}
for tbl, files in table_metrics.items():
    for fn in files:
        src = ROOT / "papers" / "metrics" / fn
        if src.exists():
            shutil.copy2(src, J / "Source_Data" / f"{tbl}_{fn}")

# 5) 生成 Figure_Legends.md（从稿件 caption 提取 + 图1的详细图注）
# 找图1的详细图注段落（紧跟图1的加粗图注段）
fig1_detail = ""
lines = text.split("\n")
for i, ln in enumerate(lines):
    if ln.startswith("![图 1"):
        # 下一段非空且以 **图 1 开头
        for j in range(i+1, min(i+4, len(lines))):
            if lines[j].strip().startswith("**图 1."):
                fig1_detail = lines[j].strip().strip("*")
                break
        break

def _clean_bold(t):
    """清理行内 ** 加粗标记，保留纯文本。"""
    return t.replace("**", "")

legend_lines = ["# Figure Legends（Frontiers in Oncology 独立提交版）", "",
                "> 以下为稿件全部 21 张图的独立图例说明。正式投稿时，此文件单独上传或粘贴至稿件末尾的 Figure Legends 章节。", "",
                "---", ""]
for idx, (cap, fname) in enumerate(copied, 1):
    body = cap[len(f"图 {idx}."):] if cap.startswith(f"图 {idx}.") else cap
    if idx == 1 and fig1_detail:
        body = _clean_bold(fig1_detail)
        # 详细图注本身已带"图 1."前缀，去掉避免重复
        body = re.sub(r"^图\s*1[\.\．]\s*", "", body)
    legend_lines.append(f"**图 {idx}.** {body}")
    legend_lines.append("")
(J / "Figure_Legends.md").write_text("\n".join(legend_lines), encoding="utf-8")

# 6) 生成 README 说明投稿包内容
readme = f"""# Frontiers in Oncology 投稿包

本文件夹为投向 **Frontiers in Oncology**（CAS 2025 医学 3 区 / 肿瘤学 3 区，SCIE 收录）的完整投稿文件包。

## 文件清单

| 文件 / 文件夹 | 用途 |
|---|---|
| `manuscript_zh.docx` | 中文稿（含 21 张图 + 9 个表格，300 DPI，表格样式合规）— 待翻译为英文正式投稿 |
| `manuscript_zh.md` | 中文稿 Markdown 源 |
| `Figure_Legends.md` | 21 张图的独立图例说明（Frontiers 要求单独提交/置于文末） |
| `Peer_Review_Self_Audit_Report.md` | 投稿前同行评审式自查报告（含已修复问题清单） |
| `Figures/` | 稿件引用的全部 {len(copied)} 张图（PNG，300 DPI） |
| `Supplementary/` | 补充表 S1（通路与细胞标志物基因集） |
| `Source_Data/` | 支撑正文表 1–表 9 的原始指标数据（供审稿核验） |

## 待办（投稿前）

1. **英文翻译**：manuscript_zh → 英文正式稿（Frontiers 仅接受英文）
2. **M1**：方法 2.12 补充真实 GitHub 仓库链接 + Zenodo DOI
3. **M4**：确认参考文献 [20]（Campanella/TRACE preprint）是否已正式发表
4. 提交时将 Figure_Legends 内容并入稿件末尾 Figure Legends 章节
"""
(J / "README.md").write_text(readme, encoding="utf-8")

print("\n=== 投稿包结构 ===")
for p in sorted(J.rglob("*")):
    rel = p.relative_to(J)
    if p.is_file():
        print(f"  {rel}  ({p.stat().st_size//1024} KB)")
print(f"\n总计文件: {sum(1 for _ in J.rglob('*') if _.is_file())}")
