# -*- coding: utf-8 -*-
"""B1 可解释形态学特征提取（TSR + 核密度/形态）。
输入: data/raw/TCGA_BLCA/svs/*.svs
输出: outputs/metrics/b1_morphology_features.csv  (每例一行)
方法（缩略图级别，可复现、低内存）:
  1. tiffslide 打开 SVS，取最低可用倍率缩略图 (目标 <2000px 长边)
  2. 组织区域检测: Otsu 阈值(灰度反相) → 去背景 → 形态学闭运算 → 组织 mask
  3. HE 染色分离 (skimage rgb_separate_stains, hematoxylin 通道) → 核信号
  4. TSR: 组织内苏木精密度图(高斯模糊) → 阈值分割肿瘤(核密集)/间质(核稀疏) → TSR = 肿瘤面积/组织面积
  5. 核分割: 苏木精通道 → 局部阈值 → 距离变换 → 分水岭 → 核计数 + 形态统计
  6. 核密度 = 核数 / 组织面积(mm²，用 slide.mpp 换算)
"""
import os, sys, time, json, traceback
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SVS_DIR = ROOT / "data" / "raw" / "TCGA_BLCA" / "svs"
OUT_CSV = ROOT / "outputs" / "metrics" / "b1_morphology_features.csv"
LOG_DIR = ROOT / "outputs" / "logs"
THUMB_MAX = 1500   # 缩略图长边上限 px
GAUSS_SIGMA = 15   # TSR 密度图模糊半径
TUMOR_DENSITY_QUANTILE = 0.70  # 核密度高于组织内第70百分位判为肿瘤(跨片有偏态差异)


def get_slide(path):
    import tiffslide as ts
    return ts.TiffSlide(str(path))


def read_thumbnail(slide, max_edge=THUMB_MAX):
    """取最低可用 level 的缩略图，若仍 > max_edge 则下采样到长边=max_edge。
    保证返回图像足够小，下游组织检测/TSR/核分割不爆内存。"""
    from skimage.transform import resize
    dims = slide.level_dimensions
    # 最低分辨率 level（最后一个）
    best = len(dims) - 1
    w, h = dims[best]
    img = np.array(slide.read_region((0, 0), best, (w, h)))
    if img.ndim == 3 and img.shape[2] == 4:
        img = img[:, :, :3]  # 去 alpha
    # 若仍大于 max_edge，按比例下采样
    cur_max = max(img.shape[0], img.shape[1])
    if cur_max > max_edge:
        scale = max_edge / cur_max
        new_h = max(1, int(round(img.shape[0] * scale)))
        new_w = max(1, int(round(img.shape[1] * scale)))
        img = (resize(img.astype(float), (new_h, new_w), anti_aliasing=True,
                      preserve_range=True)).astype(img.dtype)
    return img, best


def tissue_mask(rgb):
    """组织区域 mask (去空白背景)。"""
    from skimage.color import rgb2gray
    from skimage.filters import threshold_otsu
    from scipy import ndimage as ndi
    gray = rgb2gray(rgb)
    # 背景亮(白) → 反相后组织高亮
    inv = 1.0 - gray
    try:
        t = threshold_otsu(inv)
    except Exception:
        t = 0.1
    mask = inv > t
    # 闭运算填洞 + 去小噪点
    mask = ndi.binary_closing(mask, iterations=3)
    mask = ndi.binary_fill_holes(mask)
    # 去小连通域
    lbl, n = ndi.label(mask)
    if n > 1:
        sizes = ndi.sum(mask, lbl, range(1, n + 1))
        keep = np.argmax(sizes) + 1
        mask = lbl == keep
    return mask


def hema_channel(rgb):
    """HE 染色分离，返回苏木精(核)通道 [0,1]。"""
    try:
        from skimage.color import rgb_to_hed
        hed = rgb_to_hed(rgb)
        hema = hed[:, :, 0]  # hematoxylin
    except Exception:
        # fallback: 用蓝色通道近似核染色（H&E 中苏木精偏蓝紫）
        hema = rgb[:, :, 2].astype(float) / 255.0
    hema = np.clip(hema, 0, None)
    if hema.max() > 0:
        hema = hema / hema.max()
    return hema


def compute_tsr(rgb, mask, hema):
    """返回 (tsr, thr, dens_mean, dens_cv, hema_mean, hema_std)。
    TSR = 高密度(肿瘤)面积/组织面积；同时输出连续形态特征供 Cox 分析。"""
    from skimage.filters import gaussian
    dens = gaussian(hema.astype(float), sigma=GAUSS_SIGMA, preserve_range=True)
    dens[~mask] = 0
    vals = dens[mask]
    if len(vals) == 0:
        return np.nan, np.nan, np.nan, np.nan, np.nan, np.nan
    thr = np.quantile(vals, TUMOR_DENSITY_QUANTILE)
    tumor = (dens >= thr) & mask
    tsr = tumor.sum() / max(mask.sum(), 1)
    hvals = hema[mask]
    hema_mean = float(hvals.mean())
    hema_std = float(hvals.std())
    dens_mean = float(vals.mean())
    dens_cv = float(vals.std() / vals.mean()) if vals.mean() > 0 else np.nan
    return (float(tsr), float(thr), dens_mean, dens_cv, hema_mean, hema_std)


