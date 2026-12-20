# -*- coding: utf-8 -*-
"""收尾四处：3.7 标题、3.6 末句、跨数据集判据表述、4.3 承载者措辞、摘要形态学定位。"""
import sys
from pathlib import Path

from docx import Document

sys.stdout.reconfigure(encoding="utf-8")
F = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
doc = Document(str(F))


def sub_in(old, new, label=""):
    for p in doc.paragraphs:
        if old not in p.text:
            continue
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                print("OK-run ", label)
                return
        full = p.text.replace(old, new)
        for r in list(p.runs)[1:]:
            r._element.getparent().remove(r._element)
        p.runs[0].text = full
        print("OK-para", label)
        return
    print("MISS", label)


# 1 3.7 标题与正文证据强度对齐
sub_in("3.7 耐药程序由髓系与基质细胞承载，肿瘤上皮不承载",
       "3.7 耐药程序不来自肿瘤上皮，而随髓系与基质细胞富集", "3.7 标题")

# 2 3.6 末：主要结论的落点写错
sub_in("生存终点分析仅作为转录组信号的探索性验证，主要结论仍基于应答预测与机制验证。",
       "生存终点分析仅作为转录组信号的探索性旁证，主要结论仍基于训练集内的配对消融（3.2）与细胞层面的定位（3.7）。",
       "3.6 末")

# 3 跨数据集：去掉“可检验”以免与 5 条定义冲突
sub_in("5 条可检验判据在 3 个数据集中方向全部一致",
       "上述 5 条判据在 3 个数据集中方向全部一致", "3.7 跨数据集")

# 4 4.3 承载者措辞
sub_in("临床上，若髓系与基质屏障确为耐药程序的承载者，",
       "临床上，若耐药程序确由该髓系—基质隔室承载，", "4.3 承载者")

# 5 摘要：形态学分支标明与 ICI 应答无关
sub_in("形态学嵌入在非 ICI 队列 TCGA-BLCA 的探索性增量为 C-index 0.658→0.736。",
       "形态学嵌入在非 ICI 队列 TCGA-BLCA 的探索性增量为 C-index 0.658→0.736，与 ICI 应答无关。",
       "摘要-形态学")

doc.save(str(F))
print("saved")
