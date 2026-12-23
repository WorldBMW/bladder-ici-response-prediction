# -*- coding: utf-8 -*-
"""Phase 1: StarDist 精确核分割（20x 分块），替代缩略图近似。
依赖: torch + stardist (2D_versatile_he 预训练权重)
输入: data/raw/TCGA_BLCA/svs/*.svs
输出: outputs/metrics/b1_nuclei_stardist.csv  (每例核计数/密度/形态统计)
策略: 先在缩略图上检测组织 mask，再在 20x 下只对组织区域的 tile 做 StarDist，省算力。
"""
from __future__ import annotations
import os, sys, time, json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SVS_DIR = ROOT / "data" / "raw" / "TCGA_BLCA" / "svs"
OUT_CSV = ROOT / "outputs" / "metrics" / "b1_nuclei_stardist.csv"

TILE = 2048          # 20x 下分块大小 px
OVERLAP = 64
THUMB_MAX = 1500
# 目标工作倍率：选 level whose 每像素 ~0.5um (20x)；若 SVS 无 20x 则用最接近的
TARGET_MPP = 0.50


def get_slide(path):
    import tiffslide as ts
    return ts.TiffSlide(str(path))


def tissue_mask_thumb(slide):
    """缩略图级别组织 mask（与 extract_morphology_features 同口径）。"""
    from skimage.color import rgb2gray
    from skimage.filters import threshold_otsu
    from skimage.transform import resize
    from scipy import ndimage as ndi
    dims = slide.level_dimensions
    best = len(dims) - 1
    w, h = dims[best]
    img = np.array(slide.read_region((0, 0), best, (w, h)))
    if img.ndim == 3 and img.shape[2] == 4:
        img = img[:, :, :3]
    cur_max = max(img.shape[0], img.shape[1])
    if cur_max > THUMB_MAX:
        sc = THUMB_MAX / cur_max
        nh, nw = max(1, int(img.shape[0]*sc)), max(1, int(img.shape[1]*sc))
        img = resize(img.astype(float), (nh, nw), anti_aliasing=True, preserve_range=True).astype(img.dtype)
    gray = rgb2gray(img)
    inv = 1.0 - gray
    try:
        t = threshold_otsu(inv)
    except Exception:
        t = 0.1
    mask = inv > t
    mask = ndi.binary_closing(mask, iterations=3)
    mask = ndi.binary_fill_holes(mask)
    lbl, n = ndi.label(mask)
    if n > 1:
        sizes = ndi.sum(mask, lbl, range(1, n+1))
        mask = lbl == (np.argmax(sizes)+1)
    return mask, img.shape, best


def select_work_level(slide):
    """选最接近 TARGET_MPP 的 level。"""
    try:
        mpp0 = float(slide.properties.get("tiffslide.mpp-x") or
                     slide.properties.get("openslide.mpp-x") or 0.5)
    except Exception:
        mpp0 = 0.5
    if mpp0 <= 0:
        mpp0 = 0.5
    dims = slide.level_dimensions
    downs = slide.level_downsamples
    best = 0
    best_err = 1e9
    for i, (w, h) in enumerate(dims):
        mpp = mpp0 * downs[i]
        err = abs(mpp - TARGET_MPP)
        if err < best_err:
            best_err = err; best = i
    return best, mpp0 * downs[best]


def stardist_model():
    from stardist.models import StarDist2D
    return StarDist2D.from_pretrained("2D_versatile_he")


def process_tile(model, tile_rgb):
    """对一个 tile 做 StarDist，返回 (核数, 核面积列表)。"""
    from stardist.geometry import _shapes_to_coord
    import tensorflow as tf  # noqa - stardist 可能用 keras
    labels, details = model.predict_instances(tile_rgb, n_tiles=(4, 4, 1))
    n = int(labels.max())
    if n == 0:
        return 0, []
    from scipy import ndimage as ndi
    areas = ndi.sum(np.ones_like(labels), labels, range(1, n+1))
    return n, areas.tolist()


