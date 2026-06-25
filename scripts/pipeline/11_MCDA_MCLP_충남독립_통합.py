import csv
import numpy as np

CSV_IN = r'd:/Gahyun/2026/산림AI 경진대회/5_충남울산_클러스터별_생태자연도.csv'
CSV_6 = r'd:/Gahyun/2026/산림AI 경진대회/6_클러스터_위험도_스코어링.csv'

K_VALUES = [3, 5, 7, 10]
R_VALUES = [1.0, 2.0]

# === 데이터 로드 ===
with open(CSV_IN, 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    header = next(reader)
    all_rows = [r for r in reader if r[0]]

chung_rows = [r for r in all_rows if r[1] == '충남']
print(f"충남 클러스터: {len(chung_rows)}개")

eco1_i = header.index('eczmGr_1등급_비율')
eco2_i = header.index('eczmGr_2등급_비율')
eco3_i = header.index('eczmGr_3등급_비율')

# === 엔트로피 MCDA 함수 ===
def run_entropy_mcda(rows, header, eco_weights, label=""):
    n = len(rows)
    eco_scores = []
    for r in rows:
        e1 = float(r[eco1_i]) if r[eco1_i] else 0
        e2 = float(r[eco2_i]) if r[eco2_i] else 0
        e3 = float(r[eco3_i]) if r[eco3_i] else 0
        eco_scores.append(eco_weights[0]*e1 + eco_weights[1]*e2 + eco_weights[2]*e3)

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
                val = (1 - val) if name == '중앙분리대_없음' else (100 - val)
            X[i, j] = val
    for i in range(n):
        X[i, m-1] = eco_scores[i]

    for i in range(n):
        if not rows[i][eco1_i]:
            X[i, m-1] = np.nanmedian(X[:, m-1])

    X_norm = np.zeros_like(X)
    for j in range(m):
        mn, mx = X[:, j].min(), X[:, j].max()
        if mx - mn > 0:
            X_norm[:, j] = (X[:, j] - mn) / (mx - mn)

    P = X_norm + 1e-10
    P = P / P.sum(axis=0)
    k = 1 / np.log(n)
    E = -k * np.array([np.sum(P[:, j] * np.log(P[:, j])) for j in range(m)])
    W = (1 - E) / (1 - E).sum()

    scores = X_norm @ W
    scores_100 = (scores - scores.min()) / (scores.max() - scores.min()) * 100

    if label:
        print(f"\n=== {label} 가중치 ===")
        for j, v in enumerate(var_names):
            print(f"  {v:<16}: {W[j]*100:.1f}%")

    return var_names, W, X_norm, scores_100, eco_scores

# === MCLP 함수 ===
def run_mclp(rows, scores, K_vals, R_vals, label=""):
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

    results = []
    if label:
        print(f"\n=== {label} MCLP ===")

    for R in R_vals:
        for K in K_vals:
            cover = dist <= R
            selected, covered = [], np.zeros(len(rows), dtype=bool)
            for _ in range(K):
                best_g, best_j = -1, -1
                for j in range(len(rows)):
                    if j in selected: continue
                    gain = scores[cover[j] & ~covered].sum()
                    if gain > best_g: best_g, best_j = gain, j
                if best_j == -1: break
                selected.append(best_j)
                covered |= cover[best_j]

            cov_score = scores[covered].sum()
            pct = cov_score / scores.sum() * 100 if scores.sum() > 0 else 0
            sel_str = ', '.join([f"C{cids[i]}({counts[i]}건)" for i in selected])

            if label:
                print(f"  R={R:.0f}km K={K}: {int(covered.sum())}/{len(rows)} 커버, {pct:.1f}% | {sel_str}")

            results.append([R, K, int(covered.sum()), len(rows), round(cov_score, 2),
                           round(scores.sum(), 2), round(pct, 2),
                           '|'.join([cids[i] for i in selected]),
                           '|'.join([str(counts[i]) for i in selected])])
    return results

def save_mcda(path, rows, header_in, var_names, X_norm, scores, eco_scores, rank_map):
    out_header = ['클러스터','지역','건수','중심위도','중심경도','평균차선수','중앙분리대비율',
                  '시가화_비율','농업_비율','산림_비율','고라니_서식적합도']
    out_header += [f'{v}_정규화' for v in var_names]
    out_header += ['위험도_점수','순위']

    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(out_header)
        for i in range(len(rows)):
            r = rows[i]
            out = [r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9],
                   round(eco_scores[i], 2)]
            out += [round(X_norm[i, j], 4) for j in range(len(var_names))]
            out += [round(scores[i], 2), rank_map[i]]
            writer.writerow(out)

def save_mclp(path, results):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['R_km','K','커버_클러스터수','전체_클러스터수','커버_위험도합',
                         '전체_위험도합','커버율(%)','선택_클러스터IDs','선택_클러스터_건수'])
        writer.writerows(results)


# ========================================
# 10번: 충남 독립 MCDA → 충남 MCLP
# ========================================
print("=" * 60)
print("10번: 충남 독립 MCDA → 충남 MCLP")
print("=" * 60)

# MCDA (1등급 0.1)
var_names_10, W_10, Xn_10, scores_10_mcda, eco_10 = run_entropy_mcda(
    chung_rows, header, (0.1, 0.45, 0.45), "10번 충남 독립 MCDA")

rank_10 = {}
for rank, i in enumerate(np.argsort(-scores_10_mcda), 1):
    rank_10[i] = rank

