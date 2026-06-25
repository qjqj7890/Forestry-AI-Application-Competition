import geopandas as gpd
import pandas as pd

link = gpd.read_file('[2026-06-12]NODELINKDATA/MOCT_LINK.shp', encoding='cp949')
highway = link[link['ROAD_RANK'] == '101']

# 중부고속도로 + 통영대전고속도로 = 중부선 전체?
jung = highway[highway['ROAD_NAME'] == '중부고속도로']
tong = highway[highway['ROAD_NAME'] == '통영대전고속도로']
print(f"중부고속도로: y범위 {jung.total_bounds[1]:.0f}~{jung.total_bounds[3]:.0f}")
print(f"통영대전고속도로: y범위 {tong.total_bounds[1]:.0f}~{tong.total_bounds[3]:.0f}")

# WGS84로 변환해서 위도 범위 확인
jung_wgs = jung.to_crs('EPSG:4326')
tong_wgs = tong.to_crs('EPSG:4326')
print(f"\n중부고속도로 위도: {jung_wgs.total_bounds[1]:.3f}~{jung_wgs.total_bounds[3]:.3f}")
print(f"통영대전고속도로 위도: {tong_wgs.total_bounds[1]:.3f}~{tong_wgs.total_bounds[3]:.3f}")

# 당진영덕고속도로 ROAD_NO=30 밖에 없으므로 IC로 구간 나눠야 함
# IC별 위치 확인
import requests
r = requests.get('https://data.ex.co.kr/openapi/locationinfo/locationinfoIc',
                  params={'key': '7268523130', 'type': 'json', 'numOfRows': '9999'}, timeout=30)
ic_all = pd.DataFrame(r.json()['list'])
ic_all['xValue'] = ic_all['xValue'].astype(float)
ic_all['yValue'] = ic_all['yValue'].astype(float)

# 당진영덕 관련 IC
for rname in ['서산영덕선(당진대전선)', '서산영덕선(청주상주선)']:
    sub = ic_all[ic_all['routeName'] == rname].sort_values('xValue')
    print(f"\n=== {rname} IC ===")
    print(sub[['icName', 'xValue', 'yValue']].to_string())
