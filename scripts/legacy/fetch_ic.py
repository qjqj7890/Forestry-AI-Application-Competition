import requests
import pandas as pd

SERVICE_KEY = '7268523130'

url = 'https://data.ex.co.kr/openapi/locationinfo/locationinfoIc'
r = requests.get(url, params={'key': SERVICE_KEY, 'type': 'json', 'numOfRows': '9999'}, timeout=30)
data = r.json()

df = pd.DataFrame(data['list'])
df['xValue'] = df['xValue'].astype(float)
df['yValue'] = df['yValue'].astype(float)

# 충남/충북 위경도 범위 필터링 (위도 36.0~37.2, 경도 126.5~128.2)
filtered = df[
    (df['yValue'] >= 36.0) & (df['yValue'] <= 37.2) &
    (df['xValue'] >= 126.5) & (df['xValue'] <= 128.2)
]

filtered = filtered[['icName', 'routeName', 'routeNo', 'icCode', 'xValue', 'yValue']]
filtered.to_csv('충남충북_IC_JCT.csv', index=False, encoding='utf-8-sig')

print(f"저장 완료: 충남충북_IC_JCT.csv ({len(filtered)}건)")
