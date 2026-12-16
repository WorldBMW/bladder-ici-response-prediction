import pandas as pd
print("=== GSE328930 arm validation 结果 ===")
df = pd.read_csv("outputs/metrics/external_validation_gse328930_arm.csv")
print(df[["model","subset","n","n_responders","auc","auc_lower","auc_upper","auprc"]].to_string(index=False))

print("\n=== GSE319536 GEO FTP 文件大小 ===")
import urllib.request, re
for url in [
    "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE319nnn/GSE319536/suppl/",
]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8","replace")
        # 提取文件名和大小
        rows = re.findall(r'<a href="([^"]+)">[^<]+</a>\s*(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s+([\d,]+|-)?', html)
        total = 0
        for name, date, sz in rows:
            if name.endswith("/"): continue
            print(f"  {name:55s} {sz or '?':>12s}")
            if sz and sz.isdigit(): total += int(sz)
        print(f"  合计约: {total/1e6:.1f} MB")
    except Exception as e:
        print("  ERR", url, str(e)[:100])
