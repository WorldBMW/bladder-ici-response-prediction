# -*- coding: utf-8 -*-
"""v2：author-year → Vancouver 方括号编号；吞掉仅含引用的外层括号；重排+重写文献列表。"""
import re
import sys
import shutil
from docx import Document
from docx.text.paragraph import Paragraph

PATH = sys.argv[1]
APPLY = '--apply' in sys.argv

doc = Document(PATH)
body = doc.element.body
children = list(body)
W_P = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'
W_TBL = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tbl'

CITE = re.compile(
    r'(?<![A-Za-z0-9])'
    r'([A-Z][A-Za-zÀ-ÿ\-]{1,})'
    r'(?:\s+(?:and|&)\s+[A-Z][A-Za-zÀ-ÿ\-]{2,})?'
    r'(?:\s+et\s+al\.?)?'
    r'\s*[，,]\s*'
    r'((?:19|20)\d{2})(?!\d)'
)
REF_START, REF_END = 210, 244


def ref_key(t):
    m = re.match(r'(.+?)\s*\((\d{4})\)', t)
    sn = m.group(1).split(',')[0].strip()
    sn = re.sub(r'\s+(?:and\s+.*|et\s+al\.?)$', '', sn)
    return (sn.split()[0] if sn != 'Cancer Genome Atlas Research Network' else 'Network', m.group(2))


ref_map = {}
for i in range(REF_START, REF_END + 1):
    if children[i].tag != W_P:
        continue
    t = Paragraph(children[i], doc).text.strip()
    if t:
        ref_map[ref_key(t)] = (i, t)

order = []
for i, el in enumerate(children):
    if i >= REF_START:
        break
    texts = []
    if el.tag == W_P:
        texts = [Paragraph(el, doc).text]
    elif el.tag == W_TBL:
        texts = [Paragraph(p, doc).text for p in el.iter(W_P)]
    for t in texts:
        for m in CITE.finditer(t):
            k = next((rk for rk in ref_map if rk[0] == m.group(1) and rk[1] == m.group(2)), None)
            if k and k not in order:
                order.append(k)

num = {k: n for n, k in enumerate(order, 1)}
print('文献 %d 条，孤儿 %s' % (len(order), [k for k in ref_map if k not in num]))


def build_label(nums):
    nums = sorted(set(nums))
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        if j - i >= 2:
            out.append('%d–%d' % (nums[i], nums[j]))
        else:
            out.extend(str(x) for x in nums[i:j + 1])
        i = j + 1
    return '[' + ', '.join(out) + ']'


def plan(full):
    """返回 [(s, e, label, swallow)]，s/e 为 full 中的替换区间。"""
    spans = []
    for m in CITE.finditer(full):
        k = next((rk for rk in num if rk[0] == m.group(1) and rk[1] == m.group(2)), None)
        if not k:
            continue
        s, e = m.start(), m.end()
        if k[0] == 'Network':
            pre = 'Cancer Genome Atlas Research '
            if full[max(0, s - len(pre)):s] == pre:
                s -= len(pre)
        spans.append((s, e, num[k]))
    if not spans:
        return []
    groups, cur = [], [spans[0]]
    for sp in spans[1:]:
        gap = full[cur[-1][1]:sp[0]]
        if re.fullmatch(r'\s*[;；]\s*', gap):
            cur.append(sp)
        else:
            groups.append(cur)
            cur = [sp]
    groups.append(cur)
    out = []
    for g in groups:
        s, e = g[0][0], g[-1][1]
        label = build_label([x[2] for x in g])
        swallow = s > 0 and e < len(full) and full[s - 1] in '（(' and full[e] in '）)'
        if swallow:
            out.append((s - 1, e + 1, label, True))
        else:
            out.append((s, e, label, False))
    return out


def apply_runs(par, items):
    full = ''.join(r.text for r in par.runs)
    bounds, pos = [], 0
    for r in par.runs:
        bounds.append((pos, pos + len(r.text), r))
        pos += len(r.text)
    for (s, e, label, swallow) in sorted(items, key=lambda x: -x[0]):
        host = next((b for b in bounds if b[0] <= s and e <= b[1]), None)
        if host is None:
            # 回退：不吞括号，只换引用本体
            return False
        rs, re_, r = host
        r.text = r.text[:s - rs] + label + r.text[e - rs:]
        bounds, pos = [], 0
        for rr in par.runs:
            bounds.append((pos, pos + len(rr.text), rr))
            pos += len(rr.text)
    return True


