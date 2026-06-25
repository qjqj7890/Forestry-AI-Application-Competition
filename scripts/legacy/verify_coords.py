import pandas as pd

result = pd.read_csv('로드킬_5km구간_좌표포함.csv', encoding='utf-8-sig')
ic = pd.read_csv('충남충북_IC_JCT.csv', encoding='utf-8-sig')

# 경부선 IC 좌표 vs 추출 좌표 비교
print("=== 경부선 IC 위치 (API) ===")
gyungbu_ic = ic[ic['routeName'] == '경부선'][['icName', 'xValue', 'yValue']].sort_values('yValue')
print(gyungbu_ic.to_string())

print("\n=== 경부선 추출 좌표 ===")
gyungbu_rdk = result[result['노선명'] == '경부선'][['구간', '위도', '경도']]
print(gyungbu_rdk.to_string())

# 대전IC: API 좌표 (127.452, 36.364) → 구간 270~275 근처여야 함
# 추출 결과: 270~275 = (36.368, 127.447) → 거의 일치!
print("\n=== 검증: 대전IC ===")
print(f"API:  위도=36.364, 경도=127.452")
print(f"추출: 위도=36.368, 경도=127.447 (270~275 구간)")
