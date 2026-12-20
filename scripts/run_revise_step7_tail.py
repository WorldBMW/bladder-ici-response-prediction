# -*- coding: utf-8 -*-
"""收尾补丁：引言三步说法、表 5 题注、4.2/4.3 措辞。"""
from pathlib import Path
from docx import Document

T = Path(r"G:\predict\bladder-ici-response-prediction\papers\manuscript_zh.docx")
doc = Document(str(T))


def one(prefix):
    hits = [p for p in doc.paragraphs if p.text.startswith(prefix)]
    assert len(hits) == 1, f"{prefix!r} -> {len(hits)}"
    return hits[0]


def set_text(p, text):
    p.runs[0].text = text
    for r in p.runs[1:]:
        r._element.getparent().remove(r._element)


def append_to(p, text):
    p.runs[-1].text = p.runs[-1].text + text


set_text(one("本研究因此不是再报告"),
    "本研究因此不是再报告一个 ICI 应答模型，而是回答一个更基础的问题：bulk 转录组耐药程序为什么不能被当作肿瘤细胞状态的读数。做法分三步。第一步是证伪——以 IMvigor210 为训练队列，在患者级嵌套交叉验证下用配对 bootstrap 与 BH 校正判定 11 项通路程序是否在临床与生物标志物之外带来判别力增量；第二步是定量——把 11 项程序分的样本间变异对 8 条谱系 marker 评分做方差分解，并检验组成校正后的残差是否仍携带应答信息，从而把“程序分是组成的读数”这一解释从定性推到比例层面；第三步是定位——以 GSE135337、GSE169379、GSE222315 与 GSE171351 为载体，用非循环检验（程序分—应答直接关联、单细胞基质细胞定位、肿瘤上皮阴性对照）确定该信号由哪类细胞承载。三步之间还插入一个方法学环节：以 GSE176307 与 GSE328930 为例，用缺失模拟把“0 填充、缺失本身、队列差异”三个来源拆开，使“外部验证失败”这一常见报告不被整体误读为 0 填充或模型信号失效。病理基础模型形态学嵌入的增量分析作为探索性补充，列于补充表 S13。")

append_to(one("表 5. 外部验证与归因分析"),
    "；pyComBat 行为 cov=response 的原设置，不校正与 cov=None 的重跑值见 3.4 与补充表 S15")

append_to(one("在机制层面，本研究的空间数据"),
    "就其量级而言，髓系程序分的样本间变异仅 18.7% 可由谱系组成解释（表 7），作为干预靶点的优先级应低于基质一侧。")

p = one("SHAP 分析显示 checkpoint")
p.runs[0].text = p.runs[0].text.replace("该髓系—基质隔室", "该基质—髓系隔室")

doc.save(str(T))

abs_chars = sum(len(x.text) for x in doc.paragraphs
                if x.text.startswith(("背景：", "方法：", "结果：", "结论：")))
print("abstract chinese chars:", abs_chars)
print("ok")
