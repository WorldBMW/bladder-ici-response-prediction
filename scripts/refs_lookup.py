# -*- coding: utf-8 -*-
"""按标题在 Crossref 检索候选文献，打印 top 匹配以便人工核对。"""
import json, sys, time, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')

UA = 'bladder-ici-ref-audit/1.0 (mailto:noreply@example.org)'
QUERIES = [
    'Tumor mutational load predicts survival after immunotherapy across multiple cancer types Samstein',
    'Genomic correlates of response to CTLA-4 blockade in metastatic melanoma Van Allen',
    'A model combining clinical and genomic factors to predict response to PD-1/PD-L1 blockade in advanced urothelial carcinoma Nassar',
    'Computational deconvolution of transcriptomics data from mixed cell populations Avila Cobos',
    'Atezolizumab with or without chemotherapy in metastatic urothelial cancer IMvigor130 Galsky',
    'Pembrolizumab alone or combined with chemotherapy versus chemotherapy as first-line therapy for advanced urothelial carcinoma KEYNOTE-361 Powles',
]


def q(s):
    url = 'https://api.crossref.org/works?rows=2&select=DOI,title,container-title,volume,issue,page,issued,author,type&query.bibliographic=' + urllib.parse.quote(s)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)['message']['items']


for k, s in enumerate(QUERIES, 1):
    print('\n===== Q%d: %s' % (k, s[:70]))
    try:
        for it in q(s):
            au = it.get('author') or []
            names = ', '.join(((a.get('family') or '') + ' ' + ''.join(x[0] for x in (a.get('given') or '').replace('-', ' ').split())) for a in au[:6])
            yr = (it.get('issued', {}).get('date-parts') or [[None]])[0][0]
            print('  DOI : %s' % it.get('DOI'))
            print('  题  : %s' % (it.get('title') or [''])[0][:110])
            print('  刊  : %s %s(%s):%s  %s' % ((it.get('container-title') or [''])[0], it.get('volume'), it.get('issue'), it.get('page'), yr))
            print('  作者: %s (n=%d)' % (names, len(au)))
    except Exception as e:
        print('  ERR', e)
    time.sleep(0.4)
