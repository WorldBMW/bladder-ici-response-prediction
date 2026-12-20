# -*- coding: utf-8 -*-
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(r'G:\predict\bladder-ici-response-prediction')
data = json.loads((ROOT / 'scripts' / '_fetch.json').read_text(encoding='utf-8'))
SRC = Path(data['data']['document']['content'])
DST = ROOT / 'papers' / 'manuscript_zh_revised_v2.docx'
TOKEN = 'pFDhOUUntFjH9ILQcjW0j8uCXOW'

shutil.copyfile(SRC, DST)
print('copied', DST)

res = subprocess.run(
    ['lark-cli', 'docs', '+ooxml-update', '--doc', TOKEN, '--file-path', str(SRC)],
    capture_output=True, encoding='utf-8', timeout=300,
)
print('exit', res.returncode)
print(res.stdout[:1500])
if res.stderr:
    print('stderr', res.stderr[:1500])
