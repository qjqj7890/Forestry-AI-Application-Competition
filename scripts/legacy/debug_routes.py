import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

link = gpd.read_file('[2026-06-12]NODELINKDATA/MOCT_LINK.shp', encoding='cp949')
highway = link[link['ROAD_RANK'] == '101']

# 각 노선의 실제 지리적 범위 (WGS84로 변환)
for name in ['당진영덕고속도로', '중부고속도로', '통영대전고속도로', '경부고속도로']:
    sub = highway[highway['ROAD_NAME'] == name]
    bounds = sub.to_crs('EPSG:4326').total_bounds  # minx, miny, maxx, maxy
    print(f"{name} ({len(sub)}링크): 경도 {bounds[0]:.2f}~{bounds[2]:.2f}, 위도 {bounds[1]:.2f}~{bounds[3]:.2f}")

# 중부선: ROAD_NO 35로 합치면?
road35 = highway[highway['ROAD_NO'] == '35']
bounds35 = road35.to_crs('EPSG:4326').total_bounds
print(f"\nROAD_NO=35 전체 ({len(road35)}링크): 경도 {bounds35[0]:.2f}~{bounds35[2]:.2f}, 위도 {bounds35[1]:.2f}~{bounds35[3]:.2f}")
print("포함 노선명:", road35['ROAD_NAME'].unique())
