# -*- coding: utf-8 -*-
"""
울산 고라니 로드킬 + 차선 조사 + 토지피복도 통합
- 충청남도_차선_피복도.csv와 동일한 18컬럼 체계로 출력
"""
import csv
import sys
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask
from shapely.geometry import Point, mapping

sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(r"C:\Users\user2211\Desktop\산림청ai2026")
SOURCE_CSV = BASE / "01_울산시설공단_야생동물 차량충돌 구조 현황.csv"
LANE_CSV = BASE / "02_울산 로드킬 차선추가.csv"
LANDCOVER_DIR = BASE / "토지피복도_울산"
EXTRACT_DIR = LANDCOVER_DIR / "_extracted"
OUTPUT_CSV = BASE / "03_울산_차선_피복도.csv"

BUFFER_M = 500
TARGET_CRS = "EPSG:5186"

COVER_COLS = [
    "시가화_비율",
    "농업_비율",
    "산림_비율",
    "초지_비율",
    "습지_비율",
    "나지_비율",
    "수역_비율",
]

OUTPUT_COLS = [
    "접수번호",
    "구조일시",
    "구조결과",
    "구조위도",
    "구조경도",
    "구조고도",
    "발견주소",
    "발견장소특징",
    "차선수",
    "중앙분리대유무",
    "비고",
    *COVER_COLS,
]


def normalize_address(addr):
    if pd.isna(addr):
        return ""
    return str(addr).replace("울산광역시", "울산").replace(" ", "")


def fmt_cover(v):
    if pd.isna(v):
        return ""
    v = float(v)
    if v == 0:
        return "0"
    text = f"{v:.2f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def fmt_int(v):
    if pd.isna(v):
        return ""
    return str(int(v))


def fmt_text(v):
    if pd.isna(v):
        return ""
    return str(v)


def fmt_coord(v):
    if pd.isna(v):
        return ""
    return str(float(v))


def extract_landcover_tiles():
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
    for zip_path in sorted(LANDCOVER_DIR.glob("*.zip")):
        tile_dir = EXTRACT_DIR / zip_path.stem
        if tile_dir.exists() and list(tile_dir.glob("*.tif")):
            continue
        tile_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(tile_dir)
        print(f"  추출 완료: {zip_path.name}")


def build_tile_index():
    tiles = []
    for tif_path in sorted(EXTRACT_DIR.glob("**/*.tif")):
        with rasterio.open(tif_path) as src:
            tiles.append({"path": tif_path, "bounds": src.bounds})
    return tiles


def find_tile(tiles, x, y):
    for tile in tiles:
        b = tile["bounds"]
        if b.left <= x <= b.right and b.bottom <= y <= b.top:
            return tile
    return None


def calc_cover_ratios(tile, geom):
    with rasterio.open(tile["path"]) as src:
        out, _ = mask(src, [mapping(geom)], crop=True, filled=False)
        data = out[0].compressed()
        if data.size == 0:
            return [0.0] * 7

        counts = np.bincount(data.astype(int), minlength=8)
        valid = counts[1:8]
        total = valid.sum()
        if total == 0:
            return [0.0] * 7

        return np.round(valid / total * 100, 2).tolist()


def load_and_merge():
    source = pd.read_csv(SOURCE_CSV, encoding="utf-8-sig")
    lane = pd.read_csv(LANE_CSV, encoding="utf-8-sig")

    source = source.rename(
        columns={
            "구조일자": "구조일시",
            "발견된 주소": "발견주소",
            "위도": "구조위도_src",
            "경도": "구조경도_src",
        }
    )
    source = source[source["동물명"] == "고라니"].copy()
    source["구조위도_src"] = pd.to_numeric(source["구조위도_src"], errors="coerce")
    source["구조경도_src"] = pd.to_numeric(source["구조경도_src"], errors="coerce")
    source["_merge_key"] = source["구조일시"].astype(str) + "|" + source["발견주소"].map(normalize_address)

    lane["_merge_key"] = lane["구조일시"].astype(str) + "|" + lane["발견주소"].map(normalize_address)
    lane_subset = lane[
        ["_merge_key", "구조일시", "구조위도", "구조경도", "발견주소", "차선수", "중앙분리대유무", "비고"]
    ]

    merged = lane_subset.merge(
        source.drop(columns=["구조일시", "발견주소"], errors="ignore"),
        on="_merge_key",
        how="left",
        suffixes=("", "_src"),
    )
    merged["구조위도"] = merged["구조위도"].combine_first(merged.get("구조위도_src"))
    merged["구조경도"] = merged["구조경도"].combine_first(merged.get("구조경도_src"))
    merged = merged.drop(
        columns=[c for c in merged.columns if c.endswith("_src") or c == "_merge_key"]
    )

    print(f"  고라니 차선 행 수: {len(merged)}")
    return merged


