# -*- coding: utf-8 -*-
"""Canvas DOCX 通用工具：
  python canvas_doc.py fetch <token>
  python canvas_doc.py push  <token> <本地docx>
push 流程：先取回工作副本 → 用本地成品覆盖工作副本 → 提交该副本。
"""
import json
import shutil
import subprocess
import sys

EXE = shutil.which('lark-cli') or 'lark-cli'


def fetch(token):
    res = subprocess.run([EXE, 'docs', '+ooxml-fetch', '--doc', token],
                         capture_output=True, encoding='utf-8', timeout=300)
    if res.stderr:
        print('stderr:', res.stderr[:800])
    try:
        data = json.loads(res.stdout)
    except Exception:
        print(res.stdout[:2000])
        return None
    doc = (data.get('data') or {}).get('document') or {}
    cr = (data.get('data') or {}).get('command_result') or {}
    path = doc.get('content')
    print('ok', data.get('ok'), '| mode', cr.get('document_mode'), '| path', path)
    if path:
        with open('scripts/_canvas_last.json', 'w', encoding='utf-8') as f:
            json.dump({'token': token, 'path': path}, f, ensure_ascii=False)
    return path


def push(token, local):
    path = fetch(token)
    if not path:
        print('取回失败，未提交')
        return
    shutil.copyfile(local, path)
    print('已把本地成品写入工作副本:', local, '->', path)
    res = subprocess.run([EXE, 'docs', '+ooxml-update', '--doc', token, '--file-path', path],
                         capture_output=True, encoding='utf-8', timeout=300)
    print('exit', res.returncode)
    print(res.stdout[:1200])
    if res.stderr:
        print('stderr', res.stderr[:800])


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    cmd, token = sys.argv[1], sys.argv[2]
    if cmd == 'fetch':
        fetch(token)
    else:
        push(token, sys.argv[3])
