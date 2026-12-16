"""下载 OpenTME 数据集中 TCGA-BLCA 的预提取形态学特征。

数据集：Aignostics/OpenTME (Hugging Face, gated)
  https://huggingface.co/datasets/Aignostics/OpenTME
仅下载 data/bladder_cancer/combined_features/ 下的 17 个特征文件（<200MB），
不下载原片 SVS。

前置：
  1. 用机构邮箱注册 https://huggingface.co 并申请 Aignostics/OpenTME 访问，等审批通过
  2. 在 https://huggingface.co/settings/tokens 创建一个 read token
  3. 运行：python scripts/download_opentme_blca.py --token hf_xxx
     或先设环境变量 $env:HF_TOKEN="hf_xxx" 再不带 --token 运行

输出：data/raw/TCGA_BLCA/_opentme/combined_features/*.csv|xlsx
"""
import argparse
import os
import sys
from pathlib import Path

from huggingface_hub import snapshot_download

REPO_ID = "Aignostics/OpenTME"
PATTERN = "data/bladder_cancer/combined_features/*"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--token", default=os.environ.get("HF_TOKEN", ""),
                    help="Hugging Face read token (或设环境变量 HF_TOKEN)")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "data" / "raw" / "TCGA_BLCA" / "_opentme"))
    args = ap.parse_args()

    if not args.token:
        print("ERROR: 未提供 HF token。请先：")
        print("  1. 机构邮箱注册 https://huggingface.co 并申请 Aignostics/OpenTME 访问")
        print("  2. 在 https://huggingface.co/settings/tokens 创建 read token")
        print("  3. 运行本脚本加 --token hf_xxx  或  $env:HF_TOKEN=\"hf_xxx\"")
        sys.exit(1)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"下载 {REPO_ID} 的 {PATTERN} 到 {out_dir}")
    try:
        path = snapshot_download(
            repo_id=REPO_ID,
            repo_type="dataset",
            token=args.token,
            allow_patterns=[PATTERN],
            local_dir=str(out_dir),
        )
    except Exception as e:
        msg = str(e)
        if "401" in msg or "403" in msg or "Unauthorized" in msg or "gated" in msg.lower():
            print(f"访问被拒（可能未通过 OpenTME 申请或 token 无效）：{msg[:200]}")
        else:
            print(f"下载失败：{msg[:300]}")
        sys.exit(2)

    dl = Path(path) / "data" / "bladder_cancer" / "combined_features"
    files = sorted(dl.glob("*"))
    print(f"\n下载完成：{len(files)} 个文件")
    for f in files:
        print(f"  {f.name:60s} {f.stat().st_size:>12,} bytes")
    print(f"\n下一步：python scripts/convert_opentme_to_morphology.py")


if __name__ == "__main__":
    main()
