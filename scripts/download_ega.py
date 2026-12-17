"""EGA 受控数据一键下载（PCD4989g / IMmotion150）。

用法：
    $env:EGA_PASSWORD="你的EGA密码"
    python scripts/download_ega.py --list              # 阶段1：列授权数据集 + 目标数据集文件清单（不下载）
    python scripts/download_ega.py --dataset PCD4989g   # 阶段2：下载该队列合适的文件（表达/临床，跳过 raw BAM）

安全：密码只从环境变量读取，动态写入临时凭证文件，脚本结束即删除；.gitignore 已排除凭证文件。
下载的原始受控数据落在 data/external/<id>/（.gitignore 已排除，不会入库）。
"""
from __future__ import annotations
import argparse
import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "PCD4989g": "EGAS00001004343",   # atezolizumab 一期，mUC + mRCC，RNA-seq + 应答
    "IMmotion150": None,             # 肾癌，EGAS 号运行时从授权列表解析
}
# 下载白名单：只抓适合做转录组分析的文件，跳过原始比对大文件
SKIP_EXTS = (".bam", ".bai", ".cram", ".crai", ".vcf", ".vcf.gz", ".tbi", ".fastq", ".fastq.gz", ".fq.gz")


def _pyega_call(cred_path: str, extra_args: list) -> str:
    """调用 pyEGA3 main，捕获 stdout（-j JSON），日志写 stderr。"""
    from pyega3.pyega3 import main as pyega_main
    old = sys.argv
    sys.argv = ["pyega3", "-cf", cred_path, "-j"] + extra_args
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            pyega_main()
    except SystemExit:
        pass
    finally:
        sys.argv = old
    return buf.getvalue()


def _make_cred(user: str, password: str) -> str:
    fd, path = tempfile.mkstemp(suffix="_ega_cred.json")
    with os.fdopen(fd, "w", encoding="ascii") as f:
        json.dump({"username": user, "password": password}, f)
    return path


def _try_parse_json(text: str):
    text = text.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        return text


def stage_list(user: str, password: str):
    cred = _make_cred(user, password)
    try:
        print("=" * 70)
        print(f"[阶段1] 列授权数据集（账号 {user}）")
        out = _pyega_call(cred, ["datasets"])
        ds = _try_parse_json(out)
        print(json.dumps(ds, indent=2, ensure_ascii=False) if isinstance(ds, (list, dict)) else out)

        print("=" * 70)
        print("[阶段2] 列 PCD4989g (EGAS00001004343) 的文件清单")
        # pyEGA3 files 接受 EGAD（dataset）；先看 datasets 里的 EGAD 号
        egad = None
        if isinstance(ds, list):
            for d in ds:
                txt = json.dumps(d, ensure_ascii=False)
                if "4343" in txt or "PCD4989" in txt.upper():
                    egad = d.get("datasetId") or d.get("id") or d.get("egaDatasetId")
                    print(f"  -> 命中 PCD4989g: {json.dumps(d, ensure_ascii=False)}")
                    break
        if egad:
            out2 = _pyega_call(cred, ["files", egad])
            files = _try_parse_json(out2)
            print("--- 文件清单 ---")
            print(json.dumps(files, indent=2, ensure_ascii=False) if isinstance(files, (list, dict)) else out2)
        else:
            print("  未在授权列表中自动匹配到 PCD4989g 的 EGAD 号；请根据上面的 datasets 输出确认。")
            # 兜底：直接用 EGAS 试列文件（部分版本支持）
            for ident in ["EGAS00001004343"]:
                try:
                    out2 = _pyega_call(cred, ["files", ident])
                    print(f"  files {ident} ->", out2[:500])
                except Exception as e:
                    print(f"  files {ident} failed: {e}")
    finally:
        try:
            os.remove(cred)
        except OSError:
            pass


def stage_download(user: str, password: str, dataset: str, out_base: Path, connections: int):
    cred = _make_cred(user, password)
    out_dir = out_base / dataset
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        # 1. 列文件
        egad = TARGETS.get(dataset)
        # 先从授权列表解析真实 EGAD
        ds = _try_parse_json(_pyega_call(cred, ["datasets"]))
        real_egad = None
        if isinstance(ds, list):
            for d in ds:
                txt = json.dumps(d, ensure_ascii=False)
                if dataset.upper() in txt.upper() or (egad and egad[-6:] in txt):
                    real_egad = d.get("datasetId") or d.get("id") or d.get("egaDatasetId")
                    break
        target = real_egad or egad
        if not target:
            print(f"ERROR: 无法确定 {dataset} 的 EGAD 号，请先 --list 查看")
            return
        print(f"[下载] {dataset} -> EGAD {target} -> {out_dir}")
        files = _try_parse_json(_pyega_call(cred, ["files", target]))
        chosen = []
        if isinstance(files, list):
            for f in files:
                name = str(f.get("fileName") or f.get("name") or "")
                size = f.get("fileSize") or f.get("size") or 0
                if name.lower().endswith(SKIP_EXTS):
                    print(f"  跳过(原始大文件): {name} ({size})")
                    continue
                chosen.append((name, f.get("fileId") or f.get("id"), size))
                print(f"  选中: {name} ({size})")
        print(f"将下载 {len(chosen)} 个文件，{connections} 连接并发")
        for name, fid, size in chosen:
            print(f"  -> 下载 {name} ...")
            _pyega_call(cred, ["fetch", fid, "--output-dir", str(out_dir),
                               "--connections", str(connections)])
        print("下载完成。落地文件：")
        for p in out_dir.iterdir():
            print(f"  {p.name}  ({p.stat().st_size/1e6:.1f} MB)")
    finally:
        try:
            os.remove(cred)
        except OSError:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("EGA_USER", "baimingwei@jm360.cn"))
    ap.add_argument("--list", action="store_true", help="仅列数据集与文件清单，不下载")
    ap.add_argument("--dataset", choices=list(TARGETS.keys()), help="要下载的队列")
    ap.add_argument("--out", default=str(ROOT / "data" / "external"))
    ap.add_argument("--connections", type=int, default=4)
    args = ap.parse_args()

    password = os.environ.get("EGA_PASSWORD")
    if not password:
        print("ERROR: 请先设置环境变量 EGA_PASSWORD（你的 EGA 账号密码）。\n"
              "  PowerShell: $env:EGA_PASSWORD=\"你的密码\"\n"
              "  然后重跑本脚本。密码不会写入任何文件。")
        sys.exit(2)

    if args.list:
        stage_list(args.user, password)
    elif args.dataset:
        stage_download(args.user, password, args.dataset, Path(args.out), args.connections)
    else:
        ap.print_help()
        print("\n建议先 --list 看文件清单，再 --dataset <队列> 下载。")


if __name__ == "__main__":
    main()
