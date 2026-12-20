# -*- coding: utf-8 -*-
"""同步 md：正文 author-year → [n]，参考文献块按编号重写。"""
import re
import shutil
from pathlib import Path

MD = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
text = MD.read_text(encoding='utf-8')
lines = text.split('\n')

# 参考文献块位置
start = next(i for i, l in enumerate(lines) if l.strip() == '## 参考文献')
end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith('## '))
ref_block = [l for l in lines[start + 1:end] if l.strip()]

CITE = re.compile(
    r'(?<![A-Za-z0-9])([A-Z][A-Za-zÀ-ÿ\-]{1,})'
    r'(?:\s+(?:and|&)\s+[A-Z][A-Za-zÀ-ÿ\-]{2,})?'
    r'(?:\s+et\s+al\.?)?\s*[，,]\s*((?:19|20)\d{2})(?!\d)'
)

def key_of(t):
    m = re.match(r'(.+?)\s*\((\d{4})\)', t)
    sn = m.group(1).split(',')[0].strip()
    sn = re.sub(r'\s+(?:and\s+.*|et\s+al\.?)$', '', sn)
    return (sn.split()[0] if sn != 'Cancer Genome Atlas Research Network' else 'Network', m.group(2))

ref_map = {key_of(t): t for t in ref_block}
order = []
body_lines = lines[:start]
for l in body_lines:
    for m in CITE.finditer(l):
        k = next((rk for rk in ref_map if rk[0] == m.group(1) and rk[1] == m.group(2)), None)
        if k and k not in order:
            order.append(k)
num = {k: n for n, k in enumerate(order, 1)}
print('md 文献 %d 条，孤儿 %s' % (len(order), [k for k in ref_map if k not in num]))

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
        return full
    groups, cur = [], [spans[0]]
    for sp in spans[1:]:
        if re.fullmatch(r'\s*[;；]\s*', full[cur[-1][1]:sp[0]]):
            cur.append(sp)
        else:
            groups.append(cur)
            cur = [sp]
    groups.append(cur)
    out, last = [], 0
    for g in groups:
        s, e = g[0][0], g[-1][1]
        label = build_label([x[2] for x in g])
        if s > 0 and e < len(full) and full[s - 1] in '（(' and full[e] in '）)':
            out.append(full[last:s - 1] + label)
            last = e + 1
        else:
            out.append(full[last:s] + label)
            last = e
    out.append(full[last:])
    return ''.join(out)

changed = 0
new_body = []
for l in body_lines:
    nl = plan(l)
    if nl != l:
        changed += 1
    new_body.append(nl)
print('md 正文改动行数', changed)

# 参考文献重写（与 docx 一致）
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

new_refs = ['%d. %s' % (n, to_vancouver(ref_map[k], k)) for n, k in enumerate(order, 1)]

shutil.copyfile(MD, str(MD) + '.bak_refs')
out = new_body + ['## 参考文献', ''] + [x + '\n' for x in new_refs] + [''] + lines[end:]
MD.write_text('\n'.join(out).replace('\n\n\n\n', '\n\n'), encoding='utf-8')
print('md 已更新')
