import csv
import re

input_path = r'd:/Gahyun/2026/산림AI 경진대회/울산시설공단_야생동물 차량충돌 구조 현황_20260428.csv'
output_path = r'd:/Gahyun/2026/산림AI 경진대회/울산시설공단_야생동물 차량충돌 구조 현황_변환_20260428.csv'

lat_col = 6
lon_col = 7

dms_pattern = re.compile(r'^(\d+)\.(\d+)\.(\d+)$')

def dms_to_dd(value):
    m = dms_pattern.match(value.strip())
    if m:
        deg = int(m.group(1))
        minutes = int(m.group(2))
        seconds = int(m.group(3)) / 10.0
        dd = deg + minutes / 60.0 + seconds / 3600.0
        return f'{dd:.6f}'
    return value

with open(input_path, 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    rows = list(reader)

converted_count = 0
for i, row in enumerate(rows[1:], start=2):
    lat_orig = row[lat_col]
    lon_orig = row[lon_col]
    lat_new = dms_to_dd(lat_orig)
    lon_new = dms_to_dd(lon_orig)
    if lat_new != lat_orig or lon_new != lon_orig:
        converted_count += 1
        row[lat_col] = lat_new
        row[lon_col] = lon_new

with open(output_path, 'w', encoding='utf-8', newline='') as f:
    writer = csv.writer(f)
    writer.writerows(rows)

print(f'Total {converted_count} rows converted.')
#핵심 로직:

#정규식 ^\d+\.\d+\.\d+$로 DMS 형식(36.18.348) 감지
#마지막 3자리를 10으로 나눠 초 단위로 변환 (348 → 34.8")
#DD + MM/60 + SS/3600 공식으로 십진도 변환
#DMS가 아닌 행(2022년 외)은 그대로 유지