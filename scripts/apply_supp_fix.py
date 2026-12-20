# -*- coding: utf-8 -*-
"""在主稿 Canvas 上做 4 处审计修正（str_replace，串行，带版本链）。"""
import json
import shutil
import subprocess

EXE = shutil.which('lark-cli') or 'lark-cli'
TOKEN = 'yTiCOOTIHFCbQ1LWI5j0TA7oXQW'

STEPS = [
    ('表1 GSE135337 细胞数口径',
     '8 份样本 / 42,823 细胞',
     '8 份样本 / 42,823 细胞（质控后 40,346）'),
    ('清单 S7 文件名',
     '（calibration_by_model.csv）',
     '（calibration_dca_metrics.json；full_model 行）'),
    ('清单 S8 文件名',
     '（dca_calibrated.csv）',
     '（dca_net_benefit.csv）'),
    ('清单 S11 描述',
     '谱系 marker 富集评分的基因清单与相关/偏相关结果（lineage_marker_genes.csv、lineage_marker_scores.csv、lineage_program_correlation.csv）',
     '谱系 marker 富集评分的基因清单（lineage_marker_genes.csv；相关与偏相关结果见 lineage_program_correlation.csv）'),
]


def run(args):
    res = subprocess.run([EXE] + args, capture_output=True, encoding='utf-8',
                         errors='replace', timeout=300)
    try:
        data = json.loads(res.stdout)
    except Exception:
        print('  原始输出:', res.stdout[:600])
        print('  stderr:', (res.stderr or '')[:400])
        return None
    return data


rev = None
for name, pat, new in STEPS:
    args = ['docs', '+local-update', '--doc', TOKEN, '--command', 'str_replace',
            '--pattern', pat, '--content', new]
    if rev:
        args += ['--revision-id', str(rev)]
    print('>>', name)
    data = run(args)
    if not data:
        print('  失败：无 JSON 回执')
        break
    ok = data.get('ok')
    d = data.get('data') or {}
    print('  ok=%s result=%s updated=%s' % (ok, d.get('result'), d.get('updated_blocks_count')))
    if d.get('warnings'):
        print('  warnings:', d['warnings'])
    if not ok:
        print('  错误:', json.dumps(data, ensure_ascii=False)[:600])
        break
    cr = d.get('command_result') or {}
    rev = cr.get('new_revision_id') or d.get('revision_id') or rev
    print('  rev ->', rev)
