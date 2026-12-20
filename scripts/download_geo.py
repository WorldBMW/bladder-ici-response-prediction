# -*- coding: utf-8 -*-
"""带代理 + 断点续传 + 重试的下载脚本。
用法: python download_geo.py <url> <dest>
代理: 读环境 HTTP_PROXY/HTTPS_PROXY，否则用系统代理 127.0.0.1:7890。
"""
import sys, os, time
from pathlib import Path
import requests

PROXY = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or "http://127.0.0.1:7890"
PROXIES = {"http": PROXY, "https": PROXY}


def download(url, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"[proxy] {PROXY}  -> {dest.name}", flush=True)
    for attempt in range(1, 8):
        existing = tmp.stat().st_size if tmp.exists() else 0
        headers = {}
        if existing > 0:
            headers["Range"] = f"bytes={existing}-"
        try:
            r = requests.get(url, stream=True, timeout=(20, 60),
                             headers=headers, proxies=PROXIES)
            if r.status_code == 416:  # Range 不满足，文件已完整
                os.replace(tmp, dest)
                print(f"[OK] {dest.name} 完整 ({dest.stat().st_size/1e6:.1f} MB)", flush=True)
                return 0
            if r.status_code not in (200, 206):
                print(f"[attempt {attempt}] HTTP {r.status_code}", flush=True)
                time.sleep(3); continue
            total = int(r.headers.get("content-length", 0)) + existing
            mode = "ab" if (existing > 0 and r.status_code == 206) else "wb"
            if mode == "wb" and existing > 0:
                existing = 0
            got = existing
            last = time.time(); last_got = existing
            with open(tmp, mode) as f:
                for chunk in r.iter_content(chunk_size=1024*256):
                    if chunk:
                        f.write(chunk); got += len(chunk)
                        now = time.time()
                        if now - last > 4:
                            speed = (got - last_got) / (now - last) / 1e6
                            pct = got / total * 100 if total else 0
                            print(f"  {dest.name}: {got/1e6:.1f}/{total/1e6:.1f} MB ({pct:.0f}%) {speed:.2f} MB/s", flush=True)
                            last = now; last_got = got
            if total and got < total - 100:
                print(f"[attempt {attempt}] 不完整 {got}/{total}，重试", flush=True)
                time.sleep(2); continue
            os.replace(tmp, dest)
            print(f"[OK] {dest.name} 下载完成 ({dest.stat().st_size/1e6:.1f} MB)", flush=True)
            return 0
        except Exception as e:
            print(f"[attempt {attempt}] {dest.name} 出错: {type(e).__name__}: {e}", flush=True)
            time.sleep(4)
    print(f"[FAIL] {dest.name} 多次失败", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(download(sys.argv[1], sys.argv[2]))
