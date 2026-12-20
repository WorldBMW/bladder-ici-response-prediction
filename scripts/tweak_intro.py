"""微调：把 3.9 引言句从'两个非循环检验'改为反映四个检验。"""
from copy import deepcopy
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn

DOCX = Path(r"g:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised.docx")
doc = Document(str(DOCX))
ps = doc.paragraphs

# 定位 3.9 引言段（含'两个非循环检验'）
target = None
for p in ps:
    if "两个非循环检验" in p.text:
        target = p; break
assert target is not None, "未找到引言段"

# 克隆首 run rPr 以保留格式
rPr = None
if target.runs:
    el = target.runs[0]._r.find(qn("w:rPr"))
    if el is not None:
        rPr = deepcopy(el)
for r in list(target.runs):
    r._r.getparent().remove(r._r)

new_text = ("针对“用程序自身定义分组再检验该程序富集”的循环论证质疑，本节采用四个独立检验从"
            "不同角度评估机制相关性：(1) 程序分与 ICI 应答的直接关联、(2) 单细胞细胞类型定位，"
            "以及补充的 (3) IMvigor210 内 bulk 去卷积与 (4) 跨数据集方向复现。")
run = target.add_run(new_text)
if rPr is not None:
    run._r.insert(0, rPr)

doc.save(str(DOCX))
# 复验
doc2 = Document(str(DOCX))
full = "\n".join(p.text for p in doc2.paragraphs)
print("引言'四个独立检验':", "四个独立检验" in full)
print("仍残留'两个非循环检验':", "两个非循环检验" in full)
print("总段落数:", len(doc2.paragraphs), "| 图:", len(doc2.inline_shapes))
print("DONE")
