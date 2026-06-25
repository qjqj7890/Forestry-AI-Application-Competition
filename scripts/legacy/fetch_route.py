import requests
import pandas as pd

SERVICE_KEY = '7268523130'

url = 'http://data.ex.co.kr/openapi/locationinfo/locationinfoUnit'
r = requests.get(url, params={'key': SERVICE_KEY, 'type': 'json', 'numOfRows': '1000'}, timeout=30)
data = r.json()

df = pd.DataFrame(data['list'])
print(f"전체 IC/JCT 수: {len(df)}")
print(f"컬럼: {list(df.columns)}")
print(f"\n노선 목록:")
print(df['routeName'].unique())

# 충남/충북 관련 노선 확인
rdk = pd.read_csv('로드킬_2_5km구간_정리본.csv', encoding='utf-8-sig')
rdk_routes = rdk['노선명'].unique()
print(f"\nRDK 노선 목록: {rdk_routes}")

# 겹치는 노선 확인
for route in rdk_routes:
    match = df[df['routeName'] == route]
    print(f"  {route}: IC {len(match)}개")
