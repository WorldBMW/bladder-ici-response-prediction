"""把 2026-12-20 重绘的 图2/图4/图8 写回取回的 DOCX，并修正 图2、图3 题注。

用法: python scripts/apply_fig_fix_docx.py <docx路径>
只改指定对象，其余部件与关系原样保留。
"""
from __future__ import annotations
import sys
import shutil
from pathlib import Path
from docx import Document
from docx.shared import Emu
from docx.oxml.ns import qn

MF = Path(r"G:\predict\bladder-ici-response-prediction\papers\Manuscript_Figures")
NEW = {  # 旧图(宽,高)px -> 新文件
    (1881, 1320): MF / "Figure2_calibration.png",
    (2127, 915): MF / "Figure4_survival.png",
    (1881, 1305): MF / "Figure8_subgroup_forest.png",
}

CAP2 = ("图 2. 训练集概率校准与决策曲线分析。A：全模型 OOF 概率的 10 个等频分箱校准曲线"
        "（灰虚线为理想校准），框内为未校准的 Brier 分数、校准斜率、ECE 与 Hosmer-Lemeshow p；"
        "B：决策曲线分析，模型、全部治疗与不治疗三种策略的净获益随阈值概率的变化。")

CAP3_OLD = "蓝色表示在 GSE176307 中可直接计算的 12 个特征，"
CAP3_NEW = ("蓝色表示在 GSE176307 中可直接计算的 12 个特征"
            "（39 个特征中第 13 个可得的 response_score 未参与 SHAP 归因，不入图），")


def px_size(blob):
    from PIL import Image
    import io
    with Image.open(io.BytesIO(blob)) as im:
        return im.size


def set_para_text(p, text):
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def main(path):
    path = Path(path)
    bak = path.with_name(path.stem + ".pre_figfix.docx")
    if not bak.exists():
        shutil.copyfile(path, bak)

    doc = Document(str(path))
    done = []
    for shp in doc.inline_shapes:
        rid = shp._inline.graphic.graphicData.pic.blipFill.blip.embed
        part = doc.part.related_parts[rid]
        old = px_size(part.blob)
        if old not in NEW:
            continue
        newfile = NEW[old]
        blob = newfile.read_bytes()
        part._blob = blob
        w, h = px_size(blob)
        inline = shp._inline
        cx = inline.extent.cx
        cy = int(round(cx * h / w))
        inline.extent.cx = cx
        inline.extent.cy = cy
        ext = shp._inline.graphic.graphicData.pic.spPr.find(qn("a:ext"))
        if ext is not None:
            ext.set("cx", str(cx))
            ext.set("cy", str(cy))
        done.append((newfile.name, old, (w, h), cx, cy))

    # 题注
    cap2_done = cap3_done = False
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("图 2.") and not cap2_done:
            set_para_text(p, CAP2)
            cap2_done = True
        elif t.startswith("图 3.") and CAP3_OLD in t and not cap3_done:
            set_para_text(p, t.replace(CAP3_OLD, CAP3_NEW))
            cap3_done = True

    doc.save(str(path))
    print("replaced:", done)
    print("caption 图2:", cap2_done, "| caption 图3:", cap3_done)
    print("saved:", path)


if __name__ == "__main__":
    main(sys.argv[1])
