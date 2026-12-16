"""下载原始数据集到 data/raw/<id>/（多线程分块 + 断点校验）。

NCBI FTP 对单连接限速严重（~12 KB/s），故采用 HTTP Range 多线程分块并发下载
（~10x 提速），下载后按偏移拼回并以 Content-Length 校验完整性。

用法:
    python scripts/download_raw.py            # 下载清单中全部
    python scripts/download_raw.py GSE176307  # 仅指定队列
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# 项目根（脚本位于 <root>/scripts/）
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
FTP = "https://ftp.ncbi.nlm.nih.gov/geo/series"

CURL = shutil.which("curl.exe") or shutil.which("curl")
WORKERS = 4        # 并发分块数（media.githubusercontent.com 对 HTTP/2 并发不稳定，降为 4 + 强制 HTTP/1.1）
SMALL_FILE = 2_000_000  # < 2MB 走单连接，避免小文件分块出错

# GEO: id -> (prefix_dir, [filenames])
GEO_FILES = {
    "GSE176307": ("GSE176nnn", [
        "matrix/GSE176307_series_matrix.txt.gz",
        "suppl/GSE176307_salmon_tpm_gene.matrix.tsv.gz",
        "suppl/GSE176307_BACI_Omniseq_Sample_Name_Key_submitted_GEO_v2.csv.gz",
    ]),
    "GSE78220": ("GSE78nnn", [
        "matrix/GSE78220_series_matrix.txt.gz",
        "suppl/GSE78220_PatientFPKM.xlsx",
    ]),
    "GSE32894": ("GSE32nnn", [
        "matrix/GSE32894_series_matrix.txt.gz",
    ]),
    "GSE223971": ("GSE223nnn", [
        "matrix/GSE223971_series_matrix.txt.gz",
        "suppl/GSE223971_TPM_matrix.csv.gz",
    ]),
    "GSE135337": ("GSE135nnn", [  # 单细胞参考图谱（RAW.tar，~100MB）
        "matrix/GSE135337_series_matrix.txt.gz",
        "suppl/GSE135337_RAW.tar",
    ]),
    "GSE171351": ("GSE171nnn", [  # 空间转录组 Visium（combined h5ad，~49MB）
        "matrix/GSE171351_series_matrix.txt.gz",
        "suppl/GSE171351_combined_visium.h5ad.gz",
    ]),
}

# 非 GEO 源：name -> [(url, dest_filename), ...]，落盘到 data/raw/<name>/
EXTRA_FILES = {
    "IMvigor210": [
        ("http://research-pub.gene.com/IMvigor210CoreBiologies/packageVersions/"
         "IMvigor210CoreBiologies_1.0.1.tar.gz",
         "IMvigor210CoreBiologies_1.0.1.tar.gz"),
    ],
    "UC_GENOME": [  # cBioPortal 研究 blca_bcan_hcrn_2022（Git LFS 真实内容）
        ("https://media.githubusercontent.com/media/cBioPortal/datahub/master/"
         "public/blca_bcan_hcrn_2022/data_RNA_Seq_v2_mRNA_median_Zscores.txt",
         "data_RNA_Seq_v2_mRNA_median_Zscores.txt"),
        ("https://media.githubusercontent.com/media/cBioPortal/datahub/master/"
         "public/blca_bcan_hcrn_2022/data_clinical_patient.txt",
         "data_clinical_patient.txt"),
        ("https://media.githubusercontent.com/media/cBioPortal/datahub/master/"
         "public/blca_bcan_hcrn_2022/data_clinical_sample.txt",
         "data_clinical_sample.txt"),
    ],
    "TCGA_BLCA": [  # cBioPortal 研究 blca_tcga：表达 + 临床 + 突变（WSI/形态学需另行从 GDC/TCIA 获取）
        ("https://media.githubusercontent.com/media/cBioPortal/datahub/master/"
         "public/blca_tcga/data_mrna_seq_v2_rsem.txt",
         "data_mrna_seq_v2_rsem.txt"),
        ("https://media.githubusercontent.com/media/cBioPortal/datahub/master/"
         "public/blca_tcga/data_clinical_patient.txt",
         "data_clinical_patient.txt"),
        ("https://media.githubusercontent.com/media/cBioPortal/datahub/master/"
         "public/blca_tcga/data_clinical_sample.txt",
         "data_clinical_sample.txt"),
        ("https://media.githubusercontent.com/media/cBioPortal/datahub/master/"
         "public/blca_tcga/data_mutations.txt",
         "data_mutations.txt"),
    ],
}

SUBDIR_OVERRIDE = {"GSE135337": "scRNA", "GSE171351": "spatial"}


def _content_length(url: str) -> int:
    """取完整 Content-Length（纯 HEAD；优先 Content-Range 的完整大小）。"""
    p = subprocess.run(
        [CURL, "-sI", "--http1.1", "-L", "--ssl-no-revoke", "--connect-timeout", "30", "--max-time", "120",
         "-A", "Mozilla/5.0", url],
        capture_output=True, text=True)
    full = 0
    for line in p.stdout.splitlines():
        low = line.lower()
        if low.startswith("content-range:"):
            # 形如 bytes 0-0/2813194
            try:
                full = int(line.rsplit("/", 1)[1].strip())
            except Exception:
                pass
        elif low.startswith("content-length:"):
            try:
                full = int(line.split(":", 1)[1].strip())
            except Exception:
                pass
    return full


def _fetch_range(url: str, start: int, end: int, part: str) -> None:
    expected = end - start + 1
    for attempt in range(8):
        p = subprocess.run(
            [CURL, "-s", "--http1.1", "--ssl-no-revoke", "--connect-timeout", "30", "--max-time", "600",
             "-A", "Mozilla/5.0", "-r", f"{start}-{end}", "-o", part, url],
            capture_output=True, text=True)
        if os.path.exists(part) and os.path.getsize(part) == expected:
            return
        if os.path.exists(part) and os.path.getsize(part) == 0:
            os.remove(part)
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"chunk incomplete: {part} "
                       f"(got {os.path.getsize(part) if os.path.exists(part) else 0}/{expected})")


def download(url: str, dest: Path, workers: int = WORKERS) -> bool:
    """多线程分块下载；已存在且大小正确则跳过。"""
    if not CURL:
        raise RuntimeError("未找到 curl.exe")
    dest.parent.mkdir(parents=True, exist_ok=True)

    # media.githubusercontent.com（GitHub LFS）对并发 range 请求极不稳定，
    # 实测会把部分连接限速挂起；而小 range 单连接稳定（~150+ KB/s）。
    # 故对该源：workers=1 + 每块 4MB 顺序下载；完整单连接下载反而会中途挂起。
    if "media.githubusercontent.com" in url:
        workers = 1

    size = _content_length(url)
    if dest.exists() and size and dest.stat().st_size == size:
        print(f"  skip (complete)  {dest.name}  ({size/1e6:.1f} MB)")
        return True

    if size <= 0 or size <= SMALL_FILE:
        # 小文件或无法获知大小：单连接下载（已知大小时校验字节数）
        tag = "single" if size > 0 else "fallback single"
        for attempt in range(6):
            p = subprocess.run(
                [CURL, "--http1.1", "-L", "--fail", "--ssl-no-revoke", "--connect-timeout", "30", "--max-time", "600",
                 "--retry", "3", "--retry-all-errors", "-A", "Mozilla/5.0", "-o", str(dest), url],
                capture_output=True, text=True)
            got = dest.stat().st_size if dest.exists() else 0
            if (size == 0 and got > 0) or got == size:
                print(f"  OK  {dest.name}  ({got/1e6:.1f} MB)  [{tag}]")
                return True
            if dest.exists() and got == 0:
                dest.unlink()
            time.sleep(3 * (attempt + 1))
        print(f"  FAIL  {dest.name}  (got {dest.stat().st_size if dest.exists() else 0}/{size/1e6:.1f} MB)")
        return False

    # 清理可能残留的 part
    for f in dest.parent.glob(dest.name + ".part*"):
        f.unlink()

    # 分块：多线程（NCBI）按 workers 均分；单连接（GitHub）固定每块 4MB 顺序下，更抗卡。
    chunk = 4 * 1024 * 1024 if workers == 1 else max(1, size // workers)
    ranges = []
    i = 0
    s = 0
    while s < size:
        e = min(s + chunk - 1, size - 1)
        ranges.append((s, e, str(dest) + f".part{i}"))
        s = e + 1
        i += 1

    t0 = time.time()
    try:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(lambda r: _fetch_range(url, r[0], r[1], r[2]), ranges))
    except Exception as e:
        print(f"  FAIL {dest.name}: {e}")
        for f in dest.parent.glob(dest.name + ".part*"):
            f.unlink(missing_ok=True)
        return False

    # 拼回
    with open(dest, "wb") as out:
        for _, _, part in sorted(ranges, key=lambda r: r[0]):
            with open(part, "rb") as f:
                out.write(f.read())
    for _, _, part in ranges:
        os.remove(part)

    got = dest.stat().st_size
    dt = time.time() - t0
    status = "OK" if got == size else "SIZE-MISMATCH"
    print(f"  {status}  {dest.name}  {got/1e6:.1f}/{size/1e6:.1f} MB  "
          f"({got/dt/1024:.0f} KB/s, {dt:.0f}s)")
    return got == size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*", help="只下载指定队列（默认全部）")
    args = ap.parse_args()
    targets = set(args.ids) if args.ids else None

    ok, fail = 0, 0

    for gse, (prefix, files) in GEO_FILES.items():
        if targets and gse not in targets:
            continue
        sub = SUBDIR_OVERRIDE.get(gse, gse)
        out_dir = RAW / sub
        print(f"\n=== {gse} -> {out_dir.relative_to(ROOT)} ===")
        for rel in files:
            url = f"{FTP}/{prefix}/{gse}/{rel}"
            if download(url, out_dir / Path(rel).name):
                ok += 1
            else:
                fail += 1

    for name, entries in EXTRA_FILES.items():
        if targets and name not in targets:
            continue
        out_dir = RAW / name
        print(f"\n=== {name} -> {out_dir.relative_to(ROOT)} ===")
        for url, fname in entries:
            if download(url, out_dir / fname):
                ok += 1
            else:
                fail += 1

    print(f"\n完成: 成功 {ok}, 失败 {fail}")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
