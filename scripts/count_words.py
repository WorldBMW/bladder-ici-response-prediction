import re
p = r'G:\predict\bladder-ici-response-prediction\papers\_fulltext_dump.txt'
lines = open(p, encoding='utf-8').read().split('\n')
body, refs, abstract = [], [], []
mode = 'body'
for ln in lines:
    m = re.match(r'\[\d+\]\[([^\]]*)\]\s?(.*)$', ln)
    if not m:
        continue
    tag, text = m.group(1), m.group(2)
    if '参考文献' in text:
        mode = 'refs'
        continue
    if text.startswith('摘要'):
        mode = 'abs'
        continue
    if mode == 'abs' and text.startswith(('关键词', '1. 引言')):
        mode = 'body'
    (abstract if mode == 'abs' else refs if mode == 'refs' else body).append(text)
def han(s):
    return len(re.findall(r'[\u4e00-\u9fff]', s))
b = '\n'.join(body); a = '\n'.join(abstract); r = '\n'.join(refs)
print('正文 汉字=%d 总字符=%d ≈英文词 %d' % (han(b), len(b), han(b)*0.6))
print('摘要 汉字=%d 总字符=%d ≈英文词 %d' % (han(a), len(a), han(a)*0.6))
print('参考文献 条数≈%d' % len([x for x in refs if re.match(r'^\d+\.', x.strip())]))
