import geopandas as gpd

gdf = gpd.read_file('실폭도로_충남/TL_SPRD_RW_44_202606.shp', encoding='cp949')
print("shape:", gdf.shape)
print("컬럼:", list(gdf.columns))
print("geometry 타입:", gdf.geometry.geom_type.unique())
print(gdf.head(5).drop(columns='geometry').to_string())
