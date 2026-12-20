# -*- coding: utf-8 -*-
"""投稿前全文审计：章节字数、图表引用、编号连续性、过时表述。"""
import re
from pathlib import Path

MD = Path(r'G:\predict\bladder-ici-response-prediction\manuscript_zh_revised_v2.md')
text = MD.read_text(encoding='utf-8')
han = re.compile(r'[\u4e00-\u9fff]')
lines = text.split('\n')

# 章节切分
heads = [(i, ln) for i, ln in enumerate(lines) if re.match(r'^#{2,3} ', ln)]
print('=== 章节汉字数 ===')
total_body = 0
for k, (i, ln) in enumerate(heads):
    j = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
    seg = '\n'.join(lines[i:j])
    n = len(han.findall(seg))
    tag = ln.strip('# ').strip()
    if re.match(r'^(\d|摘要)', tag):
        print('  %-46s %5d 字 (约 %4d 英文词)' % (tag[:44], n, round(n * 0.6)))
    if tag.startswith(('1.', '2.', '3.', '4.', '5.')):
        total_body += n
print('  正文合计 %d 字 ≈ %d 英文词' % (total_body, round(total_body * 0.6)))

# 图表引用
print('\n=== 主图/表 引用 ===')
fig_refs = sorted({int(m) for m in re.findall(r'图\s?(\d+)', text)})
tab_refs = sorted({int(m) for m in re.findall(r'(?<!补充)表\s?(\d+)', text)})
print('  图引用编号:', fig_refs)
print('  表引用编号:', tab_refs)
print('  图片嵌入:', len(re.findall(r'!\[', text)), '个')
caps_fig = re.findall(r'!\[图\s?(\d+)\.', text)
print('  图题编号:', caps_fig)
caps_tab = re.findall(r'\*\*表\s?(\d+)\.', text)
print('  表题编号:', caps_tab)

print('\n=== 补充材料引用 ===')
s_fig = sorted({int(m) for m in re.findall(r'补充图\s?S(\d+)', text)})
s_tab = sorted({int(m) for m in re.findall(r'补充表\s?S(\d+)', text)})
print('  补充图:', s_fig)
print('  补充表:', s_tab)

print('\n=== 过时/风险表述扫描 ===')
patterns = ['图 8', '图 9', '图 10', '图 6 幅', '59,770', 'SF', 'ST1', 'DOI pending',
            '去卷积', 'deconv', '三条结论', '总之', '综上所述']
for p in patterns:
    hits = [(i + 1, ln[:80]) for i, ln in enumerate(lines) if p in ln]
    if hits:
        print('  [%s] %d 处' % (p, len(hits)))
        for ln_no, s in hits[:4]:
            print('     %d: %s' % (ln_no, s))

print('\n=== 摘要 ===')
a0 = text.index('## 摘要')
a1 = text.index('---', a0)
abs_txt = text[a0:a1]
print('  汉字 %d，约 %d 英文词' % (len(han.findall(abs_txt)), round(len(han.findall(abs_txt)) * 0.6)))

print('\n=== 局限性条目编号 ===')
for ln in lines:
    if re.match(r'^\d\. \*\*', ln):
        print('  ' + ln[:46])
