import csv
import numpy as np
from sklearn.cluster import DBSCAN
import matplotlib.pyplot as plt
from matplotlib import font_manager

# 한글 폰트
font_path = 'C:/Windows/Fonts/malgun.ttf'
font_prop = font_manager.FontProperties(fname=font_path)
plt.rcParams['font.family'] = font_prop.get_name()
plt.rcParams['axes.unicode_minus'] = False

CSV_IN = r'd:/Gahyun/2026/산림AI 경진대회/충청남도_차선_피복도.csv'
CSV_OUT = r'd:/Gahyun/2026/산림AI 경진대회/충청남도_DBSCAN_클러스터.csv'
MAP_OUT = r'd:/Gahyun/2026/산림AI 경진대회/충청남도_DBSCAN_지도.png'
SUMMARY_OUT = r'd:/Gahyun/2026/산림AI 경진대회/충청남도_클러스터_집계.csv'

EPS_KM = 1.0       # 반경 1km
MIN_SAMPLES = 3     # 최소 3건

# === 데이터 로드 ===
with open(CSV_IN, 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    rows = list(reader)

lats = np.array([float(r[3]) for r in rows])
lngs = np.array([float(r[4]) for r in rows])
print(f"포인트 수: {len(lats)}")

# === DBSCAN (haversine 근사: 위경도를 라디안 변환) ===
coords_rad = np.radians(np.column_stack([lats, lngs]))
eps_rad = EPS_KM / 6371.0  # km → 라디안

db = DBSCAN(eps=eps_rad, min_samples=MIN_SAMPLES, metric='haversine')
labels = db.fit_predict(coords_rad)

n_clusters = len(set(labels) - {-1})
n_noise = np.sum(labels == -1)
print(f"클러스터 수: {n_clusters}")
print(f"노이즈 포인트: {n_noise} ({n_noise/len(labels)*100:.1f}%)")

# === 포인트별 클러스터 번호 추가한 CSV 저장 ===
with open(CSV_OUT, 'w', encoding='utf-8', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(header + ['클러스터'])
    for row, label in zip(rows, labels):
        writer.writerow(row + [label])

print(f"포인트별 CSV 저장: {CSV_OUT}")

# === 클러스터별 집계 ===
lane_col = header.index('차선수')
median_col = header.index('중앙분리대유무')
cover_cols = ['시가화_비율', '농업_비율', '산림_비율', '초지_비율', '습지_비율', '나지_비율', '수역_비율']
cover_idxs = [header.index(c) for c in cover_cols]

summary_header = ['클러스터', '건수', '중심위도', '중심경도', '평균차선수', '중앙분리대비율'] + cover_cols
summary_rows = []

for cid in range(n_clusters):
    mask = labels == cid
    c_lats = lats[mask]
    c_lngs = lngs[mask]
    c_rows = [rows[i] for i in range(len(rows)) if mask[i]]

    count = len(c_rows)
    center_lat = np.mean(c_lats)
    center_lng = np.mean(c_lngs)

    lanes = []
    medians = []
    covers = [[] for _ in cover_cols]

    for r in c_rows:
        try:
            lanes.append(float(r[lane_col]))
        except:
            pass
        try:
            medians.append(float(r[median_col]))
        except:
            pass
        for j, ci in enumerate(cover_idxs):
            try:
                covers[j].append(float(r[ci]))
            except:
                pass

    avg_lane = np.mean(lanes) if lanes else 0
    median_ratio = np.mean(medians) if medians else 0
    avg_covers = [round(np.mean(c), 2) if c else 0 for c in covers]

    summary_rows.append([
        cid, count, round(center_lat, 6), round(center_lng, 6),
        round(avg_lane, 1), round(median_ratio, 2)
    ] + avg_covers)

summary_rows.sort(key=lambda x: x[1], reverse=True)

with open(SUMMARY_OUT, 'w', encoding='utf-8', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(summary_header)
    writer.writerows(summary_rows)

print(f"클러스터 집계 CSV 저장: {SUMMARY_OUT}")
print(f"\n=== 상위 10개 클러스터 ===")
print(f"{'#':>3} {'건수':>4} {'위도':>10} {'경도':>11} {'차선':>4} {'분리대':>5} {'산림%':>5} {'농업%':>5}")
for r in summary_rows[:10]:
    print(f"{r[0]:>3} {r[1]:>4} {r[2]:>10.4f} {r[3]:>11.4f} {r[4]:>4.1f} {r[5]:>5.2f} {r[8]:>5.1f} {r[7]:>5.1f}")

# === 시각화 ===
fig, ax = plt.subplots(figsize=(14, 12))

noise_mask = labels == -1
ax.scatter(lngs[noise_mask], lats[noise_mask], c='gray', s=10, alpha=0.3, label=f'노이즈 ({n_noise}건)')

cmap = plt.colormaps['tab20'].resampled(n_clusters)
for cid in range(n_clusters):
    mask = labels == cid
    count = np.sum(mask)
    ax.scatter(lngs[mask], lats[mask], c=[cmap(cid)], s=20 + count * 3, alpha=0.7, edgecolors='black', linewidths=0.3)

for r in summary_rows[:10]:
    ax.annotate(f"C{r[0]}({r[1]}건)", (r[3], r[2]),
                fontsize=8, fontweight='bold', color='red',
                xytext=(5, 5), textcoords='offset points')

ax.set_xlabel('경도', fontsize=12)
ax.set_ylabel('위도', fontsize=12)
ax.set_title(f'충청남도 고라니 로드킬 DBSCAN 클러스터링 (eps={EPS_KM}km, min={MIN_SAMPLES}건)\n'
             f'클러스터 {n_clusters}개, 노이즈 {n_noise}건', fontsize=14, fontweight='bold')
ax.set_aspect('equal')
ax.legend(loc='lower right')

plt.tight_layout()
plt.savefig(MAP_OUT, dpi=200, bbox_inches='tight')
print(f"\n지도 저장: {MAP_OUT}")
plt.close()
