import geopandas as gpd

link = gpd.read_file('[2026-06-12]NODELINKDATA/MOCT_LINK.shp', encoding='cp949')
# ROAD_RANK 101 = 고속도로
highway = link[link['ROAD_RANK'] == '101']
print(f"전체 링크 수: {len(link)}")
print(f"고속도로 링크 수: {len(highway)}")
print(f"\n고속도로 노선명 목록:")
print(highway['ROAD_NAME'].unique())
