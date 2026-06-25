import csv
import numpy as np

CSV_IN = r'd:/Gahyun/2026/산림AI 경진대회/5_충남울산_클러스터별_생태자연도.csv'
CSV_OUT = r'd:/Gahyun/2026/산림AI 경진대회/6_클러스터_위험도_스코어링.csv'

# === 데이터 로드 ===
with open(CSV_IN, 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    header = next(reader)
    rows = [r for r in reader if r[0]]

print(f"클러스터 수: {len(rows)}")

# === 생태자연도 합산 변수 생성 ===
# 1등급 0.1, 2등급 0.45, 3등급 0.45, 9등급 0
eco1_i = header.index('eczmGr_1등급_비율')
eco2_i = header.index('eczmGr_2등급_비율')
eco3_i = header.index('eczmGr_3등급_비율')

eco_scores = []
for r in rows:
    e1 = float(r[eco1_i]) if r[eco1_i] else 0
    e2 = float(r[eco2_i]) if r[eco2_i] else 0
    e3 = float(r[eco3_i]) if r[eco3_i] else 0
    eco_scores.append(0.1 * e1 + 0.45 * e2 + 0.45 * e3)

# === 스코어링 변수 정의 ===
# (이름, 컬럼인덱스 또는 계산값, 방향: 1=높을수록 위험, -1=낮을수록 위험)
score_vars = [
    ('건수', header.index('건수'), 1),
    ('평균차선수', header.index('평균차선수'), 1),
    ('중앙분리대_없음', header.index('중앙분리대비율'), -1),  # 1-비율 = 없을수록 위험
    ('시가화_비율', header.index('시가화_비율'), -1),  # 시가화 높으면 안전
    ('농업_비율', header.index('농업_비율'), 1),
    ('산림_비율', header.index('산림_비율'), 1),
]

# 데이터 매트릭스 구성
n = len(rows)
var_names = [v[0] for v in score_vars] + ['고라니_서식적합도']
m = len(var_names)

X = np.zeros((n, m))
for j, (name, col_idx, direction) in enumerate(score_vars):
    for i, r in enumerate(rows):
        val = float(r[col_idx]) if r[col_idx] else 0
        if direction == -1:
            if name == '중앙분리대_없음':
                val = 1 - val
            else:
                val = 100 - val  # 시가화: 100-비율
        X[i, j] = val

# 고라니 서식적합도 (합산 변수)
for i in range(n):
    X[i, m-1] = eco_scores[i]

# === 결측 처리 (생태자연도 결측 클러스터) ===
eco9_i = header.index('eczmGr_9등급_비율')
missing_eco = []
for i, r in enumerate(rows):
    if not r[eco1_i]:
        missing_eco.append(i)
        X[i, m-1] = np.nan

has_missing = len(missing_eco) > 0
if has_missing:
    print(f"생태자연도 결측 클러스터: {len(missing_eco)}개 → 해당 변수 중앙값 대체")
    median_val = np.nanmedian(X[:, m-1])
    for i in missing_eco:
        X[i, m-1] = median_val

# === 1단계: Min-Max 정규화 (0~1) ===
X_norm = np.zeros_like(X)
for j in range(m):
    col = X[:, j]
    mn, mx = col.min(), col.max()
    if mx - mn > 0:
        X_norm[:, j] = (col - mn) / (mx - mn)
    else:
        X_norm[:, j] = 0

# === 2단계: 엔트로피 가중치 계산 ===
# 비율 변환 (0 방지)
P = X_norm + 1e-10
P = P / P.sum(axis=0)

# 엔트로피
k = 1 / np.log(n)
E = np.zeros(m)
for j in range(m):
    E[j] = -k * np.sum(P[:, j] * np.log(P[:, j]))

# 가중치
D = 1 - E  # 분산도
W = D / D.sum()

print(f"\n=== 엔트로피 가중치 ===")
for j in range(m):
    print(f"  {var_names[j]:<16}: 엔트로피={E[j]:.4f}, 분산도={D[j]:.4f}, 가중치={W[j]:.4f} ({W[j]*100:.1f}%)")

# === 3단계: 가중합 스코어 ===
scores = X_norm @ W

# 0~100 스케일
scores_100 = (scores - scores.min()) / (scores.max() - scores.min()) * 100

# 순위
ranks = np.argsort(-scores_100) + 1
rank_map = {np.argsort(-scores_100)[i]: i+1 for i in range(n)}

# === 결과 출력 ===
print(f"\n=== 위험도 상위 15개 클러스터 ===")
print(f"{'순위':>3} {'클러스터':>6} {'지역':>4} {'건수':>4} {'점수':>6} {'차선':>4} {'분리대':>5} {'농업%':>5} {'산림%':>5} {'서식적합':>7}")
sorted_idx = np.argsort(-scores_100)
for rank, i in enumerate(sorted_idx[:15], 1):
    r = rows[i]
    print(f"{rank:>3} C{r[0]:>4} {r[1]:>4} {r[2]:>4} {scores_100[i]:>6.1f} {r[5]:>4} {float(r[6]):>5.0%} {float(r[8]):>5.1f} {float(r[9]):>5.1f} {eco_scores[i]:>7.1f}")

# === CSV 저장 ===
out_header = header + ['고라니_서식적합도'] + [f'{v}_정규화' for v in var_names] + ['위험도_점수', '순위']

with open(CSV_OUT, 'w', encoding='utf-8-sig', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(out_header)
    for i in range(n):
        norm_vals = [round(X_norm[i, j], 4) for j in range(m)]
        out_row = rows[i] + [round(eco_scores[i], 2)] + norm_vals + [round(scores_100[i], 2), rank_map[i]]
        writer.writerow(out_row)

print(f"\n저장: {CSV_OUT}")
print(f"총 {n}개 클러스터, {len(out_header)}개 컬럼")

# === 가중치 요약 저장 ===
print("\n=== 가중치 요약 (발표용) ===")
sorted_w = sorted(zip(var_names, W), key=lambda x: -x[1])
for name, w in sorted_w:
    bar = '█' * int(w * 50)
    print(f"  {name:<16} {w*100:>5.1f}% {bar}")
