# -*- coding: utf-8 -*-
import re, sys, json
from docx import Document
from docx.oxml.ns import qn

path = r'G:\predict\bladder-ici-response-prediction\papers\Supplementary_Tables_zh.docx'
d = Document(path)
body = d.element.body
seq = []
pi = 0
ti = 0
for ch in body.iterchildren():
    if ch.tag == qn('w:p'):
        txt = ''.join(n.text or '' for n in ch.iter(qn('w:t')))
        style = ''
        pPr = ch.find(qn('w:pPr'))
        if pPr is not None:
            st = pPr.find(qn('w:pStyle'))
            if st is not None:
                style = st.get(qn('w:val'))
        seq.append(('P', pi, style, txt))
        pi += 1
    elif ch.tag == qn('w:tbl'):
        rows = ch.findall(qn('w:tr'))
        first = []
        if rows:
            for c in rows[0].findall(qn('w:tc')):
                first.append(''.join(n.text or '' for n in c.iter(qn('w:t'))))
        seq.append(('T', ti, '', ' | '.join(first) + '  [rows=%d]' % len(rows)))
        ti += 1

out = []
for kind, idx, style, txt in seq:
    if kind == 'T':
        out.append('TBL#%d %s' % (idx, txt))
    else:
        s = txt.strip()
        if not s:
            continue
        out.append('P%03d[%s] %s' % (idx, style, s[:160]))
open(r'G:\predict\bladder-ici-response-prediction\papers\_supp_structure.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('paras', pi, 'tables', ti)

# 括号内纯数字/逗号/连字符模式
pat = re.compile(r'[（(]\s*\d{1,3}(?:\s*[,，\-\u2013]\s*\d{1,3})*\s*[）)]')
hits = []
for kind, idx, style, txt in seq:
    if kind != 'P':
        continue
    for m in pat.finditer(txt):
        a = max(0, m.start() - 40); b = min(len(txt), m.end() + 30)
        hits.append((idx, m.group(0), txt[a:b].replace('\n', ' ')))
print('parenthetical-numeric hits:', len(hits))
for h in hits:
    print('P%03d\t%s\t...%s...' % h)
