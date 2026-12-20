# -*- coding: utf-8 -*-
import json
import shutil
import subprocess
import sys

TOKEN = 'pFDhOUUntFjH9ILQcjW0j8uCXOW'
EXE = shutil.which('lark-cli') or 'lark-cli'

res = subprocess.run(
    [EXE, 'docs', '+ooxml-fetch', '--doc', TOKEN],
    capture_output=True, encoding='utf-8', timeout=300,
)
print('exit', res.returncode)
if res.stderr:
    print('stderr:', res.stderr[:2000])
try:
    data = json.loads(res.stdout)
except Exception:
    print(res.stdout[:3000])
    sys.exit(1)

ok = data.get('ok')
print('ok', ok)
doc = (data.get('data') or {}).get('document') or {}
cr = (data.get('data') or {}).get('command_result') or {}
print('content', doc.get('content'))
print('mode', cr.get('document_mode'))
print('user', cr.get('current_user'))
with open('scripts/_fetch.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False)