def segment_nuclei(hema, mask):
    """分水岭核分割 → (计数, 核面积均值, 核面积标准差)。"""
    from skimage.filters import threshold_otsu, gaussian
    from skimage.segmentation import watershed
    from scipy import ndimage as ndi
    from skimage.feature import peak_local_max
    h = gaussian(hema, sigma=1.2, preserve_range=True)
    h[~mask] = 0
    try:
        t = threshold_otsu(h[mask])
    except Exception:
        return 0, np.nan, np.nan
    binary = h > t
    binary = ndi.binary_opening(binary, iterations=1)
    if binary.sum() == 0:
        return 0, np.nan, np.nan
    dist = ndi.distance_transform_edt(binary)
    coords = peak_local_max(dist, min_distance=3, labels=binary)
    if len(coords) == 0:
        return 0, np.nan, np.nan
    markers = np.zeros(dist.shape, dtype=int)
    markers[coords[:, 0], coords[:, 1]] = np.arange(1, len(coords) + 1)
    labels = watershed(-dist, markers, mask=binary)
    n_nuclei = labels.max()
    if n_nuclei == 0:
        return 0, np.nan, np.nan
    areas = ndi.sum(np.ones_like(labels), labels, range(1, n_nuclei + 1))
    return int(n_nuclei), float(areas.mean()), float(areas.std())


def pixel_area_mm2(mask, best_level, slide):
    """组织面积 mm²: 用 mpp (microns per pixel) 换算 level 0 像素尺寸，再按 level 下采样比。"""
    try:
        mpp = float(slide.properties.get("tiffslide.mpp-x") or
                    slide.properties.get("openslide.mpp-x") or 0.5)
    except Exception:
        mpp = 0.5
    if mpp <= 0:
        mpp = 0.5
    # level best 相对 level0 的下采样因子
    f = slide.level_downsamples[best_level]
    px_um = mpp * f  # 该 level 每像素微米
    area_um2 = mask.sum() * (px_um ** 2)
    return area_um2 / 1e6  # mm²


def process_one(svs_path):
    slide = get_slide(svs_path)
    try:
        rgb, best = read_thumbnail(slide)
        mask = tissue_mask(rgb)
        if mask.sum() < 100:
            return {"status": "no_tissue", "tissue_px": int(mask.sum())}
        hema = hema_channel(rgb)
        tsr, dens_thr, dens_mean, dens_cv, hema_mean, hema_std = compute_tsr(rgb, mask, hema)
        n_nuc, area_mean, area_std = segment_nuclei(hema, mask)
        area_mm2 = pixel_area_mm2(mask, best, slide)
        nuc_density = n_nuc / area_mm2 if area_mm2 > 0 else np.nan
        return {
            "status": "ok",
            "thumbnail_level": int(best),
            "thumbnail_size": f"{rgb.shape[1]}x{rgb.shape[0]}",
            "tissue_area_mm2": float(area_mm2),
            "tissue_fraction": float(mask.sum() / (rgb.shape[0] * rgb.shape[1])),
            "tsr": float(tsr),
            "dens_mean": dens_mean,
            "nuclear_density_cv": dens_cv,
            "hema_mean": hema_mean,
            "hema_std": hema_std,
            "n_nuclei": int(n_nuc),
            "nuclear_density_per_mm2": float(nuc_density),
            "nuclear_area_mean_px2": float(area_mean) if not np.isnan(area_mean) else np.nan,
            "nuclear_area_std_px2": float(area_std) if not np.isnan(area_std) else np.nan,
        }
    finally:
        try:
            slide.close()
        except Exception:
            pass


def main():
    files = sorted(SVS_DIR.glob("*.svs"))
    print(f"===== B1 形态特征提取: {len(files)} 张 SVS =====", flush=True)
    rows = []
    for i, fp in enumerate(files, 1):
        pid = fp.stem.split("-DX")[0].split(".")[0]
        # 提取 patient_id: TCGA-XX-XXXX
        parts = fp.stem.split("-")
        patient_id = "-".join(parts[:3]) if len(parts) >= 3 else fp.stem
        try:
            t0 = time.time()
            r = process_one(fp)
            r["slide_file"] = fp.name
            r["patient_id"] = patient_id
            r["elapsed_s"] = round(time.time() - t0, 1)
            print(f"[{i}/{len(files)}] {fp.name}: TSR={r.get('tsr'):.3f} "
                  f"nuc_dens={r.get('nuclear_density_per_mm2'):.0f} ({r['elapsed_s']}s) {r['status']}",
                  flush=True)
            rows.append(r)
            # 增量落盘
            pd.DataFrame(rows).to_csv(OUT_CSV, index=False)
        except Exception as e:
            print(f"[{i}/{len(files)}] {fp.name} 失败: {type(e).__name__}: {e}", flush=True)
            traceback.print_exc()
            rows.append({"slide_file": fp.name, "patient_id": patient_id,
                         "status": f"error: {type(e).__name__}", "elapsed_s": 0})
    print(f"===== 完成 {len(rows)} 张，输出 {OUT_CSV} =====", flush=True)


if __name__ == "__main__":
    main()
