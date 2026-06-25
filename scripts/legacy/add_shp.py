import pandas as pd
import geopandas as gpd
import os
import warnings

# 경고 메시지 숨김
warnings.filterwarnings('ignore')

# ==========================================
# 1. 파일 설정 (모든 파일이 같은 폴더에 있어야 함)
# ==========================================
CSV_FILE = '로드킬데이터_2.5km_충청_최종3.csv'
OUTPUT_FILE = '로드킬_2_5km_도로폭결합_최종.csv'
BUFFER_RADIUS = 20  # 원형 버퍼 반경 20m

SHP_FILES = [
    'TL_SPRD_RW_44_202606.shp', # 충남
    'TL_SPRD_RW_43_202606.shp', # 충북
    'TL_SPRD_RW_3_2026060.shp', # 대전
    'TL_SPRD_RW_36_202606.shp'  # 세종
]

# ==========================================
# 2. 로드킬 데이터 로드 및 좌표계 변환
# ==========================================
print(f"1. [{CSV_FILE}] 데이터를 읽고 공간 좌표를 생성합니다...")
try:
    df_csv = pd.read_csv(CSV_FILE, encoding='utf-8-sig')
except:
    df_csv = pd.read_csv(CSV_FILE, encoding='cp949')

# 각 지점을 매칭 후 다시 찾기 위해 고유 ID 부여
df_csv['point_id'] = range(len(df_csv))

# WGS84 좌표계(EPSG:4326)로 GeoDataFrame 생성
gdf_points = gpd.GeoDataFrame(
    df_csv, 
    geometry=gpd.points_from_xy(df_csv['경도'], df_csv['위도']),
    crs='EPSG:4326'
)

# ==========================================
# 3. 4개 지역 SHP 파일 병합
# ==========================================
print("\n2. 도로망 SHP 파일들을 읽어옵니다...")
gdf_list = []
for shp_name in SHP_FILES:
    if os.path.exists(shp_name):
        print(f" - [{shp_name}] 로드 완료")
        try:
            gdf = gpd.read_file(shp_name, encoding='cp949')
        except:
            gdf = gpd.read_file(shp_name, encoding='utf-8')
        gdf_list.append(gdf)
    else:
        print(f"   ❌ [{shp_name}] 파일이 없습니다. (제외하고 진행)")

if not gdf_list:
    print("\n❌ SHP 파일이 하나도 없습니다. 프로그램을 종료합니다.")
    exit()

# SHP 데이터를 하나로 병합 (EPSG:5179 투영좌표계)
gdf_roads = gpd.GeoDataFrame(pd.concat(gdf_list, ignore_index=True), crs=gdf_list[0].crs)

# ==========================================
# 4. 버퍼 생성 및 교차(Intersection) 분석
# ==========================================
print("\n3. 좌표계 동기화 및 반경 20m 버퍼 생성 중...")
# 미터(m) 단위 계산을 위해 점 데이터를 SHP와 같은 투영좌표계(EPSG:5179)로 변환
gdf_points = gdf_points.to_crs(gdf_roads.crs)

# 20m 원형 버퍼 생성
gdf_buffers = gdf_points.copy()
gdf_buffers['geometry'] = gdf_buffers.geometry.buffer(BUFFER_RADIUS)

print("4. 버퍼와 도로 폴리곤 교차 영역 추출 중 (가장 무거운 작업입니다. 1~3분 대기)...")
# 원형 버퍼와 실제 도로 폴리곤이 겹치는 부분만 잘라내기 (쿠키 커터 방식)
intersected = gpd.overlay(gdf_buffers, gdf_roads, how='intersection')

# 잘려 나온 조각들의 실제 교차 면적(m²) 계산
intersected['intersect_area'] = intersected.geometry.area

# ==========================================
# 5. 도로 폭 역산 및 차선수 추정
# ==========================================
print("\n5. 지점별 도로 폭 역산 및 차선수 추정 중...")
# 각 지점별로 겹친 도로 면적 합계와 폴리곤 개수 계산
area_summary = intersected.groupby('point_id').agg(
    합산면적=('intersect_area', 'sum'),
    매칭폴리곤수=('intersect_area', 'count')
).reset_index()

# 원본 데이터와 결합
df_final = pd.merge(df_csv, area_summary, on='point_id', how='left')

# 도로와 겹치지 않은 곳은 0 처리
df_final['합산면적'] = df_final['합산면적'].fillna(0)
df_final['매칭폴리곤수'] = df_final['매칭폴리곤수'].fillna(0).astype(int)

# 공식: 도로폭(m) = 합산면적 / (2 * 버퍼반경)
df_final['도로폭_추정_m'] = df_final['합산면적'] / (BUFFER_RADIUS * 2)

# 차선수 추정 함수 적용
def estimate_lanes(width):
    if width <= 0: return None
    elif width <= 12: return 2
    elif width <= 22: return 4
    elif width <= 30: return 6
    else: return 8

df_final['추정차선수'] = df_final['도로폭_추정_m'].apply(estimate_lanes)

# 불필요한 계산용 열 제거
df_final = df_final.drop(columns=['point_id', '합산면적'])

# 결과 저장
df_final.to_csv(OUTPUT_FILE, index=False, encoding='utf-8-sig')

print(f"\n🎉 작업 완료! [{OUTPUT_FILE}] 파일이 성공적으로 생성되었습니다.")
print("\n--- 결과 미리보기 ---")
print(df_final[['노선명', '구간', '도로폭_추정_m', '매칭폴리곤수', '추정차선수']].head(10))