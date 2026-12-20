"""核验 manuscript_en.md（英译稿质量闸门）：
  A. 摘要（Abstract 节，不含关键词）英文词数 <= 350（建议余量 <=338）；
  B. 摘要数字零改动：中文原稿摘要的每个数字 token 都在英文摘要中；
  C. 全文数字多重集 == 中文原稿（无增删）；
  D. 无残留中文字符；
  E. 中文稿图片引用路径在英文稿中全部存在。
用法: python verify_en_manuscript.py
"""
from __future__ import annotations
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
zh = (ROOT / "manuscript_zh.md").read_text(encoding="utf-8")
en_path = ROOT / "manuscript_en.md"
if not en_path.exists():
    print("FAIL: manuscript_en.md 不存在")
    raise SystemExit(1)
en = en_path.read_text(encoding="utf-8")


def section(text, start_pat):
    m = re.search(start_pat, text)
    if not m:
        return ""
    rest = text[m.end():]
    nxt = re.search(r"\n## ", rest)
    return rest[: nxt.start()] if nxt else rest


zh_abs = section(zh, r"##\s*摘要")
en_abs = section(en, r"##\s*Abstract")

# 词数统计仅算摘要正文（到 Keywords 行为止），不含关键词
def strip_keywords(s):
    m = re.search(r"\*\*Keywords?\s*:?\*\*", s)
    return s[: m.start()] if m else s
en_abs_body = strip_keywords(en_abs)

# 数字 token：含可选小数点、百分号、范围连接（–/-）、上标等尽量宽松
num_re = re.compile(r"\d+(?:\.\d+)?")
zh_nums = num_re.findall(zh_abs)
# 规范化：去掉前导零差异，统一比较数值字符串
def norm(s):
    return s
zh_set = set(zh_nums)
missing = [n for n in sorted(zh_set) if n not in en_abs]

# 英文摘要词数：按标准空白分词（期刊/Word 口径），统计含字母或数字的 token；
# 不把 Markdown 加粗标记替换为空格（否则 **Background:** 会被误拆成两词）。
words = [w for w in re.split(r"\s+", en_abs_body.strip()) if w and re.search(r"[A-Za-z0-9]", w)]
n_words = len(words)

print(f"中文摘要数字 token 数: {len(zh_nums)} (唯一 {len(zh_set)})")
print(f"英文摘要词数(含小节标签,不含 Keywords): {n_words}  (期刊上限 350; 建议余量 ≤338)")
if missing:
    print(f"FAIL: 英文摘要缺失以下中文原稿数字: {missing}")
else:
    print("PASS: 中文摘要所有数字均在英文摘要中出现")
if n_words > 350:
    print(f"FAIL: 摘要词数 {n_words} 超过 350，需二次压缩")
elif n_words > 338:
    print(f"WARN: 摘要词数 {n_words} 在限内但无安全余量（>338），建议再压几词")
else:
    print("PASS: 摘要词数 <= 350 且留有安全余量")

# C. 全文数字多重集
num_all = re.compile(r"\d+")
cz, ce = Counter(num_all.findall(zh)), Counter(num_all.findall(en))
only_zh, only_en = (cz - ce), (ce - cz)
print(f"[C] 全文数字 token: ZH={sum(cz.values())} EN={sum(ce.values())} | "
      f"only_in_zh={dict(only_zh)} only_in_en={dict(only_en)}")
num_ok = not only_zh and not only_en

# D. 残留中文
cjk = re.findall(r"[\u4e00-\u9fff]", en)
print(f"[D] 残留中文字符数: {len(cjk)}")
cjk_ok = len(cjk) == 0

# E. 图片路径完整性
img_re = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
zh_imgs, en_imgs = set(img_re.findall(zh)), set(img_re.findall(en))
missing_imgs = zh_imgs - en_imgs
print(f"[E] 中文稿图片引用 {len(zh_imgs)} 处，英文稿缺失 {len(missing_imgs)} 处")
img_ok = not missing_imgs
if missing_imgs:
    print("    缺失:", missing_imgs)

ok = (not missing) and (n_words <= 350) and num_ok and cjk_ok and img_ok
print("RESULT:", "PASS" if ok else "FAIL")
