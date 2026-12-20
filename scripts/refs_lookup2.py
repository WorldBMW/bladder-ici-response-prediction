# -*- coding: utf-8 -*-
"""按 DOI 直查 Crossref，核对候选文献元数据。"""
import json, sys, time, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')

UA = 'bladder-ici-ref-audit/1.0 (mailto:noreply@example.org)'
DOIS = [
    '10.1038/s41588-018-0312-8',
    '10.1126/science.aad0095',
    '10.1093/bioinformatics/bty019',
    '10.1016/S0140-6736(20)30230-0',
    '10.1016/S1470-2045(21)00152-2',
    '10.1038/s41416-019-0706-0',
]


def get(doi):
    url = 'https://api.crossref.org/works/' + urllib.parse.quote(doi)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)['message']


for doi in DOIS:
    print('\n=====', doi)
    try:
        m = get(doi)
    except Exception as e:
        print('  ERR', e)
        time.sleep(2)
        continue
    au = m.get('author') or []
    names = ', '.join(((a.get('family') or '') + ' ' + ''.join(x[0] for x in (a.get('given') or '').replace('-', ' ').split())) for a in au[:6])
    yr = (m.get('issued', {}).get('date-parts') or [[None]])[0][0]
    print('  题  :', (m.get('title') or [''])[0][:120])
    print('  刊  :', (m.get('container-title') or [''])[0], m.get('volume'), '(%s)' % m.get('issue'), m.get('page'), yr, m.get('type'))
    print('  作者:', names, 'n=%d' % len(au))
    time.sleep(1.2)
