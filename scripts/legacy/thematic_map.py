import os
import pandas as pd
import numpy as np
import rasterio
from pyproj import Transformer
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# === 설정 ===
BUFFER_M = 1000  # 1km 버퍼
LABEL = {1: '시가화', 2: '농업', 3: '산림', 4: '초지', 5: '습지', 6: '나지', 7: '수역'}

# === tif 파일 수집 ===
base = Path(r'd:\Gahyun\2026\산림AI 경진대회')
tif_files = list(base.glob('충청남도 토지피복도/**/*.tif')) + \
            list(base.glob('충청북도 토지피복도/**/*.tif'))
print(f"tif 파일 수: {len(tif_files)}")

# === 좌표 변환기 (WGS84 → EPSG:5186) ===
transformer = Transformer.from_crs('EPSG:4326', 'EPSG:5186', always_xy=True)

# === tif 메타 정보 미리 로드 ===
tif_meta = []
for f in tif_files:
    with rasterio.open(f) as src:
        tif_meta.append({
            'path': f,
            'bounds': src.bounds,
            'transform': src.transform,
            'shape': src.shape
        })

# === CSV 로드 ===
df = pd.read_csv(base / '로드킬_2_5km_도로폭_생태결합_최종.csv', encoding='utf-8-sig')
print(f"입력 행: {len(df)}")

# === 각 행의 버퍼 영역 내 토지피복 비율 계산 ===
results = {f'{LABEL[i]}_비율': [] for i in range(1, 8)}

for idx, row in df.iterrows():
    lat, lon = row['위도'], row['경도']
    if pd.isna(lat) or pd.isna(lon):
        for i in range(1, 8):
            results[f'{LABEL[i]}_비율'].append(None)
        continue

    # WGS84 → 5186
    x, y = transformer.transform(lon, lat)
    x_min, x_max = x - BUFFER_M, x + BUFFER_M
    y_min, y_max = y - BUFFER_M, y + BUFFER_M

    all_pixels = []

    # 버퍼와 겹치는 tif만 탐색
    for meta in tif_meta:
        b = meta['bounds']
        if x_max < b.left or x_min > b.right or y_max < b.bottom or y_min > b.top:
            continue

        with rasterio.open(meta['path']) as src:
            # 버퍼 영역의 픽셀 인덱스 계산
            col_start, row_start = ~src.transform * (x_min, y_max)
            col_end, row_end = ~src.transform * (x_max, y_min)
            r0 = max(0, int(row_start))
            r1 = min(src.height, int(row_end) + 1)
            c0 = max(0, int(col_start))
            c1 = min(src.width, int(col_end) + 1)
            if r0 >= r1 or c0 >= c1:
                continue
            window = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)
            data = src.read(1, window=window)
            valid = data[(data >= 1) & (data <= 7)]
            all_pixels.extend(valid.flatten().tolist())

    if len(all_pixels) == 0:
        for i in range(1, 8):
            results[f'{LABEL[i]}_비율'].append(0.0)
    else:
        arr = np.array(all_pixels)
        total = len(arr)
        for i in range(1, 8):
            pct = round(np.sum(arr == i) / total * 100, 2)
            results[f'{LABEL[i]}_비율'].append(pct)

    if (idx + 1) % 50 == 0:
        print(f"  {idx + 1}/{len(df)} 완료")

# === 결과 합치기 ===
for col, vals in results.items():
    df[col] = vals

out_path = base / '로드킬_2_5km_토지피복결합.csv'
df.to_csv(out_path, index=False, encoding='utf-8-sig')
print(f"\n저장 완료: {out_path}")
print(f"전체 {len(df)}행")
print(df[[c for c in df.columns if '비율' in c]].describe().round(2).to_string())
