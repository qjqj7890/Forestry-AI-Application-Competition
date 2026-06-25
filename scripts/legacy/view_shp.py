import matplotlib
matplotlib.use('Agg')
import geopandas as gpd
import matplotlib.pyplot as plt

gdf = gpd.read_file('충남/44.shp', encoding='cp949')
print("shape:", gdf.shape)
print("컬럼:", list(gdf.columns))
print(gdf.head(3).drop(columns='geometry').to_string())

fig, ax = plt.subplots(1, 1, figsize=(12, 10))
gdf.plot(ax=ax, edgecolor='black', linewidth=0.1)
ax.set_title('충남 임상도')
plt.tight_layout()
plt.savefig('충남_임상도.png', dpi=150)
plt.close()
print('저장 완료: 충남_임상도.png')