print(f"\n충남 MCDA 상위 10:")
for rank, i in enumerate(np.argsort(-scores_10_mcda)[:10], 1):
    r = chung_rows[i]
    print(f"  {rank:>2}위 C{r[0]:>3} 건수={r[2]:>2} 점수={scores_10_mcda[i]:.1f}")

save_mcda(r'd:/Gahyun/2026/산림AI 경진대회/10_충남_엔트로피_MCDA.csv',
          chung_rows, header, var_names_10, Xn_10, scores_10_mcda, eco_10, rank_10)

# MCLP (1등급 0)
_, _, _, scores_10_mclp, _ = run_entropy_mcda(chung_rows, header, (0.0, 0.5, 0.5))
mclp_10 = run_mclp(chung_rows, scores_10_mclp, K_VALUES, R_VALUES, "10번 충남")
save_mclp(r'd:/Gahyun/2026/산림AI 경진대회/10_충남_MCLP_결과.csv', mclp_10)


# ========================================
# 11번: 통합 MCDA(6번) → 충남만 MCLP
# ========================================
print("\n" + "=" * 60)
print("11번: 통합 MCDA(6번) → 충남만 MCLP")
print("=" * 60)

# 6번 파일에서 충남 스코어 추출
scores_11 = {}
with open(CSV_6, 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    h6 = next(reader)
    score_idx = h6.index('위험도_점수')
    rank_idx = h6.index('순위')
    for r in reader:
        if not r[0] or r[1] != '충남': continue
        scores_11[r[0]] = {'score': float(r[score_idx]), 'rank': int(r[rank_idx])}

print(f"\n통합 MCDA 기준 충남 상위 10:")
sorted_11 = sorted(scores_11.items(), key=lambda x: -x[1]['score'])
for i, (cid, v) in enumerate(sorted_11[:10], 1):
    cnt = [r[2] for r in chung_rows if r[0] == cid][0]
    print(f"  {i:>2}위 C{cid:>3} 건수={cnt:>2} 점수={v['score']:.1f} (전체순위={v['rank']}위)")

# 통합 스코어 추출 CSV
with open(r'd:/Gahyun/2026/산림AI 경진대회/11_충남_통합MCDA_스코어추출.csv',
          'w', encoding='utf-8-sig', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['클러스터','지역','건수','중심위도','중심경도','통합MCDA_점수','통합MCDA_순위(61개중)'])
    for r in chung_rows:
        if r[0] in scores_11:
            v = scores_11[r[0]]
            writer.writerow([r[0], r[1], r[2], r[3], r[4], v['score'], v['rank']])

# MCLP: 통합 스코어 사용하되 서식적합도 1등급 0으로 재계산
# 전체 61개로 엔트로피 돌린 후 충남만 추출
_, W_all, _, _, _ = run_entropy_mcda(all_rows, header, (0.1, 0.45, 0.45))

# 충남 데이터에 MCLP용 서식적합도 (1등급 0) 적용
n_c = len(chung_rows)
m = 7
score_vars = [
    ('건수', header.index('건수'), 1),
    ('평균차선수', header.index('평균차선수'), 1),
    ('중앙분리대_없음', header.index('중앙분리대비율'), -1),
    ('시가화_비율', header.index('시가화_비율'), -1),
    ('농업_비율', header.index('농업_비율'), 1),
    ('산림_비율', header.index('산림_비율'), 1),
]

X_c = np.zeros((n_c, m))
for j, (name, col_idx, direction) in enumerate(score_vars):
    for i, r in enumerate(chung_rows):
        val = float(r[col_idx]) if r[col_idx] else 0
        if direction == -1:
            val = (1 - val) if name == '중앙분리대_없음' else (100 - val)
        X_c[i, j] = val

for i, r in enumerate(chung_rows):
    e2 = float(r[eco2_i]) if r[eco2_i] else 0
    e3 = float(r[eco3_i]) if r[eco3_i] else 0
    X_c[i, m-1] = 0.5*e2 + 0.5*e3
    if not r[eco1_i]:
        X_c[i, m-1] = np.nanmedian(X_c[:, m-1])

# 전체 기준 min-max
X_all = np.zeros((len(all_rows), m))
for j, (name, col_idx, direction) in enumerate(score_vars):
    for i, r in enumerate(all_rows):
        val = float(r[col_idx]) if r[col_idx] else 0
        if direction == -1:
            val = (1 - val) if name == '중앙분리대_없음' else (100 - val)
        X_all[i, j] = val
for i, r in enumerate(all_rows):
    e2 = float(r[eco2_i]) if r[eco2_i] else 0
    e3 = float(r[eco3_i]) if r[eco3_i] else 0
    X_all[i, m-1] = 0.5*e2 + 0.5*e3

for j in range(m):
    mn, mx = X_all[:, j].min(), X_all[:, j].max()
    if mx - mn > 0:
        X_c[:, j] = (X_c[:, j] - mn) / (mx - mn)

scores_11_mclp = X_c @ W_all
scores_11_100 = (scores_11_mclp - scores_11_mclp.min()) / (scores_11_mclp.max() - scores_11_mclp.min()) * 100

mclp_11 = run_mclp(chung_rows, scores_11_100, K_VALUES, R_VALUES, "11번 충남 (통합MCDA)")
save_mclp(r'd:/Gahyun/2026/산림AI 경진대회/11_충남_MCLP_통합MCDA기반.csv', mclp_11)

print("\n완료!")
