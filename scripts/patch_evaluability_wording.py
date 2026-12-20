# -*- coding: utf-8 -*-
"""把“不可评估”改为“full 模型的外部性能不具可评估性”，同步 docx 与 Canvas。"""
import json
import subprocess
from xml.sax.saxutils import escape

from docx import Document

ROOT = r"G:\predict\bladder-ici-response-prediction"
DOCX = ROOT + r"\papers\manuscript_zh_revised_v2.docx"
TOKEN = "pFDhOUUntFjH9ILQcjW0j8uCXOW"

CONC_OLD_PREFIX = "外部泛化在本研究条件下不可评估。"
CONC_NEW = ("full 模型的外部性能在本研究条件下不具可评估性。公开队列缺失 26/39 个临床与生物标志物特征，"
            "该模型在这些队列上偏低的 AUC 出自 0 填充，而非模型性能；仅用共有转录组特征得到的较高数值，"
            "又伴随训练集内近乎无判别力（OOF AUC 0.509）、样本量小与批次结构混杂，同样不能读作迁移成功。"
            "本文因此不对真实外部性能作方向性判断，而把“字段缺失使 AUC 不可解读”这一归因过程本身作为方法学产出。")

LIM_OLD = "外部验证不可评估，且覆盖范围有限"
LIM_NEW = "full 模型的外部验证不具可评估性，且覆盖范围有限"

P_ATTR = ('spacing-after="10pt" spacing-after-auto="false" first-line-indent="24pt" '
          'line-height="1.5" spacing-after-lines="0"')
SPAN_ATTR = ('bold="false" italic="false" font-size="12pt" font-family-ascii="Arial" '
             'font-family-east-asia="微软雅黑" font-family-h-ansi="Arial" font-family-cs-theme="minorBidi"')


def patch_docx():
    d = Document(DOCX)
    n1 = n2 = 0
    for p in d.paragraphs:
        if p.text.startswith(CONC_OLD_PREFIX):
            runs = p.runs
            assert runs
            runs[0].text = CONC_NEW
            for r in runs[1:]:
                r.text = ""
            n1 += 1
        elif p.text.startswith("1. " + LIM_OLD):
            for r in p.runs:
                if LIM_OLD in r.text:
                    r.text = r.text.replace(LIM_OLD, LIM_NEW)
                    n2 += 1
    assert n1 == 1, f"结论段命中 {n1}"
    assert n2 == 1, f"局限性条目替换 {n2}"
    d.save(DOCX)
    print("DOCX 结论段", n1, "局限性", n2)


def patch_canvas():
    rev = None
    xml = f'<p id="dox3u7bX3dG7U2CgPwJxdY2op4V" {P_ATTR}><span {SPAN_ATTR}>{escape(CONC_NEW)}</span></p>'
    open(ROOT + r"\.tmp_e1\blk.xml", "w", encoding="utf-8").write(xml)
    steps = [
        (["--command", "block_replace", "--block-id", "dox3u7bX3dG7U2CgPwJxdY2op4V",
          "--content", "@.tmp_e1/blk.xml"], "结论段"),
        (["--command", "str_replace", "--block-id", "doxTsJTR2NeeiqS3QIEOO5OxT8S",
          "--pattern", LIM_OLD, "--content", LIM_NEW], "局限性第1条"),
    ]
    for args, label in steps:
        cmd = ["lark-cli", "docs", "+local-update", "--doc", TOKEN] + args
        if rev:
            cmd += ["--revision-id", str(rev)]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
        try:
            j = json.loads(r.stdout)
        except Exception:
            print("ERR", label, (r.stdout or "")[:120], (r.stderr or "")[:200])
            continue
        if j.get("ok"):
            rev = j["data"]["command_result"].get("new_revision_id", rev)
            print("OK ", label)
        else:
            print("ERR", label, (j.get("error") or {}).get("message", "")[:120])


if __name__ == "__main__":
    patch_docx()
    patch_canvas()
