import csv
import numpy as np
from itertools import combinations
import json

CSV_IN = r'd:/Gahyun/2026/산림AI 경진대회/6_클러스터_위험도_스코어링.csv'
CSV_OUT = r'd:/Gahyun/2026/산림AI 경진대회/7_MCLP_결과.csv'

K_VALUES = [3, 5, 7, 10]
R_VALUES = [1.0, 2.0]  # km

# === 데이터 로드 ===
with open(CSV_IN, 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    header = next(reader)
    rows = [r for r in reader if r[0]]

n = len(rows)
cids = [r[0] for r in rows]
regions = [r[1] for r in rows]
lats = np.array([float(r[3]) for r in rows])
lngs = np.array([float(r[4]) for r in rows])
scores = np.array([float(r[-2]) for r in rows])  # 위험도_점수
counts = np.array([int(r[2]) for r in rows])

print(f"클러스터 {n}개, 총 위험도={scores.sum():.1f}")

# === Haversine 거리 행렬 ===
def haversine_matrix(lats, lngs):
    lat_r = np.radians(lats)
    lng_r = np.radians(lngs)
    dlat = lat_r[:, None] - lat_r[None, :]
    dlng = lng_r[:, None] - lng_r[None, :]
    a = np.sin(dlat/2)**2 + np.cos(lat_r[:, None]) * np.cos(lat_r[None, :]) * np.sin(dlng/2)**2
    return 6371 * 2 * np.arcsin(np.sqrt(a))

dist = haversine_matrix(lats, lngs)
print(f"거리 행렬: {dist.shape}, 최소={dist[dist>0].min():.2f}km, 최대={dist.max():.1f}km")

# === Greedy MCLP ===
def greedy_mclp(dist, scores, K, R):
    n = len(scores)
    cover_matrix = dist <= R
    selected = []
    covered = np.zeros(n, dtype=bool)

    for _ in range(K):
        best_gain = -1
        best_j = -1
        for j in range(n):
            if j in selected:
                continue
            new_covered = cover_matrix[j] & ~covered
            gain = scores[new_covered].sum()
            if gain > best_gain:
                best_gain = gain
                best_j = j
        if best_j == -1:
            break
        selected.append(best_j)
        covered |= cover_matrix[best_j]

    total_covered_score = scores[covered].sum()
    total_covered_count = int(covered.sum())
    return selected, covered, total_covered_score, total_covered_count

# === 전체 시나리오 실행 ===
results = {}  # (R, K) -> {selected, covered_score, covered_count, coverage_pct}

print(f"\n{'='*70}")
print(f"{'R(km)':>6} {'K':>3} {'커버클러스터':>10} {'커버위험도':>10} {'커버율':>8} {'선택된 클러스터'}")
print(f"{'='*70}")

for R in R_VALUES:
    for K in K_VALUES:
        sel, cov, cov_score, cov_count = greedy_mclp(dist, scores, K, R)
        pct = cov_score / scores.sum() * 100

        sel_info = [f"C{cids[i]}({regions[i]},{counts[i]}건)" for i in sel]
        print(f"{R:>6.1f} {K:>3} {cov_count:>10}/{n} {cov_score:>10.1f} {pct:>7.1f}% {', '.join(sel_info)}")

        results[(R, K)] = {
            'selected_idx': sel,
            'selected_ids': [cids[i] for i in sel],
            'selected_regions': [regions[i] for i in sel],
            'selected_scores': [float(scores[i]) for i in sel],
            'selected_counts': [int(counts[i]) for i in sel],
            'selected_lats': [float(lats[i]) for i in sel],
            'selected_lngs': [float(lngs[i]) for i in sel],
            'covered_count': cov_count,
            'covered_score': float(cov_score),
            'coverage_pct': float(pct),
            'covered_mask': cov.tolist()
        }

# === CSV 저장 ===
with open(CSV_OUT, 'w', encoding='utf-8-sig', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['R_km', 'K', '커버_클러스터수', '전체_클러스터수', '커버_위험도합',
                     '전체_위험도합', '커버율(%)', '선택_클러스터IDs', '선택_클러스터_건수'])
    for R in R_VALUES:
        for K in K_VALUES:
            res = results[(R, K)]
            writer.writerow([
                R, K, res['covered_count'], n,
                round(res['covered_score'], 2), round(scores.sum(), 2),
                round(res['coverage_pct'], 2),
                '|'.join(res['selected_ids']),
                '|'.join(str(c) for c in res['selected_counts'])
            ])

print(f"\nCSV 저장: {CSV_OUT}")

# === JSON 저장 (HTML 시각화용) ===
# 클러스터 기본 정보
clusters_json = []
for i in range(n):
    clusters_json.append({
        'id': int(cids[i]), 'region': regions[i], 'cnt': int(counts[i]),
        'lat': float(lats[i]), 'lng': float(lngs[i]), 'score': float(scores[i])
    })

for R in R_VALUES:
    map_data = {
        'clusters': clusters_json,
        'R_km': R,
        'scenarios': {}
    }
    for K in K_VALUES:
        res = results[(R, K)]
        map_data['scenarios'][str(K)] = {
            'selected': res['selected_idx'],
            'covered': res['covered_mask'],
            'coverage_pct': round(res['coverage_pct'], 1)
        }

    json_path = f'd:/Gahyun/2026/산림AI 경진대회/mclp_R{int(R)}km.json'
    with open(json_path, 'w', encoding='utf-8') as jf:
        json.dump(map_data, jf, ensure_ascii=False)
    print(f"JSON 저장: {json_path}")
