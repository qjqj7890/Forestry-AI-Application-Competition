import csv
import os
import numpy as np
import rasterio
from pyproj import Transformer

# === 설정 ===
CSV_IN = r'd:/Gahyun/2026/산림AI 경진대회/충청남도 로드킬 차선추가.csv'
CSV_OUT = r'd:/Gahyun/2026/산림AI 경진대회/충청남도_차선_피복도.csv'
TIF_FOLDERS = [
    r'd:/Gahyun/2026/산림AI 경진대회/충청남도 토지피복도',
    r'd:/Gahyun/2026/산림AI 경진대회/충청북도 토지피복도',
]
BUFFER_M = 500  # 반경 500m 버퍼

# 대분류 코드 매핑 (환경부 기준)
CATEGORY_NAMES = {1: '시가화', 2: '농업', 3: '산림', 4: '초지', 5: '습지', 6: '나지', 7: '수역'}
COL_NAMES = ['시가화_비율', '농업_비율', '산림_비율', '초지_비율', '습지_비율', '나지_비율', '수역_비율']

# WGS84(위경도) → EPSG:5186(한국 중부원점) 변환기
transformer = Transformer.from_crs("EPSG:4326", "EPSG:5186", always_xy=True)

# === TIF 파일 목록 수집 ===
tif_files = []
for TIF_FOLDER in TIF_FOLDERS:
    for d in os.listdir(TIF_FOLDER):
        sub = os.path.join(TIF_FOLDER, d)
        if not os.path.isdir(sub):
            continue
        for f in os.listdir(sub):
            if f.endswith('.tif'):
                tif_files.append(os.path.join(sub, f))

print(f"TIF 파일 {len(tif_files)}개 로드")

# === TIF 메타데이터 미리 로드 ===
tif_meta = []
for path in tif_files:
    with rasterio.open(path) as src:
        tif_meta.append({
            'path': path,
            'bounds': src.bounds,
            'transform': src.transform,
            'shape': src.shape
        })

def find_tif(x, y):
    """EPSG:5186 좌표가 포함된 TIF 찾기"""
    for meta in tif_meta:
        b = meta['bounds']
        if b.left <= x <= b.right and b.bottom <= y <= b.top:
            return meta
    return None

def get_land_cover_ratios(lat, lng):
    """위경도 좌표 주변 BUFFER_M 반경 내 피복도 비율 계산"""
    x, y = transformer.transform(lng, lat)

    meta = find_tif(x, y)
    if meta is None:
        return [0.0] * 7

    with rasterio.open(meta['path']) as src:
        tf = src.transform
        res_x = tf.a
        res_y = abs(tf.e)

        col_min = max(0, int((x - BUFFER_M - tf.c) / res_x))
        col_max = min(src.width, int((x + BUFFER_M - tf.c) / res_x) + 1)
        row_min = max(0, int((tf.f - (y + BUFFER_M)) / res_y))
        row_max = min(src.height, int((tf.f - (y - BUFFER_M)) / res_y) + 1)

        if col_min >= col_max or row_min >= row_max:
            return [0.0] * 7

        window = rasterio.windows.Window(col_min, row_min, col_max - col_min, row_max - row_min)
        data = src.read(1, window=window)

        cols = np.arange(col_min, col_max)
        rows = np.arange(row_min, row_max)
        col_coords = tf.c + (cols + 0.5) * res_x
        row_coords = tf.f - (rows + 0.5) * res_y

        cc, rr = np.meshgrid(col_coords, row_coords)
        dist = np.sqrt((cc - x) ** 2 + (rr - y) ** 2)
        mask = dist <= BUFFER_M

        pixels = data[mask]
        if len(pixels) == 0:
            return [0.0] * 7

        total = len(pixels)
        ratios = []
        for code in range(1, 8):
            ratios.append(round(np.sum(pixels == code) / total * 100, 2))
        return ratios

# === CSV 읽기 ===
with open(CSV_IN, 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    rows = list(reader)

lat_col = header.index('구조위도')
lng_col = header.index('구조경도')

print(f"CSV: {len(rows)}행, 위도={lat_col}, 경도={lng_col}")

# === 피복도 계산 ===
new_header = header + COL_NAMES
new_rows = []

for i, row in enumerate(rows):
    lat = float(row[lat_col])
    lng = float(row[lng_col])
    ratios = get_land_cover_ratios(lat, lng)
    new_rows.append(row + [str(r) for r in ratios])

    if (i + 1) % 50 == 0 or i == 0:
        print(f"  {i+1}/{len(rows)} - {row[6][:20]}... → 산림={ratios[2]}%")

# === CSV 저장 ===
with open(CSV_OUT, 'w', encoding='utf-8', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(new_header)
    writer.writerows(new_rows)

print(f"\n완료: {CSV_OUT} ({len(new_rows)}행 × {len(new_header)}컬럼)")

# 통계
ratios_array = np.array([[float(v) for v in r[-7:]] for r in new_rows])
zero_rows = np.sum(ratios_array.sum(axis=1) == 0)
print(f"피복도 결측(TIF 범위 밖): {zero_rows}행")
print(f"평균 비율: " + ", ".join(f"{n}={ratios_array[:,i].mean():.1f}%" for i, n in enumerate(COL_NAMES)))
