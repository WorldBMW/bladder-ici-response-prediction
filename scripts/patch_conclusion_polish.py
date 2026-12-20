# -*- coding: utf-8 -*-
"""结论节润色：同步 md、磁盘 docx 与 Canvas。"""
import json
import subprocess
from xml.sax.saxutils import escape

from docx import Document

ROOT = r"G:\predict\bladder-ici-response-prediction"
MD = ROOT + r"\manuscript_zh_revised_v2.md"
DOCX = ROOT + r"\papers\manuscript_zh_revised_v2.docx"
TOKEN = "pFDhOUUntFjH9ILQcjW0j8uCXOW"

OLD = [
    "本研究能给出的结论有三条，边界同样明确。第一，",
    "第二，外部泛化在本研究条件下不可评估。",
    "第三，机制与形态学分支只提供方向性线索。",
    "综上，本文的实际贡献是一个可复现、可审计的评估与归因流程：",
]

NEW = [
    "本文结论有三条，边界一并写明。第一，在 IMvigor210 的患者级交叉验证中，膀胱癌 ICI 应答的可判别性主要由临床字段与 TMB 承载："
    "28 维的 clinical+biomarkers 模型（AUC 0.764、HL p=0.192）在判别力与校准上均不劣于 39 维全模型（AUC 0.755、HL p=0.040）。"
    "多模态拼接在本数据中因此不构成性能优势，转录组通路程序提供的是可解释性与机制信息，而非判别力增量。",
    "第二，外部泛化在本研究条件下不可评估。公开队列缺失 26/39 个临床与生物标志物特征，full 模型在这些队列上偏低的 AUC 出自 0 填充，"
    "而非模型性能；仅用共有转录组特征得到的较高数值，又伴随训练集内近乎无判别力（OOF AUC 0.509）、样本量小与批次结构混杂，"
    "同样不能读作迁移成功。本文因此不对真实外部性能作方向性判断，而把“字段缺失使 AUC 不可解读”这一归因过程本身作为方法学产出。",
    "第三，机制与形态学分支只提供方向性线索。耐药程序的髓系信号在巨噬细胞中稳定富集，并可在肿瘤上皮中被排除；"
    "但 SPP1+ 巨噬细胞与平滑肌的富集主要来自单个配对癌旁样本，Visium 分辨率下亦未确证空间排斥。"
    "形态学嵌入在非 ICI 治疗的 TCGA-BLCA 生存终点上显示增量，其主成分却由同队列数据驱动筛选、缺乏独立验证。"
    "两支证据均不足以赋予“耐药程序”或“形态学表型”因果地位或临床效用。",
    "归结起来，本文的产出是一套可复现、可审计的评估与归因流程：它把“多模态是否更好”“外部验证为何失灵”转化为可用代码、随机种子与指标文件复核的问题，"
    "而不是交出一个新的临床预测器。模型能否真正使用，仍有待临床与测序字段完整、终点定义统一的前瞻性大队列回答；"
    "在此之前，关于性能增益与靶点价值的表述都应停在本文明示的边界之内。",
]

CANVAS_IDS = [
    "doxKu6qs4aSq7ckGiYpiRj4kGio",
    "dox3u7bX3dG7U2CgPwJxdY2op4V",
    "doxOSdxsl1uePGoE2s472teusoV",
    "dox0uCBA4Rg1xB7yzoIM5wlrTwh",
]

P_ATTR = ('spacing-after="10pt" spacing-after-auto="false" first-line-indent="24pt" '
          'line-height="1.5" spacing-after-lines="0"')
SPAN_ATTR = ('bold="false" italic="false" font-size="12pt" font-family-ascii="Arial" '
             'font-family-east-asia="微软雅黑" font-family-h-ansi="Arial" font-family-cs-theme="minorBidi"')


def patch_md():
    lines = open(MD, encoding="utf-8").read().split("\n")
    n = 0
    for i, ln in enumerate(lines):
        for k, old in enumerate(OLD):
            if ln.startswith(old):
                lines[i] = NEW[k]
                n += 1
    assert n == 4, f"md 命中 {n} 段，应为 4"
    open(MD, "w", encoding="utf-8").write("\n".join(lines))
    print("MD 替换段数", n)


def patch_docx():
    d = Document(DOCX)
    n = 0
    for p in d.paragraphs:
        for k, old in enumerate(OLD):
            if p.text.startswith(old):
                runs = p.runs
                assert runs, "目标段落无 run"
                runs[0].text = NEW[k]
                for r in runs[1:]:
                    r.text = ""
                n += 1
    assert n == 4, f"docx 命中 {n} 段，应为 4"
    d.save(DOCX)
    print("DOCX 替换段数", n)


def patch_canvas():
    rev = None
    for bid, txt in zip(CANVAS_IDS, NEW):
        xml = f'<p id="{bid}" {P_ATTR}><span {SPAN_ATTR}>{escape(txt)}</span></p>'
        path = ROOT + r"\.tmp_c5\blk.xml"
        open(path, "w", encoding="utf-8").write(xml)
        args = ["lark-cli", "docs", "+local-update", "--doc", TOKEN, "--command", "block_replace",
                "--block-id", bid, "--content", "@.tmp_c5/blk.xml"]
        if rev:
            args += ["--revision-id", str(rev)]
        r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
        try:
            j = json.loads(r.stdout)
        except Exception:
            print("ERR", bid, (r.stdout or "")[:150], (r.stderr or "")[:200])
            continue
        ok = j.get("ok")
        if ok:
            rev = j["data"]["command_result"].get("new_revision_id", rev)
        print("OK " if ok else "ERR", bid, (j.get("error") or {}).get("message", "")[:80])


if __name__ == "__main__":
    patch_md()
    patch_docx()
    patch_canvas()
