# -*- coding: utf-8 -*-
"""
울산 고라니 로드킬 KDE 핫스팟 시각화
- 입력: 03_울산_차선_피복도.csv
- 출력: 04_울산_KDE_히트맵.png
"""
import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from scipy.stats import gaussian_kde

sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(r"C:\Users\user2211\Desktop\산림청ai2026")
CSV_PATH = BASE / "03_울산_차선_피복도.csv"
OUT_PATH = BASE / "04_울산_KDE_히트맵.png"

# 울산권역 밖(대구 등) 제외
EXCLUDE_OUTSIDE_ULSAN = True
ULSAN_LAT_RANGE = (35.30, 35.75)
ULSAN_LON_RANGE = (129.00, 129.50)

BW_METHOD = 0.03  # 충남과 동일, 대략 1.5km bandwidth


def setup_korean_font():
    font_path = Path("C:/Windows/Fonts/malgun.ttf")
    if font_path.exists():
        font_prop = font_manager.FontProperties(fname=str(font_path))
        plt.rcParams["font.family"] = font_prop.get_name()
    plt.rcParams["axes.unicode_minus"] = False


def load_points():
    lats, lngs = [], []
    skipped = 0

    with open(CSV_PATH, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            lat = float(row["구조위도"])
            lng = float(row["구조경도"])

            if EXCLUDE_OUTSIDE_ULSAN:
                if not (ULSAN_LAT_RANGE[0] <= lat <= ULSAN_LAT_RANGE[1]):
                    skipped += 1
                    continue
                if not (ULSAN_LON_RANGE[0] <= lng <= ULSAN_LON_RANGE[1]):
                    skipped += 1
                    continue

            lats.append(lat)
            lngs.append(lng)

    if skipped:
        print(f"  울산 권역 밖 제외: {skipped}건")

    return np.array(lats), np.array(lngs)


def main():
    setup_korean_font()

    print("=== 1. 데이터 로드 ===")
    lats, lngs = load_points()
    print(f"  분석 포인트: {len(lats)}건")

    if len(lats) < 2:
        raise ValueError("KDE에 필요한 최소 포인트(2건)가 없습니다.")

    print("=== 2. KDE 수행 ===")
    lat_km = lats * 111.32
    lng_km = lngs * 111.32 * np.cos(np.radians(np.mean(lats)))
    coords_km = np.vstack([lng_km, lat_km])
    kde = gaussian_kde(coords_km, bw_method=BW_METHOD)

    margin = 0.05
    x_min, x_max = lngs.min() - margin, lngs.max() + margin
    y_min, y_max = lats.min() - margin, lats.max() + margin

    grid_x = np.linspace(x_min, x_max, 500)
    grid_y = np.linspace(y_min, y_max, 500)
    xx, yy = np.meshgrid(grid_x, grid_y)

    xx_km = xx * 111.32 * np.cos(np.radians(np.mean(lats)))
    yy_km = yy * 111.32
    grid_coords_km = np.vstack([xx_km.ravel(), yy_km.ravel()])
    zz = kde(grid_coords_km).reshape(xx.shape)

    print("=== 3. 시각화 저장 ===")
    fig, ax = plt.subplots(figsize=(14, 12))

    contour = ax.contourf(xx, yy, zz, levels=30, cmap="YlOrRd", alpha=0.8)
    ax.scatter(lngs, lats, c="black", s=5, alpha=0.4, zorder=5)

    plt.colorbar(contour, ax=ax, shrink=0.7, label="로드킬 밀도")
    ax.set_xlabel("경도", fontsize=12)
    ax.set_ylabel("위도", fontsize=12)
    ax.set_title(
        "울산 고라니 로드킬 KDE 핫스팟 분석 (반경 ~1.5km)",
        fontsize=15,
        fontweight="bold",
    )
    ax.set_aspect("equal")

    plt.tight_layout()
    plt.savefig(OUT_PATH, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"  저장: {OUT_PATH}")

    print("\n=== KDE 밀도 피크 상위 10개 ===")
    flat_idx = np.argsort(zz.ravel())[::-1]
    peaks = []
    min_dist_deg = 0.015

    for idx in flat_idx:
        py, px = divmod(idx, zz.shape[1])
        peak_lng, peak_lat = grid_x[px], grid_y[py]

        too_close = any(
            np.sqrt((peak_lat - p[0]) ** 2 + (peak_lng - p[1]) ** 2) < min_dist_deg
            for p in peaks
        )
        if too_close:
            continue

        peaks.append((peak_lat, peak_lng, zz[py, px]))
        if len(peaks) >= 10:
            break

    for i, (lat, lng, density) in enumerate(peaks, start=1):
        print(f"  {i}. ({lat:.4f}, {lng:.4f}) 밀도={density:.6f}")


if __name__ == "__main__":
    main()