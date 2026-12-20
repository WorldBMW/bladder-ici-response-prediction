# -*- coding: utf-8 -*-
"""批 2：删除形态学两节后重编章节号（3.9→3.7、3.10→3.8、3.11→3.9、3.12→3.10）
并修正全部交叉引用。单次转换，锚点用带上下文的完整串，避免误伤软件版本号。"""
import shutil
import sys
from pathlib import Path

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"G:\predict\bladder-ici-response-prediction")
F = ROOT / "papers" / "manuscript_zh.docx"
shutil.copyfile(F, str(F) + ".bak_renum37")

doc = Document(str(F))

EDITS = [
    # (段落锚点, 旧串, 新串)
    ("本研究亦未检出空间排斥", "（见 3.10）", "（见 3.8）"),
    ("形态学分支使用 TRACE", "（见 3.7 与 4.5 第 2、4 条）", "（见补充表 S13 与 4.5 第 2、4 条）"),
    ("外部复现。 为检验细胞类型定位", "见 3.9 与补充表 S10", "见 3.7 与补充表 S10"),
    ("注：队列来源与数据构成", "（见 2.7、3.9）", "（见 2.7、3.7）"),
    ("为量化各模态的增量价值", "3.9 的细胞类型定位直接检验这一解释", "3.7 的细胞类型定位直接检验这一解释"),
    ("与已发表 ICI 应答预测方法的同队列对比", "（见 3.12 SHAP", "（见 3.10 SHAP"),
    ("3.9 耐药程序由髓系与基质细胞承载", "3.9 耐药程序由髓系与基质细胞承载", "3.7 耐药程序由髓系与基质细胞承载"),
    ("3.10 空间转录组中的屏障-免疫格局", "3.10 空间转录组中的屏障-免疫格局", "3.8 空间转录组中的屏障-免疫格局"),
    ("综上，空间数据支持", "3.9 的“程序分—应答”关联", "3.7 的“程序分—应答”关联"),
    ("3.11 亚组分析", "3.11 亚组分析", "3.9 亚组分析"),
    ("3.12 特征可解释性（SHAP）", "3.12 特征可解释性（SHAP）", "3.10 特征可解释性（SHAP）"),
    ("本研究的核心判断是信号来源与判别力来源的分离", "（见 3.9）", "（见 3.7）"),
    ("第四，上述结论的强度受样本与数据条件限制",
     "（见 3.7–3.10 与 4.5）", "（见补充表 S13、3.7–3.8 与 4.5）"),
    ("本研究的区别在于：① 不仅报告外部 AUC", "见 3.7；该增量为非 ICI 队列内数据驱动筛选后的探索性估计",
     "见补充表 S13；该增量为非 ICI 队列内数据驱动筛选后的探索性估计"),
    ("在机制层面，本研究的空间数据并不支持", "（见 3.10 与 4.5 第 3 条）", "（见 3.8 与 4.5 第 3 条）"),
    ("SHAP 分析显示 checkpoint 与 immune_exclusion 通路程序进入特征重要性 TOP5",
     "见 3.10）", "见 3.8）"),
]

for anchor, old, new in EDITS:
    hit = False
    for p in doc.paragraphs:
        if anchor in p.text and old in p.text:
            done = False
            for r in p.runs:
                if old in r.text:
                    r.text = r.text.replace(old, new)
                    done = True
            if not done:
                t = p.text.replace(old, new)
                for r in list(p.runs)[1:]:
                    r._element.getparent().remove(r._element)
                p.runs[0].text = t
            hit = True
            break
    print(("OK  " if hit else "MISS"), anchor[:22], "|", old[:34])

doc.save(str(F))
print("saved")
d2 = Document(str(F))
for p in d2.paragraphs:
    t = p.text.strip()
    if t.startswith("3.") and len(t) < 60:
        print("  ", t)
