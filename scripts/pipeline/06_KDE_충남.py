import csv
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import font_manager
from scipy.stats import gaussian_kde

# 한글 폰트
font_path = 'C:/Windows/Fonts/malgun.ttf'
font_prop = font_manager.FontProperties(fname=font_path)
plt.rcParams['font.family'] = font_prop.get_name()
plt.rcParams['axes.unicode_minus'] = False

CSV_PATH = r'd:/Gahyun/2026/산림AI 경진대회/충청남도_차선_피복도.csv'
OUT_PATH = r'd:/Gahyun/2026/산림AI 경진대회/충청남도_KDE_히트맵.png'

# === 데이터 로드 ===
lats, lngs = [], []
with open(CSV_PATH, 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    for row in reader:
        lats.append(float(row[3]))
        lngs.append(float(row[4]))

lats = np.array(lats)
lngs = np.array(lngs)
print(f"포인트 수: {len(lats)}")

# === KDE 수행 ===
# 위경도를 km 단위로 스케일링 후 bandwidth 설정
lat_km = lats * 111.32
lng_km = lngs * 111.32 * np.cos(np.radians(np.mean(lats)))

coords_km = np.vstack([lng_km, lat_km])
kde = gaussian_kde(coords_km, bw_method=0.03)  # ~1.5km bandwidth

# 그리드 생성
margin = 0.05
x_min, x_max = lngs.min() - margin, lngs.max() + margin
y_min, y_max = lats.min() - margin, lats.max() + margin

grid_x = np.linspace(x_min, x_max, 500)
grid_y = np.linspace(y_min, y_max, 500)
xx, yy = np.meshgrid(grid_x, grid_y)

# 그리드를 km 단위로 변환 후 KDE 평가
xx_km = xx * 111.32 * np.cos(np.radians(np.mean(lats)))
yy_km = yy * 111.32
grid_coords_km = np.vstack([xx_km.ravel(), yy_km.ravel()])
zz = kde(grid_coords_km).reshape(xx.shape)

# === 시각화 ===
fig, ax = plt.subplots(1, 1, figsize=(14, 12))

contour = ax.contourf(xx, yy, zz, levels=30, cmap='YlOrRd', alpha=0.8)
ax.scatter(lngs, lats, c='black', s=5, alpha=0.4, zorder=5)

cbar = plt.colorbar(contour, ax=ax, shrink=0.7, label='로드킬 밀도')
ax.set_xlabel('경도', fontsize=12)
ax.set_ylabel('위도', fontsize=12)
ax.set_title('충청남도 고라니 로드킬 KDE 핫스팟 분석 (반경 ~1.5km)', fontsize=15, fontweight='bold')
ax.set_aspect('equal')

plt.tight_layout()
plt.savefig(OUT_PATH, dpi=200, bbox_inches='tight')
print(f"히트맵 저장: {OUT_PATH}")
plt.close()

# === 피크 지점 추출 (상위 10개) ===
flat_idx = np.argsort(zz.ravel())[::-1]
peaks = []
min_dist_deg = 0.015  # ~1.5km 간격

for idx in flat_idx:
    py, px = divmod(idx, zz.shape[1])
    peak_lng, peak_lat = grid_x[px], grid_y[py]

    too_close = False
    for p in peaks:
        if np.sqrt((peak_lat - p[0])**2 + (peak_lng - p[1])**2) < min_dist_deg:
            too_close = True
            break

    if not too_close:
        density = zz[py, px]
        peaks.append((peak_lat, peak_lng, density))
        if len(peaks) >= 10:
            break

print("\n=== KDE 밀도 피크 상위 10개 ===")
for i, (lat, lng, d) in enumerate(peaks):
    print(f"  {i+1}. ({lat:.4f}, {lng:.4f}) 밀도={d:.6f}")
