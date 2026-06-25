import csv
import numpy as np
import json

CSV_IN = r'd:/Gahyun/2026/산림AI 경진대회/5_충남울산_클러스터별_생태자연도.csv'
MCDA_OUT = r'd:/Gahyun/2026/산림AI 경진대회/8_울산_엔트로피_MCDA.csv'
MCLP_OUT = r'd:/Gahyun/2026/산림AI 경진대회/8_울산_MCLP_결과.csv'

K_VALUES = [3, 5, 7]
R_VALUES = [1.0, 2.0]

# === 울산만 추출 ===
with open(CSV_IN, 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    header = next(reader)
    all_rows = [r for r in reader if r[0]]

rows = [r for r in all_rows if r[1] == '울산']
print(f"울산 클러스터: {len(rows)}개")

# === 엔트로피 MCDA (MCDA용: 1등급 0.1) ===
def run_entropy_mcda(rows, header, eco_weights):
    """eco_weights = (w1등급, w2등급, w3등급)"""
    n = len(rows)

    eco1_i = header.index('eczmGr_1등급_비율')
    eco2_i = header.index('eczmGr_2등급_비율')
    eco3_i = header.index('eczmGr_3등급_비율')

    eco_scores = []
    for r in rows:
        e1 = float(r[eco1_i]) if r[eco1_i] else 0
        e2 = float(r[eco2_i]) if r[eco2_i] else 0
        e3 = float(r[eco3_i]) if r[eco3_i] else 0
        eco_scores.append(eco_weights[0]*e1 + eco_weights[1]*e2 + eco_weights[2]*e3)

    # 변수 정의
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

    X = np.zeros((n, m))
    for j, (name, col_idx, direction) in enumerate(score_vars):
        for i, r in enumerate(rows):
            val = float(r[col_idx]) if r[col_idx] else 0
            if direction == -1:
                if name == '중앙분리대_없음':
                    val = 1 - val
                else:
                    val = 100 - val
            X[i, j] = val

    for i in range(n):
        X[i, m-1] = eco_scores[i]

    # 결측 처리
    for i in range(n):
        if not rows[i][eco1_i]:
            X[i, m-1] = np.nanmedian(X[:, m-1])

    # Min-Max 정규화
    X_norm = np.zeros_like(X)
    for j in range(m):
        col = X[:, j]
        mn, mx = col.min(), col.max()
        if mx - mn > 0:
            X_norm[:, j] = (col - mn) / (mx - mn)

    # 엔트로피 가중치
    P = X_norm + 1e-10
    P = P / P.sum(axis=0)
    k = 1 / np.log(n)
    E = np.zeros(m)
    for j in range(m):
        E[j] = -k * np.sum(P[:, j] * np.log(P[:, j]))
    D = 1 - E
    W = D / D.sum()

    # 가중합
    scores = X_norm @ W
    scores_100 = (scores - scores.min()) / (scores.max() - scores.min()) * 100

    return var_names, W, X_norm, scores_100, eco_scores

# MCDA 실행 (1등급 0.1)
var_names, W, X_norm, scores_mcda, eco_mcda = run_entropy_mcda(rows, header, (0.1, 0.45, 0.45))

print(f"\n=== 울산 엔트로피 가중치 (MCDA용, 1등급=0.1) ===")
for j, name in enumerate(var_names):
    print(f"  {name:<16}: {W[j]*100:.1f}%")

# 순위
rank_map = {}
sorted_idx = np.argsort(-scores_mcda)
for rank, i in enumerate(sorted_idx, 1):
    rank_map[i] = rank

print(f"\n=== 울산 위험도 순위 (MCDA) ===")
for rank, i in enumerate(sorted_idx, 1):
    r = rows[i]
    print(f"  {rank:>2}위 C{r[0]:>3} 건수={r[2]:>2} 점수={scores_mcda[i]:.1f}")

# MCDA CSV 저장
mcda_header = ['클러스터','지역','건수','중심위도','중심경도','평균차선수','중앙분리대비율',
               '시가화_비율','농업_비율','산림_비율','고라니_서식적합도_MCDA']
mcda_header += [f'{v}_정규화' for v in var_names]
mcda_header += ['위험도_점수','순위']

with open(MCDA_OUT, 'w', encoding='utf-8-sig', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(mcda_header)
    for i in range(len(rows)):
        r = rows[i]
        out = [r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9],
               round(eco_mcda[i], 2)]
        out += [round(X_norm[i, j], 4) for j in range(len(var_names))]
        out += [round(scores_mcda[i], 2), rank_map[i]]
        writer.writerow(out)

print(f"\nMCDA 저장: {MCDA_OUT}")

# === MCLP (1등급 0, 서식적합도 재계산) ===
_, _, _, scores_mclp, _ = run_entropy_mcda(rows, header, (0.0, 0.5, 0.5))

print(f"\n=== MCLP용 스코어 (1등급=0) ===")
for rank, i in enumerate(np.argsort(-scores_mclp), 1):
    r = rows[i]
    print(f"  {rank:>2}위 C{r[0]:>3} MCDA={scores_mcda[i]:.1f} → MCLP={scores_mclp[i]:.1f}")

# Haversine 거리
lats = np.array([float(r[3]) for r in rows])
lngs = np.array([float(r[4]) for r in rows])
cids = [r[0] for r in rows]
counts = [int(r[2]) for r in rows]

lat_r = np.radians(lats)
lng_r = np.radians(lngs)
dlat = lat_r[:, None] - lat_r[None, :]
dlng = lng_r[:, None] - lng_r[None, :]
a = np.sin(dlat/2)**2 + np.cos(lat_r[:, None]) * np.cos(lat_r[None, :]) * np.sin(dlng/2)**2
dist = 6371 * 2 * np.arcsin(np.sqrt(a))

# Greedy MCLP
def greedy_mclp(dist, scores, K, R):
    n = len(scores)
    cover = dist <= R
    selected = []
    covered = np.zeros(n, dtype=bool)
    for _ in range(K):
        best_g, best_j = -1, -1
        for j in range(n):
            if j in selected: continue
            gain = scores[cover[j] & ~covered].sum()
            if gain > best_g:
                best_g, best_j = gain, j
        if best_j == -1: break
        selected.append(best_j)
        covered |= cover[best_j]
    return selected, covered, scores[covered].sum(), int(covered.sum())

print(f"\n{'='*65}")
print(f"{'R':>5} {'K':>3} {'커버':>5} {'커버위험도':>10} {'커버율':>7} {'선택'}")
print(f"{'='*65}")

mclp_rows = []
for R in R_VALUES:
    for K in K_VALUES:
        sel, cov, cov_score, cov_cnt = greedy_mclp(dist, scores_mclp, K, R)
        pct = cov_score / scores_mclp.sum() * 100
        sel_str = ', '.join([f"C{cids[i]}({counts[i]}건)" for i in sel])
        print(f"{R:>5.1f} {K:>3} {cov_cnt:>3}/{len(rows)} {cov_score:>10.1f} {pct:>6.1f}% {sel_str}")
        mclp_rows.append([R, K, cov_cnt, len(rows), round(cov_score, 2),
                          round(scores_mclp.sum(), 2), round(pct, 2),
                          '|'.join([cids[i] for i in sel]),
                          '|'.join([str(counts[i]) for i in sel])])

with open(MCLP_OUT, 'w', encoding='utf-8-sig', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['R_km','K','커버_클러스터수','전체_클러스터수','커버_위험도합',
                     '전체_위험도합','커버율(%)','선택_클러스터IDs','선택_클러스터_건수'])
    writer.writerows(mclp_rows)

print(f"\nMCLP 저장: {MCLP_OUT}")
