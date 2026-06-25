import pandas as pd

rdk = pd.read_csv('로드킬데이터_사고잦은구간(2019-2025).csv', encoding='cp949')

# 1) 방향 무시하고 같은 노선명+구간끼리 합치기 (발생건수 합산)
grouped = rdk.groupby(['본부명', '지사명', '노선명', '구간', '5km'], as_index=False).agg(
    발생건수=('발생건수', 'sum')
)

# 2) 5km → 2.5km 분할: 각 행을 2행으로, 발생건수 /2
rows = []
for _, row in grouped.iterrows():
    start = row['5km']
    half = row['발생건수'] / 2

    rows.append({
        '본부명': row['본부명'],
        '지사명': row['지사명'],
        '노선명': row['노선명'],
        '구간': f'{start}~{start + 2.5}',
        '2.5km': start,
        '발생건수': half
    })
    rows.append({
        '본부명': row['본부명'],
        '지사명': row['지사명'],
        '노선명': row['노선명'],
        '구간': f'{start + 2.5}~{start + 5}',
        '2.5km': start + 2.5,
        '발생건수': half
    })

result = pd.DataFrame(rows)
result.to_csv('로드킬_2.5km구간.csv', index=False, encoding='utf-8-sig')

print(f"원본: {len(rdk)}행")
print(f"방향 합친 후: {len(grouped)}행")
print(f"2.5km 분할 후: {len(result)}행")
print(f"\n저장 완료: 로드킬_2.5km구간.csv")
print(result.head(10).to_string())
