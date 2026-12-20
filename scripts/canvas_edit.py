# -*- coding: utf-8 -*-
"""在 Canvas 工作副本上直接编辑并提交，避免与客户端回写竞争。

用法：python canvas_edit.py <token> <local_mirror>
编辑内容写在本文件的 edit() 里。
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
EXE = shutil.which("lark-cli") or "lark-cli"


def fetch(token):
    res = subprocess.run([EXE, "docs", "+ooxml-fetch", "--doc", token],
                         capture_output=True, encoding="utf-8", timeout=300)
    data = json.loads(res.stdout)
    path = ((data.get("data") or {}).get("document") or {}).get("content")
    print("fetch ok", data.get("ok"), "path", path)
    return path


def drop_col(table, idx):
    tbl = table._tbl
    grid = tbl.find(qn("w:tblGrid"))
    cols = grid.findall(qn("w:gridCol"))
    grid.remove(cols[idx])
    for tr in tbl.findall(qn("w:tr")):
        tcs = tr.findall(qn("w:tc"))
        if idx < len(tcs):
            tr.remove(tcs[idx])


def edit(path):
    doc = Document(path)
    n = 0
    for t in doc.tables:
        hdr = [c.text.strip() for c in t.rows[0].cells]
        if hdr[:2] == ["队列", "策略"] and "AUPRC" in hdr:
            drop_col(t, hdr.index("AUPRC"))
            hdr2 = [c.text.strip() for c in t.rows[0].cells]
            if hdr2 and hdr2[0] == "队列":
                drop_col(t, 0)
            n += 1
            print("表 5 新表头:", [c.text.strip() for c in t.rows[0].cells])
            for r in t.rows:
                print("   ", [c.text.strip() for c in r.cells])
    if n == 0:
        print("未找到待处理的表（可能已处理）")
    doc.save(path)
    return n


def update(token, path):
    res = subprocess.run([EXE, "docs", "+ooxml-update", "--doc", token, "--file-path", path],
                         capture_output=True, encoding="utf-8", timeout=300)
    print("update exit", res.returncode)
    print(res.stdout[:800])
    if res.stderr:
        print("stderr", res.stderr[:500])
    return '"result": "success"' in res.stdout or '"ok": true' in res.stdout


if __name__ == "__main__":
    token, mirror = sys.argv[1], sys.argv[2]
    p = fetch(token)
    edit(p)
    ok = update(token, p)
    if ok:
        time.sleep(2)
        shutil.copyfile(p, mirror)
        print("已提交，并同步本地镜像:", mirror)
    else:
        print("提交未确认成功，未同步本地镜像")
