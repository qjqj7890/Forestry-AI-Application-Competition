import pandas as pd
import folium

# 1. 정밀보정완료 데이터 로드
df = pd.read_csv('로드킬데이터_2.5km_충청_정밀보정완료.csv', encoding='utf-8-sig')

# 2. 지도 초기화 (충청권 중심점 설정)
m = folium.Map(location=[36.63, 127.38], zoom_start=9, tiles='OpenStreetMap')

# 3. 전체 258개 정밀보정 좌표를 지도에 마커로 추가
for idx, row in df.dropna(subset=['위도', '경도']).iterrows():
    popup_html = f"""
    <div style='font-family: Arial; font-size: 12px; width: 180px;'>
        <h4 style='margin:0 0 5px 0; color:#1a73e8;'>{row['노선명']}</h4>
        <b>구간:</b> {row['구간']} km<br>
        <b>발생건수:</b> {row['발생건수']} 건<br>
        <b>위도:</b> {row['위도']:.6f}<br>
        <b>경도:</b> {row['경도']:.6f}
    </div>
    """
    
    # 노선별로 마커 색상을 다르게 지정하여 가시성 확보
    color_map = {
        '경부선': 'red', 
        '당진대전선': 'blue', 
        '서산영덕선(대전당진)': 'blue',  # 당진대전선과 공유
        '중부선': 'green', 
        '서해안선': 'purple', 
        '서천공주선': 'orange', 
        '중앙선': 'darkred',
        '대전남부순환선': 'darkblue', 
        '중부내륙선': 'darkgreen', 
        '청주상주선': 'pink', 
        '서산영덕선(청주상주)': 'pink',   # 청주상주선과 공유
        '청주영덕선': 'darkpurple', 
        '평택제천선': 'black', 
        '호남지선': 'lightred'
    }
    marker_color = color_map.get(row['노선명'], 'cadetblue')
    
    folium.CircleMarker(
        location=[row['위도'], row['경도']],
        radius=4,
        color=marker_color,
        fill=True,
        fill_color=marker_color,
        fill_opacity=0.8,
        popup=folium.Popup(popup_html, max_width=250),
        tooltip=f"{row['노선명']} {row['구간']}km"
    ).add_to(m)

# 4. HTML 파일 저장
m.save('충청_로드킬_정밀보정_구글맵 대조지도.html')
print("지도 파일 생성 완료: '충청_로드킬_정밀보정_구글맵 대조지도.html' 파일을 열어보세요.")