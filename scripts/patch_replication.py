# -*- coding: utf-8 -*-
"""把三数据集复现结果写入 md 与 docx。mode: md | docx"""
import copy
import importlib.util
import json
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
MD = ROOT / 'manuscript_zh_revised_v2.md'

spec = importlib.util.spec_from_file_location('t', ROOT / 'scripts' / 'replication_text.py')
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)

ABS_TAIL = '该细胞来源定位在两个独立单细胞队列（GSE169379、GSE222315）中方向一致，5 条可检验判据 3/3 通过。'


def patch_md():
    lines = MD.read_text(encoding='utf-8').split('\n')
    shutil.copyfile(MD, str(MD) + '.bak_replication')

    # 1 摘要追加
    hit = [i for i, ln in enumerate(lines) if T.ABS_ADD_KEY in ln]
    assert len(hit) == 1, ('abs', hit)
    lines[hit[0]] = lines[hit[0]].replace(T.ABS_ADD_KEY, T.ABS_ADD)

    # 2 方法 2.7 末尾插入
    hit = [i for i, ln in enumerate(lines) if ln.startswith('为把通路程序的信号定位到具体细胞类型')]
    assert len(hit) == 1, ('2.7', hit)
    lines.insert(hit[0] + 1, '')
    lines.insert(hit[0] + 2, '**' + T.METHOD_LABEL + '**' + T.METHOD_BODY)

    # 3 结果 3.9 插入
    hit = [i for i, ln in enumerate(lines) if ln.startswith('**(1) 细胞类型定位（GSE135337）')]
    assert len(hit) == 1, ('3.9', hit)
    lines.insert(hit[0] + 1, '')
    lines.insert(hit[0] + 2, '**' + T.S39_LABEL + '**' + T.S39_BODY)

    # 4 讨论 4.1
    hit = [i for i, ln in enumerate(lines) if ln.startswith(T.D41_KEY)]
    assert len(hit) == 1, ('4.1', hit)
    lines[hit[0]] = T.D41_NEW

    # 5 局限性第 3 条
    hit = [i for i, ln in enumerate(lines) if ln.startswith('3. **机制数据来自非治疗队列')]
    assert len(hit) == 1, ('4.5', hit)
    lines[hit[0]] = '3. **' + T.D45_LABEL + '**' + T.D45_BODY

    # 6 结论第一段
    hit = [i for i, ln in enumerate(lines) if ln.startswith(T.C5_KEY)]
    assert len(hit) == 1, ('5', hit)
    lines[hit[0]] = T.C5_NEW

    # 7 补充清单
    hit = [i for i, ln in enumerate(lines) if ln.startswith(T.LIST_KEY)]
    assert len(hit) == 1, ('list', hit)
    lines[hit[0]] = T.LIST_NEW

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

    def set_text(p, text):
        runs = p.runs
        runs[0].text = text
        for r in runs[1:]:
            r._r.getparent().remove(r._r)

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

    # 1 摘要
    p = find(lambda x: x.text.startswith('结果：'), 'abs')
    p.runs[-1].text = p.runs[-1].text + ABS_TAIL

    # 2 方法 2.7
    p = find(lambda x: x.text.startswith('为把通路程序的信号定位到具体细胞类型'), '2.7')
    insert_labeled(p, T.METHOD_LABEL, T.METHOD_BODY)

    # 3 结果 3.9
    p = find(lambda x: x.text.startswith('(1) 细胞类型定位（GSE135337）'), '3.9')
    insert_labeled(p, T.S39_LABEL, T.S39_BODY)

    # 4 讨论 4.1
    p = find(lambda x: x.text.startswith(T.D41_KEY), '4.1')
    set_text(p, T.D41_NEW)

    # 5 局限性第 3 条
    p = find(lambda x: '机制数据来自非治疗队列' in x.text, '4.5')
    assert len(p.runs) >= 3, len(p.runs)
    p.runs[1].text = T.D45_LABEL
    p.runs[2].text = T.D45_BODY

    # 6 结论第一段
    p = find(lambda x: x.text.startswith(T.C5_KEY), '5')
    set_text(p, T.C5_NEW)

    # 7 补充清单新增条目
    p = find(lambda x: x.text.startswith('S9 TRIPOD'), 'list')
    new_el = copy.deepcopy(p._p)
    p._p.addnext(new_el)
    np = Paragraph(new_el, p._parent)
    np.runs[0].text = 'S10 跨数据集单细胞复现（3 个数据集 × 5 条判据）（external_scrna_enrichment.csv、external_replication_summary.csv）'
    for r in np.runs[1:]:
        r._r.getparent().remove(r._r)

    doc.save(docx_path)
    print('DOCX OK', docx_path)


if sys.argv[1] == 'md':
    patch_md()
else:
    patch_docx()