def attach_landcover(df, tiles):
    gdf = gpd.GeoDataFrame(
        df.copy(),
        geometry=[Point(lon, lat) for lon, lat in zip(df["구조경도"], df["구조위도"])],
        crs="EPSG:4326",
    ).to_crs(TARGET_CRS)

    results = []
    missing = 0
    for idx, row in gdf.iterrows():
        tile = find_tile(tiles, row.geometry.x, row.geometry.y)
        if tile is None:
            results.append([np.nan] * 7)
            missing += 1
            continue
        results.append(calc_cover_ratios(tile, row.geometry.buffer(BUFFER_M)))
        if (idx + 1) % 25 == 0:
            print(f"  피복도 진행: {idx + 1}/{len(gdf)}")

    print(f"  피복도 산출: {len(gdf) - missing}건, 도엽 밖 결측: {missing}건")
    return pd.concat([df.reset_index(drop=True), pd.DataFrame(results, columns=COVER_COLS)], axis=1)


def to_chungnam_format(df):
    out = pd.DataFrame()
    out["접수번호"] = ""
    out["구조일시"] = df["구조일시"]
    out["구조결과"] = ""
    out["구조위도"] = df["구조위도"]
    out["구조경도"] = df["구조경도"]
    out["구조고도"] = np.nan
    out["발견주소"] = df["발견주소"]
    out["발견장소특징"] = ""
    out["차선수"] = df["차선수"]
    out["중앙분리대유무"] = df["중앙분리대유무"]
    out["비고"] = df["비고"]
    for col in COVER_COLS:
        out[col] = df[col]
    return out[OUTPUT_COLS]


def save_csv(df, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(OUTPUT_COLS)
        for _, row in df.iterrows():
            writer.writerow(
                [
                    fmt_text(row["접수번호"]),
                    fmt_text(row["구조일시"]),
                    fmt_text(row["구조결과"]),
                    fmt_coord(row["구조위도"]),
                    fmt_coord(row["구조경도"]),
                    fmt_int(row["구조고도"]) if pd.notna(row["구조고도"]) else "",
                    fmt_text(row["발견주소"]),
                    fmt_text(row["발견장소특징"]),
                    fmt_int(row["차선수"]),
                    fmt_int(row["중앙분리대유무"]),
                    fmt_text(row["비고"]),
                    *[fmt_cover(row[c]) for c in COVER_COLS],
                ]
            )


def main():
    print("=== 1. 토지피복도 도엽 추출 ===")
    extract_landcover_tiles()

    print("=== 2. 도엽 인덱스 구축 ===")
    tiles = build_tile_index()
    print(f"  도엽 수: {len(tiles)}")

    print("=== 3. 원본 + 차선 결합 ===")
    merged = load_and_merge()

    print("=== 4. 토지피복도 집계 ===")
    result = attach_landcover(merged, tiles)
    result = to_chungnam_format(result)

    try:
        save_csv(result, OUTPUT_CSV)
        saved_path = OUTPUT_CSV
    except PermissionError:
        fallback = BASE / "03_울산_차선_피복도_정리.csv"
        save_csv(result, fallback)
        saved_path = fallback
        print(f"  ※ {OUTPUT_CSV.name}이 다른 프로그램에서 열려 있어 {fallback.name}로 저장했습니다.")

    print("=== 5. 결과 요약 ===")
    print(f"  출력: {saved_path} ({len(result)}행 × {len(OUTPUT_COLS)}컬럼)")
    valid = result.dropna(subset=COVER_COLS, how="all")
    if not valid.empty:
        print("  평균 피복 비율(%):")
        for col in COVER_COLS:
            print(f"    {col}: {valid[col].mean():.1f}")


if __name__ == "__main__":
    main()