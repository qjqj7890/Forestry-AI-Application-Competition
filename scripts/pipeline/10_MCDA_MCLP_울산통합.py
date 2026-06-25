import csv
import numpy as np

# 통합 MCDA 스코어에서 울산만 추출하여 MCLP 수행
# 서식적합도: MCLP용 = 1등급 가중치 0 (0×1등급 + 0.5×2등급 + 0.5×3등급)

CSV_IN = r'd:/Gahyun/2026/산림AI 경진대회/5_충남울산_클러스터별_생태자연도.csv'
MCLP_OUT = r'd:/Gahyun/2026/산림AI 경진대회/9_울산_MCLP_통합MCDA기반.csv'
SCORE_OUT = r'd:/Gahyun/2026/산림AI 경진대회/9_울산_통합MCDA_스코어추출.csv'

K_VALUES = [3, 5, 7]
R_VALUES = [1.0, 2.0]

# === 전체 데이터로 엔트로피 MCDA (기존과 동일, 1등급 0.1) ===
with open(CSV_IN, 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    header = next(reader)
    all_rows = [r for r in reader if r[0]]

n_all = len(all_rows)
eco1_i = header.index('eczmGr_1등급_비율')
eco2_i = header.index('eczmGr_2등급_비율')
eco3_i = header.index('eczmGr_3등급_비율')

# MCDA용 서식적합도 (1등급 0.1)
eco_mcda = []
for r in all_rows:
    e1 = float(r[eco1_i]) if r[eco1_i] else 0
    e2 = float(r[eco2_i]) if r[eco2_i] else 0
    e3 = float(r[eco3_i]) if r[eco3_i] else 0
    eco_mcda.append(0.1*e1 + 0.45*e2 + 0.45*e3)

score_vars = [
    ('건수', header.index('건수'), 1),
    ('평균차선수', header.index('평균차선수'), 1),
    ('중앙분리대_없음', header.index('중앙분리대비율'), -1),
    ('시가화_비율', header.index('시가화_비율'), -1),
    ('농업_비율', header.index('농업_비율'), 1),
    ('산림_비율', header.index('산림_비율'), 1),
]
var_names = [v[0] for v in score_vars] + ['고라니_서식적합도']
m = len(var_names)

X = np.zeros((n_all, m))
for j, (name, col_idx, direction) in enumerate(score_vars):
    for i, r in enumerate(all_rows):
        val = float(r[col_idx]) if r[col_idx] else 0
        if direction == -1:
            val = (1 - val) if name == '중앙분리대_없음' else (100 - val)
        X[i, j] = val

for i in range(n_all):
    X[i, m-1] = eco_mcda[i]

# 결측 처리
for i in range(n_all):
    if not all_rows[i][eco1_i]:
        X[i, m-1] = np.nanmedian(X[:, m-1])

# Min-Max 정규화 (전체 61개 기준)
X_norm = np.zeros_like(X)
for j in range(m):
    col = X[:, j]
    mn, mx = col.min(), col.max()
    if mx - mn > 0:
        X_norm[:, j] = (col - mn) / (mx - mn)

# 엔트로피 가중치 (전체 61개 기준)
P = X_norm + 1e-10
P = P / P.sum(axis=0)
k = 1 / np.log(n_all)
E = -k * np.array([np.sum(P[:, j] * np.log(P[:, j])) for j in range(m)])
D = 1 - E
W = D / D.sum()

scores_all = X_norm @ W
scores_100 = (scores_all - scores_all.min()) / (scores_all.max() - scores_all.min()) * 100

print(f"통합 MCDA 완료: {n_all}개 클러스터")
print(f"가중치: " + ", ".join([f"{v}={W[j]*100:.1f}%" for j, v in enumerate(var_names)]))

# === 울산만 추출 ===
ulsan_idx = [i for i, r in enumerate(all_rows) if r[1] == '울산']
ulsan_rows = [all_rows[i] for i in ulsan_idx]
ulsan_scores_mcda = scores_100[ulsan_idx]

print(f"\n울산 클러스터: {len(ulsan_idx)}개")
print(f"\n=== 통합 MCDA 기준 울산 순위 ===")
ulsan_sorted = np.argsort(-ulsan_scores_mcda)
for rank, ui in enumerate(ulsan_sorted, 1):
    r = ulsan_rows[ui]
    print(f"  {rank:>2}위 C{r[0]:>3} 건수={r[2]:>2} 통합점수={ulsan_scores_mcda[ui]:.1f}")

# 울산 스코어 CSV 저장
with open(SCORE_OUT, 'w', encoding='utf-8-sig', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['클러스터','지역','건수','중심위도','중심경도','통합MCDA_점수','통합MCDA_순위(61개중)'])
    # 전체 순위 계산
    all_ranks = np.argsort(-scores_100).argsort() + 1
    for ui, gi in enumerate(ulsan_idx):
        r = all_rows[gi]
        writer.writerow([r[0], r[1], r[2], r[3], r[4],
                        round(scores_100[gi], 2), int(all_ranks[gi])])

print(f"스코어 저장: {SCORE_OUT}")

# === MCLP (MCLP용: 1등급 0, 서식적합도 재계산) ===
# 울산만으로 서식적합도 재계산
eco_mclp = []
for r in ulsan_rows:
    e1 = float(r[eco1_i]) if r[eco1_i] else 0
    e2 = float(r[eco2_i]) if r[eco2_i] else 0
    e3 = float(r[eco3_i]) if r[eco3_i] else 0
    eco_mclp.append(0.0*e1 + 0.5*e2 + 0.5*e3)

# MCLP용 스코어: 통합 MCDA 점수에서 서식적합도 차이만 반영
# 간단히: 통합 MCDA 점수를 그대로 수요 가중치로 사용하되,
# 서식적합도를 MCLP용으로 재계산하여 가중합 재산출
n_u = len(ulsan_rows)
X_u = np.zeros((n_u, m))
for j, (name, col_idx, direction) in enumerate(score_vars):
    for i, r in enumerate(ulsan_rows):
        val = float(r[col_idx]) if r[col_idx] else 0
        if direction == -1:
            val = (1 - val) if name == '중앙분리대_없음' else (100 - val)
        X_u[i, j] = val

for i in range(n_u):
    X_u[i, m-1] = eco_mclp[i]
    if not ulsan_rows[i][eco1_i]:
        X_u[i, m-1] = np.nanmedian(X_u[:, m-1])

# 전체 기준 min-max로 정규화 (통합 스케일 유지)
for j in range(m):
    col_all = X[:, j]
    mn, mx = col_all.min(), col_all.max()
    if mx - mn > 0:
        X_u[:, j] = (X_u[:, j] - mn) / (mx - mn)

mclp_scores = X_u @ W
mclp_scores_100 = (mclp_scores - mclp_scores.min()) / (mclp_scores.max() - mclp_scores.min()) * 100 if mclp_scores.max() > mclp_scores.min() else mclp_scores * 0

# 거리 행렬
lats = np.array([float(r[3]) for r in ulsan_rows])
lngs = np.array([float(r[4]) for r in ulsan_rows])
cids = [r[0] for r in ulsan_rows]
counts = [int(r[2]) for r in ulsan_rows]

lat_r = np.radians(lats)
lng_r = np.radians(lngs)
dlat = lat_r[:, None] - lat_r[None, :]
dlng = lng_r[:, None] - lng_r[None, :]
a = np.sin(dlat/2)**2 + np.cos(lat_r[:, None]) * np.cos(lat_r[None, :]) * np.sin(dlng/2)**2
dist = 6371 * 2 * np.arcsin(np.sqrt(a))

def greedy_mclp(dist, scores, K, R):
    n = len(scores)
    cover = dist <= R
    selected, covered = [], np.zeros(n, dtype=bool)
    for _ in range(K):
        best_g, best_j = -1, -1
        for j in range(n):
            if j in selected: continue
            gain = scores[cover[j] & ~covered].sum()
            if gain > best_g: best_g, best_j = gain, j
        if best_j == -1: break
        selected.append(best_j)
        covered |= cover[best_j]
    return selected, covered, scores[covered].sum(), int(covered.sum())

print(f"\n{'='*65}")
print(f"{'R':>5} {'K':>3} {'커버':>5} {'커버위험도':>10} {'커버율':>7} {'선택'}")
print(f"{'='*65}")

mclp_rows_out = []
for R in R_VALUES:
    for K in K_VALUES:
        sel, cov, cov_score, cov_cnt = greedy_mclp(dist, mclp_scores_100, K, R)
        pct = cov_score / mclp_scores_100.sum() * 100 if mclp_scores_100.sum() > 0 else 0
        sel_str = ', '.join([f"C{cids[i]}({counts[i]}건)" for i in sel])
        print(f"{R:>5.1f} {K:>3} {cov_cnt:>3}/{n_u} {cov_score:>10.1f} {pct:>6.1f}% {sel_str}")
        mclp_rows_out.append([R, K, cov_cnt, n_u, round(cov_score, 2),
                              round(mclp_scores_100.sum(), 2), round(pct, 2),
                              '|'.join([cids[i] for i in sel]),
                              '|'.join([str(counts[i]) for i in sel])])

with open(MCLP_OUT, 'w', encoding='utf-8-sig', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['R_km','K','커버_클러스터수','전체_클러스터수','커버_위험도합',
                     '전체_위험도합','커버율(%)','선택_클러스터IDs','선택_클러스터_건수'])
    writer.writerows(mclp_rows_out)

print(f"\nMCLP 저장: {MCLP_OUT}")
