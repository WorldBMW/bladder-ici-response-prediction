# -*- coding: utf-8 -*-
"""GDC TCGA-BLCA SVS 批量下载器（代理 + 断点续传 + 重试）。
读 outputs/metrics/b1_svs_selection_50.csv，下载到 data/raw/TCGA_BLCA/svs/。
用法:
  python download_gdc_svs.py --test       # 只下载最小的 1 张，验证链路
  python download_gdc_svs.py              # 下载全部 50 张
  python download_gdc_svs.py --limit 3    # 下载前 3 张
"""
import sys, os, time, json, argparse
from pathlib import Path
import requests
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROXY = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or "http://127.0.0.1:7890"
PROXIES = {"http": PROXY, "https": PROXY}
DEST_DIR = ROOT / "data" / "raw" / "TCGA_BLCA" / "svs"
MANIFEST = ROOT / "outputs" / "metrics" / "b1_svs_selection_50.csv"
PROGRESS = ROOT / "outputs" / "logs" / "gdc_svs_progress.json"


def load_progress():
    if PROGRESS.exists():
        try:
            return json.loads(PROGRESS.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_progress(p):
    PROGRESS.parent.mkdir(parents=True, exist_ok=True)
    PROGRESS.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")


def download_one(file_id, svs_filename, expected_size, prog):
    DEST_DIR.mkdir(parents=True, exist_ok=True)
    dest = DEST_DIR / svs_filename
    if dest.exists() and dest.stat().st_size == expected_size:
        print(f"[skip] {svs_filename} 已存在且大小匹配", flush=True)
        prog[file_id] = {"status": "ok", "size": dest.stat().st_size}
        return 0
    url = f"https://api.gdc.cancer.gov/data/{file_id}"
    tmp = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, 12):
        existing = tmp.stat().st_size if tmp.exists() else 0
        headers = {}
        if existing > 0:
            headers["Range"] = f"bytes={existing}-"
        try:
            r = requests.get(url, stream=True, timeout=(30, 120),
                             headers=headers, proxies=PROXIES)
            if r.status_code == 416:
                os.replace(tmp, dest)
                print(f"[OK] {svs_filename} 完整 ({dest.stat().st_size/1e6:.1f} MB)", flush=True)
                prog[file_id] = {"status": "ok", "size": dest.stat().st_size}
                return 0
            if r.status_code not in (200, 206):
                print(f"[attempt {attempt}] {svs_filename} HTTP {r.status_code}", flush=True)
                time.sleep(4); continue
            total = int(r.headers.get("content-length", 0)) + existing
            mode = "ab" if (existing > 0 and r.status_code == 206) else "wb"
            if mode == "wb" and existing > 0:
                existing = 0
            got = existing
            last = time.time(); last_got = existing
            with open(tmp, mode) as f:
                for chunk in r.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        f.write(chunk); got += len(chunk)
                        now = time.time()
                        if now - last > 5:
                            speed = (got - last_got) / (now - last) / 1e6
                            pct = got / total * 100 if total else 0
                            print(f"  {svs_filename}: {got/1e6:.1f}/{total/1e6:.1f} MB ({pct:.0f}%) {speed:.3f} MB/s", flush=True)
                            last = now; last_got = got
            if total and got < total - 100:
                print(f"[attempt {attempt}] {svs_filename} 不完整 {got}/{total}，续传重试", flush=True)
                time.sleep(3); continue
            os.replace(tmp, dest)
            print(f"[OK] {svs_filename} 完成 ({dest.stat().st_size/1e6:.1f} MB)", flush=True)
            prog[file_id] = {"status": "ok", "size": dest.stat().st_size}
            return 0
        except Exception as e:
            print(f"[attempt {attempt}] {svs_filename} 出错: {type(e).__name__}: {str(e)[:120]}", flush=True)
            time.sleep(5)
    prog[file_id] = {"status": "fail"}
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="只下最小 1 张")
    ap.add_argument("--limit", type=int, default=0, help="只下前 N 张")
    args = ap.parse_args()

    df = pd.read_csv(MANIFEST).sort_values("file_size").reset_index(drop=True)
    if args.test:
        df = df.head(1)
    elif args.limit:
        df = df.head(args.limit)
    total_gb = df["file_size"].sum() / 1024 ** 3
    print(f"===== 下载 {len(df)} 张 SVS，总计 {total_gb:.1f} GB，代理 {PROXY} =====", flush=True)

    prog = load_progress()
    fail = 0
    t0 = time.time()
    for i, row in df.iterrows():
        if prog.get(row["gdc_file_id"], {}).get("status") == "ok":
            print(f"[{i+1}/{len(df)}] skip (已记录完成) {row['svs_filename']}", flush=True)
            continue
        print(f"[{i+1}/{len(df)}] {row['svs_filename']} ({row['file_size']/1e6:.0f} MB) stage={row.get('stage','?')}", flush=True)
        rc = download_one(row["gdc_file_id"], row["svs_filename"], int(row["file_size"]), prog)
        save_progress(prog)
        if rc:
            fail += 1
    done = sum(1 for v in prog.values() if v.get("status") == "ok")
    elapsed = (time.time() - t0) / 60
    print(f"===== 完成: 成功 {done}，失败 {fail}，耗时 {elapsed:.1f} 分钟 =====", flush=True)
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
