# -*- coding: utf-8 -*-
"""把参考文献作者串从「3 位 + et al.」补到 Frontiers 要求的「前 6 位 + et al.」。
以 docx 现状为 old 文本，Crossref 作者数组为 new 文本。用法：
  python scripts/fix_ref_authors.py            # dry-run
  python scripts/fix_ref_authors.py --apply    # 写入 docx + md
"""
import json, re, sys, time, os, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CR = json.load(open(os.path.join(ROOT, 'scripts/_crossref.json'), encoding='utf-8'))
CACHE = os.path.join(ROOT, 'scripts/_crossref_authors.json')
DOCX = os.path.join(ROOT, 'papers/manuscript_zh_revised_v2.docx')
MD = os.path.join(ROOT, 'manuscript_zh_revised_v2.md')

UA = 'bladder-ici-ref-audit/1.0 (mailto:noreply@example.org)'
DOI_FIX = {'19': '10.21105/joss.01317'}   # lifelines 正确 DOI（2026-12-19 已修正）
KEEP = {'17'}                             # 团体作者：Cancer Genome Atlas Research Network，保留原串


def fetch(doi):
    url = 'https://api.crossref.org/works/' + urllib.parse.quote(doi)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)['message']


def initials(given):
    if not given:
        return ''
    out = ''
    for p in re.split(r'\s+', given.strip()):
        p = p.replace('.', '')
        for s in p.split('-'):
            if s:
                out += s[0].upper()
    return out


def clean_family(f):
    # "D' agostino" -> "D'Agostino"；"van der Heijden" 保持
    f = f.strip()
    f = re.sub(r"(\w)'\s+(\w)", r"\1'\2", f)
    return f


def vancouver(authors):
    names = []
    for a in authors:
        fam = clean_family(a.get('family') or a.get('name') or '')
        if not fam:
            return None
        gv = initials(a.get('given', ''))
        sfx = (a.get('suffix') or '').strip()
        n = (fam + ' ' + gv).strip()
        if sfx:
            n += ' ' + sfx
        names.append(n)
    if not names:
        return None
    if len(names) > 6:
        return ', '.join(names[:6]) + ', et al'
    return ', '.join(names)


def fams(s, k=3):
    out = []
    for x in s.split(',')[:k]:
        x = x.strip()
        if x:
            out.append(re.sub(r"\s+", ' ', x.split()[0]).lower().replace(' ', ''))
    return out


def main():
    apply_ = '--apply' in sys.argv

    from docx import Document
    from docx.text.paragraph import Paragraph
    doc = Document(DOCX)
    kids = list(doc.element.body)
    docx_par = {}   # num -> (body_index, Paragraph)；只取「参考文献」标题之后的段落
    start = None
    for i, el in enumerate(kids):
        if el.tag.endswith('}p') and (Paragraph(el, doc).text or '').strip() == '参考文献':
            start = i
            break
    if start is None:
        sys.exit('未找到「参考文献」标题')
    for i, el in enumerate(kids[start + 1:], start=start + 1):
        if not el.tag.endswith('}p'):
            continue
        p = Paragraph(el, doc)
        m = re.match(r'^(\d+)\.\s', p.text or '')
        if m:
            docx_par.setdefault(m.group(1), (i, p))

    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}

    plan, skips = [], []
    for rec in CR:
        num = rec['num']
        doi = DOI_FIX.get(num) or (rec.get('doi') or '')
        if num in KEEP:
            skips.append((num, 'group-author 保留原串'))
            continue
        if not doi:
            skips.append((num, 'no-doi'))
            continue
        if num not in docx_par:
            skips.append((num, 'docx 未找到该编号段落'))
            continue
        i, p = docx_par[num]
        old_line = p.text.strip()
        m = re.match(r'^(\d+\.\s)(.+?)\.\s(.+)$', old_line, re.S)
        if not m:
            skips.append((num, '段落解析失败'))
            continue
        old_auth, rest = m.group(2), m.group(3)
        if doi not in cache:
            try:
                msg = fetch(doi)
                cache[doi] = msg.get('author') or []
                time.sleep(0.3)
            except Exception as e:
                skips.append((num, 'fetch-fail %s' % e))
                continue
        authors = cache[doi]
        new_auth = vancouver(authors)
        if not new_auth:
            skips.append((num, 'Crossref 无作者数组'))
            continue
        if fams(old_auth) != fams(new_auth):
            skips.append((num, '前3位不符 稿=%s CR=%s' % (fams(old_auth), fams(new_auth))))
            continue
        if old_auth.strip() == new_auth.strip():
            skips.append((num, '已一致'))
            continue
        plan.append({'num': num, 'idx': i, 'old_auth': old_auth, 'new_auth': new_auth,
                     'n': len(authors), 'rest': rest,
                     'old_line': old_line, 'new_line': m.group(1) + new_auth + '. ' + rest})

    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print('== 计划修改 %d 条，跳过 %d 条 ==' % (len(plan), len(skips)))
    for r in plan:
        print('[%s] n=%d\n    - %s\n    + %s' % (r['num'], r['n'], r['old_auth'], r['new_auth']))
    for num, why in skips:
        print('[SKIP %s] %s' % (num, why))

    if not apply_:
        print('\n(dry-run，未写入)')
        return

    # docx
    for r in plan:
        p = docx_par[r['num']][1]
        runs = p.runs
        if not runs:
            print('!! 段 %d 无 run，跳过' % r['idx'])
            continue
        runs[0].text = r['new_line']
        for rr in runs[1:]:
            rr.text = ''
    doc.save(DOCX)
    print('\ndocx 已写入 %d 条' % len(plan))

    # md
    md = open(MD, encoding='utf-8').read()
    hits = 0
    for r in plan:
        if r['old_line'] in md:
            md = md.replace(r['old_line'], r['new_line'], 1)
            hits += 1
        else:
            print('!! md 未命中 [%s]' % r['num'])
    open(MD, 'w', encoding='utf-8').write(md)
    print('md 已写入 %d 条' % hits)


if __name__ == '__main__':
    main()
