# -*- coding: utf-8 -*-
"""用 NCBI E-utilities 检索 2022 年后的候选文献（标题/刊/年/DOI），供人工挑选。"""
import json, sys, time, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
UA = 'Mozilla/5.0 ref-audit'
BASE = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'

TERMS = [
    '("SPP1"[tiab] OR "osteopontin"[tiab]) AND macrophage AND ("immune checkpoint"[tiab] OR immunotherapy[tiab]) AND 2022:2026[dp]',
    '("bladder cancer"[tiab] OR "urothelial"[tiab]) AND "single-cell"[tiab] AND (resistance[tiab] OR immunotherapy[tiab]) AND 2022:2026[dp]',
    '("urothelial"[tiab]) AND "spatial transcriptomics"[tiab] AND 2022:2026[dp]',
    'deconvolution[tiab] AND ("cell composition"[tiab] OR "bulk transcriptom*"[tiab]) AND 2022:2026[dp]',
]


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    return urllib.request.urlopen(req, timeout=40).read().decode('utf-8', 'replace')


for term in TERMS:
    print('\n##########', term[:80])
    try:
        u = BASE + 'esearch.fcgi?db=pubmed&retmax=6&sort=relevance&retmode=json&term=' + urllib.parse.quote(term)
        ids = json.loads(get(u))['esearchresult']['idlist']
        if not ids:
            print('  (无结果)')
            continue
        time.sleep(0.4)
        u2 = BASE + 'esummary.fcgi?db=pubmed&retmode=json&id=' + ','.join(ids)
        s = json.loads(get(u2))['result']
        for pid in ids:
            it = s.get(pid, {})
            doi = ''
            for a in it.get('articleids', []):
                if a.get('idtype') == 'doi':
                    doi = a.get('value')
            print('  -', it.get('pubdate', '')[:4], '|', it.get('fulljournalname') or it.get('source'))
            print('    ', it.get('title', '')[:120])
            print('     DOI:', doi, '| PMID:', pid)
    except Exception as e:
        print('  ERR', e)
    time.sleep(0.6)
