# -*- coding: utf-8 -*-
"""用 Crossref 核对每条参考文献的年份、卷、页、期刊、标题。"""
import re
import json
import time
import urllib.request
import urllib.parse
from docx import Document
from docx.text.paragraph import Paragraph

DOCX = r'G:\predict\bladder-ici-response-prediction\papers\manuscript_zh_revised_v2.docx'
d = Document(DOCX)
ch = list(d.element.body)
W_P = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'
start = next(i for i, el in enumerate(ch) if el.tag == W_P and Paragraph(el, d).text.strip() == '参考文献')
refs = []
for el in ch[start + 1:]:
    if el.tag != W_P:
        continue
    t = Paragraph(el, d).text.strip()
    if t.startswith('补充材料'):
        break
    if t:
        refs.append(t)
print('条数', len(refs))

UA = {'User-Agent': 'ref-audit/1.0 (mailto:author@example.org)'}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))


rows = []
for line in refs:
    num = re.match(r'(\d+)\.', line).group(1)
    m = re.search(r'(10\.\d{4,9}/[^\s]+?)(?:\s|$)', line)
    doi = m.group(1).rstrip('.') if m else None
    item = {'num': num, 'doi': doi, 'line': line}
    if doi:
        try:
            j = get('https://api.crossref.org/works/' + urllib.parse.quote(doi))
            msg = j['message']
            yr = (msg.get('issued', {}).get('date-parts') or [[None]])[0][0]
            item.update({'cr_year': yr, 'cr_title': (msg.get('title') or [''])[0],
                         'cr_journal': (msg.get('container-title') or [''])[0],
                         'cr_vol': msg.get('volume'), 'cr_page': msg.get('page'),
                         'cr_type': msg.get('type')})
        except Exception as e:
            item['err'] = str(e)[:80]
    else:
        # 无 DOI：按标题检索
        ttl = re.search(r'\.\s(.+?)\.\s', line)
        q = urllib.parse.quote(line[:120])
        try:
            j = get('https://api.crossref.org/works?rows=3&query.bibliographic=' + q)
            cands = []
            for it in j['message']['items'][:2]:
                cands.append({'y': (it.get('issued', {}).get('date-parts') or [[None]])[0][0],
                              't': (it.get('title') or [''])[0][:60],
                              'j': (it.get('container-title') or [''])[0][:40],
                              'v': it.get('volume'), 'p': it.get('page')})
            item['cands'] = cands
        except Exception as e:
            item['err'] = str(e)[:80]
    rows.append(item)
    time.sleep(0.2)

for it in rows:
    print('\n[%s] %s' % (it['num'], it['line'][:120]))
    if it.get('doi'):
        if it.get('err'):
            print('   DOI 查询失败:', it['err'])
        else:
            print('   Crossref: %s | %s | %s | vol %s | p %s | %s' % (
                it.get('cr_year'), it.get('cr_journal'), (it.get('cr_title') or '')[:70],
                it.get('cr_vol'), it.get('cr_page'), it.get('cr_type')))
    else:
        for c in it.get('cands', []):
            print('   候选: %s | %s | %s | vol %s | p %s' % (c['y'], c['j'], c['t'], c['v'], c['p']))

json.dump(rows, open(r'G:\predict\bladder-ici-response-prediction\scripts\_crossref.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