def process_one(svs_path, model, work_level, work_mpp):
    slide = get_slide(svs_path)
    try:
        tmask, thumb_shape, thumb_level = tissue_mask_thumb(slide)
        if tmask.sum() < 100:
            return {"status": "no_tissue"}
        # 缩略图 → work level 坐标映射
        thumb_h, thumb_w = thumb_shape[:2]
        work_w, work_h = slide.level_dimensions[work_level]
        sx = work_w / thumb_w
        sy = work_h / thumb_h
        # 把组织 mask 上采样到 work level 尺寸（下采样网格加速，不做全分辨率）
        from skimage.transform import resize as skresize
        # 降采样组织 mask 到粗网格，用于快速判断 tile 是否含组织
        GRID = 64
        mask_coarse = skresize(tmask.astype(float), (GRID, GRID), preserve_range=True, anti_aliasing=False) > 0.3

        px_per_tile_x = TILE
        px_per_tile_y = TILE
        total_nuclei = 0
        area_list = []
        tissue_tiles = 0
        t0 = time.time()
        for ty in range(0, work_h, TILE - OVERLAP):
            for tx in range(0, work_w, TILE - OVERLAP):
                # 该 tile 中心在粗网格是否组织
                cx = int((tx + TILE/2) / work_w * GRID)
                cy = int((ty + TILE/2) / work_h * GRID)
                if not (0 <= cx < GRID and 0 <= cy < GRID and mask_coarse[cy, cx]):
                    continue
                tw = min(TILE, work_w - tx)
                th = min(TILE, work_h - ty)
                tile = np.array(slide.read_region((int(tx*slide.level_downsamples[work_level]),
                                                   int(ty*slide.level_downsamples[work_level])),
                                                  work_level, (int(tw), int(th))))
                if tile.ndim == 3 and tile.shape[2] == 4:
                    tile = tile[:, :, :3]
                if tile.size == 0:
                    continue
                tissue_tiles += 1
                n, areas = process_tile(model, tile)
                total_nuclei += n
                area_list.extend(areas)
        elapsed = time.time() - t0
        # 组织面积 mm²：用缩略图组织像素比例 × 全片面积
        full_area_mm2 = (work_w * work_h * work_mpp**2) / 1e6
        tissue_frac = float(tmask.sum() / (thumb_h * thumb_w))
        tissue_mm2 = full_area_mm2 * tissue_frac
        nuc_density = total_nuclei / tissue_mm2 if tissue_mm2 > 0 else np.nan
        arr = np.array(area_list) if area_list else np.array([0])
        return {
            "status": "ok",
            "work_level": int(work_level),
            "work_mpp": round(work_mpp, 4),
            "work_size": f"{work_w}x{work_h}",
            "tissue_tiles": tissue_tiles,
            "tissue_area_mm2": round(tissue_mm2, 3),
            "tissue_fraction": round(tissue_frac, 4),
            "n_nuclei_stardist": total_nuclei,
            "nuclear_density_per_mm2": round(float(nuc_density), 1),
            "nuclear_area_mean_px2": round(float(arr.mean()), 1),
            "nuclear_area_std_px2": round(float(arr.std()), 1),
            "elapsed_s": round(elapsed, 1),
        }
    finally:
        try: slide.close()
        except: pass


def main():
    files = sorted(SVS_DIR.glob("*.svs"))
    print(f"===== StarDist 精确核分割: {len(files)} 张 =====", flush=True)
    print("加载 StarDist 2D_versatile_he ...", flush=True)
    model = stardist_model()
    print("模型加载完成", flush=True)
    rows = []
    # 用第一张探测 work level
    slide0 = get_slide(files[0])
    try:
        wl, wm = select_work_level(slide0)
        print(f"work_level={wl} mpp={wm:.3f}", flush=True)
    finally:
        slide0.close()
    for i, fp in enumerate(files, 1):
        parts = fp.stem.split("-")
        pid = "-".join(parts[:3]) if len(parts) >= 3 else fp.stem
        try:
            r = process_one(fp, model, wl, wm)
            r["slide_file"] = fp.name; r["patient_id"] = pid
            print(f"[{i}/{len(files)}] {fp.name}: nuc={r.get('n_nuclei_stardist')} "
                  f"density={r.get('nuclear_density_per_mm2')} ({r.get('elapsed_s')}s) {r['status']}", flush=True)
            rows.append(r)
            pd.DataFrame(rows).to_csv(OUT_CSV, index=False)
        except Exception as e:
            print(f"[{i}/{len(files)}] {fp.name} 失败: {type(e).__name__}: {e}", flush=True)
            rows.append({"slide_file": fp.name, "patient_id": pid, "status": f"error:{type(e).__name__}"})
    print(f"===== 完成 {len(rows)} 张 → {OUT_CSV} =====", flush=True)


if __name__ == "__main__":
    main()
