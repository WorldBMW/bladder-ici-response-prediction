"""解码 IMPRES 官方 CPall.mat + FEATS.mat（base64 来自 GitHub API），
重建权威 15 基因对。无需联网。"""
import base64, os, tempfile
import numpy as np
import scipy.io as sio

FEATS_B64 = ("TUFUTEFCIDUuMCBNQVQtZmlsZSwgUGxhdGZvcm06IE1BQ0k2NCwgQ3JlYXRl\n"
"ZCBvbjogTW9uIE5vdiAxMyAxNDo1NzoxMCAyMDE3ICAgICAgICAgICAgICAg\n"
"ICAgICAgICAgICAgICAgICAgICAgICAgICAAAAAAAAAAAAABSU0PAAAASwAA\n"
"AHic42NgYIgAYjYg5oDSIMAK5fMDMSMUg8TcXB1DgoE0CxDLAbE8gy1DA8MU\n"
"hpUMbxneMqoymTPZM0UzxTFlM3UxHWNiYAAA9nwJRg==")

CPALL_B64 = ("TUFUTEFCIDUuMCBNQVQtZmlsZSwgUGxhdGZvcm06IE1BQ0k2NCwgQ3JlYXRl\n"
"ZCBvbjogTW9uIE5vdiAxMyAxNDowMTozMyAyMDE3ICAgICAgICAgICAgICAg\n"
"ICAgICAgICAgICAgICAgICAgICAgICAgICAAAAAAAAAAAAABSU0PAAAAAwEA\n"
"AHicpdTdCoIwFADgI5V2FT1AD7EtK72cs0xYJUu676arIOipe4yOOQmln3EU\n"
"h5zBt53tuE0A4OED4AtjbB7Uz8jGM9vn2T5VnK9X/E6wMXi7Ycd5tq8Zb4pR\n"
"UmpZueiPG7dcHSvObvfLInTxo45/5Z0Kxmze/3zQ8UHjDSetG+2qR96r0DHv\n"
"b34JtHqhjWguZDQXUd2SXNe1VHLH6fuL/7RrffyOr+KtPCkjaPXJ0wOn5p1r\n"
"YRKgzatlNqfOW6Qq5Y779ekeeHmdCZe8By0/gOJkyHVGq4Vj3p98mWd52WPd\n"
"5X5jjhvudP/98BH1nNQ+JN+ftY/J5wR9NX0/HwM8AdsiOZY=")

tmp = os.path.join(tempfile.gettempdir(), "impres_ref")
os.makedirs(tmp, exist_ok=True)
for name, b64 in [("FEATS", FEATS_B64), ("CPall", CPALL_B64)]:
    raw = base64.b64decode(b64)
    open(os.path.join(tmp, f"{name}.mat"), "wb").write(raw)
    print(f"{name}: {len(raw)} bytes written")

def cell_to_list(arr):
    arr = np.asarray(arr)
    out = []
    for x in arr.flatten():
        if isinstance(x, np.ndarray):
            try:
                out.append("".join(chr(int(c)) for c in x.flatten()))
            except Exception:
                out.append(str(x).strip())
        else:
            out.append(str(x).strip())
    return out

CP = sio.loadmat(os.path.join(tmp, "CPall.mat"))
FE = sio.loadmat(os.path.join(tmp, "FEATS.mat"))
print("CPall keys:", [k for k in CP if not k.startswith("__")])
print("FEATS keys:", [k for k in FE if not k.startswith("__")])

cp_genes = None
for k, v in CP.items():
    if not k.startswith("__"):
        cp_genes = cell_to_list(v)
print("\nCPall genes (n=%d):" % len(cp_genes))
for i, g in enumerate(cp_genes, 1):
    print(f"  {i:2d}. {g}")

fe = None
for k, v in FE.items():
    if not k.startswith("__"):
        fe = np.asarray(v).flatten()
fe_idx = [int(x) for x in fe]
print("\nFEATS selected indices (1-based, n=%d):" % len(fe_idx), fe_idx)

# 按 getIMPRESRAT.m / classifyImmuneCOMP.m 顺序重建所有配对
a = cp_genes
n = len(a)
pairs = []
for i in range(n - 1):
    for j in range(i + 1, n):
        pairs.append((a[j], a[i]))
for i in range(n - 1):
    for j in range(i + 1, n):
        pairs.append((a[i], a[j]))
print("total candidate pairs:", len(pairs))

sel = [pairs[idx - 1] for idx in fe_idx]
print("\n=== IMPRES 权威 15 基因对（score = mean(GE_g1/GE_g2)）===")
out = []
for k, (g1, g2) in enumerate(sel, 1):
    print(f"{k:2d}. {g1} / {g2}")
    out.append(f"{g1}\t{g2}")

with open(os.path.join(tmp, "impres_pairs.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(out) + "\n")
print("\nsaved:", os.path.join(tmp, "impres_pairs.txt"))
