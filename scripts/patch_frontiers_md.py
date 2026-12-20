# -*- coding: utf-8 -*-
"""按 Frontiers in Oncology 规范重排 manuscript_zh_revised_v2.md
- 摘要压缩（结构化 4 段、≤350 英文词目标）
- 关键词改逗号分隔
- 题名页补字数与图表数
- 参考文献改 author–year 并字母序
- 正文数字引用改 author–year
- 补充材料编号 SF/ST → S（Supplementary Figure/Table）
- 声明节顺序按 Frontiers 并补生成式 AI 声明
- 表题与正文去除内部文件路径
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import frontiers_rules as R  # noqa: E402

MD = Path(r"G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md")
bak = MD.with_suffix(".md.bak_frontiers")
if not bak.exists():
    shutil.copyfile(MD, bak)

text = MD.read_text(encoding="utf-8")
lines = text.splitlines()

# ---- 1. 题名页字数与图表声明 ----
rt = "**Running title:** Bladder ICI response prediction"
i_rt = lines.index(rt)
if any("字数与图表" in x for x in lines):
    raise AssertionError("字数行已存在")
lines.insert(i_rt + 1, "")
lines.insert(i_rt + 2, R.WORDCOUNT_LINE)

# ---- 2. 摘要 4 段 ----
label_map = {"**背景：**": "背景", "**方法：**": "方法", "**结果：**": "结果", "**结论：**": "结论"}
for i, ln in enumerate(lines):
    for lab, key in label_map.items():
        if ln.startswith(lab):
            lines[i] = f"{lab} {R.NEW_ABSTRACT[key]}"
            break

# ---- 3. 关键词 ----
kw_idx = [i for i, ln in enumerate(lines) if ln.startswith("**关键词：**")]
assert len(kw_idx) == 1, kw_idx
lines[kw_idx[0]] = f"**关键词：** {R.NEW_KEYWORDS}"

# ---- 4. 参考文献重排 ----
ref_i = lines.index("## 参考文献")
# 收集参考文献节内的 "N. ..." 条目（允许空行）
entries = []
j = ref_i + 1
while j < len(lines) and not lines[j].startswith("## "):
    m = re.match(r"^(\d{1,2})\.\s", lines[j])
    if m:
        entries.append((int(m.group(1)), j))
    j += 1
assert len(entries) == 35, f"参考文献条数 {len(entries)}"
assert [e[0] for e in entries] == list(range(1, 36)), [e[0] for e in entries]
start, end = entries[0][1], entries[-1][1] + 1
new_block = [R.REF_ENTRIES[n] for n in R.REF_ORDER]
assert len(new_block) == 35 and all(new_block)
lines[start:end] = new_block

# ---- 5. 逐行：SF/ST→S、路径清理、数字引用→author–year ----
sub_hits = {old: 0 for old, _ in R.TEXT_SUBS}
for i, ln in enumerate(lines):
    if start <= i < start + 35:  # 参考文献块不做引用替换
        continue
    s = R.sft_sub(ln)
    for old, new in R.TEXT_SUBS:
        if old in s:
            sub_hits[old] += s.count(old)
            s = s.replace(old, new)
    s = R.cite_sub(s)
    lines[i] = s

missing = [k for k, v in sub_hits.items() if v == 0]
if missing:
    raise AssertionError("以下替换未命中：\n" + "\n".join(missing[:5]))

# ---- 6. 声明节顺序 + 生成式 AI 声明 ----
st = lines.index("## 声明（Statements）")
sec_start = st + 1
sec_end = lines.index("---", sec_start)
block = [ln for ln in lines[sec_start:sec_end] if ln.strip()]
def key_of(line):
    for k in ("伦理声明", "作者贡献", "资助（", "致谢", "利益冲突", "数据可得性", "补充材料（"):
        if line.startswith(f"**{k}") or line.startswith(k):
            return k
    return None
paras = {}
for ln in block:
    k = key_of(ln)
    assert k, ln[:40]
    paras[k] = ln
assert len(paras) == 7, paras.keys()
order = ["伦理声明", "作者贡献", "资助（", "致谢", "利益冲突", "生成式 AI 声明", "数据可得性", "补充材料（"]
ordered = []
for k in order:
    if k == "生成式 AI 声明":
        ordered.append(f"**{R.GENAI_PARA}")
    else:
        ordered.append(paras[k])
lines[sec_start:sec_end] = [x for p in ordered for x in (p, "")]

out = "\n".join(lines) + "\n"
MD.write_text(out, encoding="utf-8")

# ---- 7. 自检输出 ----
han = re.compile(r"[\u4e00-\u9fff]")
abs_block = out[out.index("## 摘要"): out.index("---", out.index("## 摘要"))]
body = out[out.index("## 1. 引言"): out.index("## 声明")]
print(
    {
        "abstract_han": len(han.findall(abs_block)),
        "abstract_est_en": round(len(han.findall(abs_block)) * 0.6),
        "body_han": len(han.findall(body)),
        "left_SF_ST": len(re.findall(r"SF\d|ST\d", out)),
        "left_bracket_cite": len([m for m in re.findall(r"\[(\d[\d,，\-–]*)\]", out) if all(1 <= int(x) <= 35 for x in re.split(r"[,，\-–]", m) if x.isdigit())]),
        "file": str(MD),
    }
)