report = []
for i, el in enumerate(children):
    if i >= REF_START:
        break
    targets = []
    if el.tag == W_P:
        targets = [(f'p{i}', Paragraph(el, doc))]
    elif el.tag == W_TBL:
        targets = [(f't{i}', Paragraph(p, doc)) for p in el.iter(W_P) if CITE.search(Paragraph(p, doc).text)]
    for where, par in targets:
        items = plan(par.text)
        if not items:
            continue
        for (s, e, label, sw) in items:
            report.append((where, par.text[max(0, s - 3):e + 3].replace('\n', ''), label, sw))
        if APPLY:
            ok = apply_runs(par, items)
            if not ok:
                print('!! 失败', where, par.text[:40])

print('\n=== 正文改动 %d 处 ===' % len(report))
for w, old, label, sw in report:
    print('%s | %-45s -> %s%s' % (w, old, label, '  (吞括号)' if sw else ''))

# ---- 列表 ----
SPECIAL = {
    ('Ke', '2017'): 'Ke G, Meng Q, Finley T, et al. LightGBM: a highly efficient gradient boosting decision tree. In: Advances in Neural Information Processing Systems 30. (2017) p. 3146–3154.',
    ('Lundberg', '2017'): 'Lundberg SM, Lee SI. A unified approach to interpreting model predictions. In: Advances in Neural Information Processing Systems 30. (2017) p. 4765–4774.',
    ('Barrett', '2013'): 'Barrett T, Wilhite SE, Ledoux P, et al. NCBI GEO: archive for functional genomics data sets—update. Nucleic Acids Res. (2013) 41(D1):D991–D995. doi: 10.1093/nar/gks1193',
    ('Cheng', '2021'): 'Cheng S, Li Z, Gao R, et al. A pan-cancer single-cell transcriptional atlas of tumor-infiltrating myeloid cells. Cell. (2021) 184:792–809.e23. doi: 10.1016/j.cell.2021.01.010',
}


def to_vancouver(t, key):
    if key in SPECIAL:
        return SPECIAL[key]
    m = re.match(r'^(?P<a>.+?)\s*\((?P<y>\d{4})\)\s*(?P<rest>.+)$', t)
    a = re.sub(r'\s+and\s+', ', ', m.group('a').strip().rstrip('.'))
    y, rest = m.group('y'), m.group('rest').strip()
    m2 = re.search(r'\.\s+(?P<j>[A-Z][A-Za-z&\.\s\-]{1,45}?)\s+(?P<v>\d+)[:：](?P<p>[^.]+)\.(?P<tail>.*)$', rest)
    if m2:
        title = rest[:m2.start()].strip().rstrip('.')
        s = '%s. %s. %s. (%s) %s:%s.' % (a, title, m2.group('j').strip(), y, m2.group('v'), m2.group('p'))
        tail = m2.group('tail').strip()
        return s + (' ' + tail if tail else '')
    return '%s. (%s) %s' % (a, y, rest)


new_refs = ['%d. %s' % (n, to_vancouver(ref_map[k][1], k)) for n, k in enumerate(order, 1)]
print('\n=== 新参考文献 ===')
for line in new_refs:
    print(line)

if APPLY:
    shutil.copyfile(PATH, PATH + '.bak_refs')
    for idx in range(len(new_refs)):
        par = Paragraph(children[REF_START + idx], doc)
        par.runs[0].text = new_refs[idx]
        for r in par.runs[1:]:
            r.text = ''
    for i in range(REF_START + len(new_refs), REF_END + 1):
        el = children[i]
        if el.tag == W_P and Paragraph(el, doc).text.strip():
            body.remove(el)
            print('删除多余条目 p%d: %s' % (i, Paragraph(el, doc).text[:40] if el.getparent() is not None else ''))
    doc.save(PATH)
    print('\nSAVED')
