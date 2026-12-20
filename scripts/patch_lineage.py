# -*- coding: utf-8 -*-
"""把 bulk 谱系富集评分一节写入 md 与 docx。mode: md | docx"""
import copy
import importlib.util
import json
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.shared import Inches
from docx.text.paragraph import Paragraph

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
MD = ROOT / 'manuscript_zh_revised_v2.md'

spec = importlib.util.spec_from_file_location('t', ROOT / 'scripts' / 'lineage_text.py')
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)


def patch_md():
    lines = MD.read_text(encoding='utf-8').split('\n')
    shutil.copyfile(MD, str(MD) + '.bak_lineage')

    # 1 页首图数
    hit = [i for i, ln in enumerate(lines) if ln.startswith('**字数与图表：**')]
    assert len(hit) == 1, ('head', hit)
    assert '图 6 幅' in lines[hit[0]]
    lines[hit[0]] = lines[hit[0]].replace('图 6 幅', '图 7 幅')

    # 2 方法 2.7：外部复现段之后
    hit = [i for i, ln in enumerate(lines) if ln.startswith('**外部复现。**')]
    assert len(hit) == 1, ('2.7', hit)
    lines.insert(hit[0] + 1, '')
    lines.insert(hit[0] + 2, '**' + T.METHOD_LABEL + '**' + T.METHOD_BODY)

    # 3 结果 3.9 末尾（补充表 S2 注之后、3.10 标题之前）
    hit = [i for i, ln in enumerate(lines) if ln.startswith('### 3.10')]
    assert len(hit) == 1, ('3.10', hit)
    block = ['', '**' + T.S39_LABEL + '**' + T.S39_BODY, '',
             '![' + T.FIG7_CAPTION + '](' + T.FIG7_PATH + ')', '']
    for off, ln in enumerate(block):
        lines.insert(hit[0] + off, ln)

    # 4 局限性新增第 7 条
    hit = [i for i, ln in enumerate(lines) if ln.startswith('6. **缺乏预注册')]
    assert len(hit) == 1, ('4.5', hit)
    lines.insert(hit[0] + 1, T.D45_NEW)

    # 5 补充清单 S11
    hit = [i for i, ln in enumerate(lines) if ln.startswith('- S10 跨数据集单细胞复现')]
    assert len(hit) == 1, ('list', hit)
    lines.insert(hit[0] + 1, '- ' + T.LIST_NEW)

    MD.write_text('\n'.join(lines), encoding='utf-8')
    print('MD OK')


def patch_docx():
    data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
    docx_path = data['data']['document']['content']
    doc = Document(docx_path)

    def find(pred, label):
        hits = [p for p in doc.paragraphs if pred(p)]
        assert len(hits) == 1, (label, len(hits))
        return hits[0]

    def insert_labeled(p, label, body):
        new_el = copy.deepcopy(p._p)
        p._p.addnext(new_el)
        np = Paragraph(new_el, p._parent)
        r0 = np.runs[0]
        r0.text = label
        r0.bold = True
        for r in np.runs[1:]:
            r._r.getparent().remove(r._r)
        nr = np.add_run(body)
        nr.bold = False
        return np

    # 1 页首图数
    p = find(lambda x: x.text.startswith('字数与图表') or '字数与图表' in x.text[:12], 'head')
    for r in p.runs:
        if '图 6 幅' in r.text:
            r.text = r.text.replace('图 6 幅', '图 7 幅')

    # 2 方法 2.7
    p = find(lambda x: x.text.startswith('外部复现。'), '2.7')
    insert_labeled(p, T.METHOD_LABEL, T.METHOD_BODY)

    # 3 结果 3.9：插在 3.10 标题前（两段：正文、图与图题）
    h310 = find(lambda x: x.text.strip().startswith('3.10'), '3.10-head')
    fig_el = copy.deepcopy(h310._p)
    h310._p.addprevious(fig_el)
    p_fig = Paragraph(fig_el, h310._parent)
    for r in list(p_fig.runs)[1:]:
        r._r.getparent().remove(r._r)
    p_fig.runs[0].text = ''
    run = p_fig.runs[0] if p_fig.runs else p_fig.add_run()
    run.add_picture(str(ROOT / T.FIG7_PATH), width=Inches(6.2))

    cap_el = copy.deepcopy(h310._p)
    h310._p.addprevious(cap_el)
    p_cap = Paragraph(cap_el, h310._parent)
    for r in list(p_cap.runs)[1:]:
        r._r.getparent().remove(r._r)
    p_cap.runs[0].text = T.FIG7_CAPTION
    p_cap.runs[0].bold = False

    body_el = copy.deepcopy(h310._p)
    p_fig._p.addprevious(body_el)
    p_body = Paragraph(body_el, h310._parent)
    for r in list(p_body.runs)[1:]:
        r._r.getparent().remove(r._r)
    p_body.runs[0].text = T.S39_LABEL
    p_body.runs[0].bold = True
    rb = p_body.add_run(T.S39_BODY)
    rb.bold = False

    # 4 局限性第 7 条（插在第 6 条后）
    p6 = find(lambda x: x.text.startswith('6. 缺乏预注册') or x.text.startswith('6. **缺乏预注册'), '4.5-6')
    new_el = copy.deepcopy(p6._p)
    p6._p.addnext(new_el)
    np = Paragraph(new_el, p6._parent)
    np.runs[0].text = T.D45_NEW
    for r in np.runs[1:]:
        r._r.getparent().remove(r._r)

    # 5 补充清单 S11
    p10 = find(lambda x: x.text.startswith('S10 跨数据集单细胞复现'), 'list-s10')
    new_el = copy.deepcopy(p10._p)
    p10._p.addnext(new_el)
    np = Paragraph(new_el, p10._parent)
    np.runs[0].text = T.LIST_NEW
    for r in np.runs[1:]:
        r._r.getparent().remove(r._r)

    doc.save(docx_path)
    print('DOCX OK', docx_path)


if sys.argv[1] == 'md':
    patch_md()
else:
    patch_docx()
