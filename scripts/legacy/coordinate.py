import pandas as pd
import requests
from tqdm import tqdm

rdk = pd.read_csv('로드킬데이터_사고잦은구간(2019-2025).csv', encoding='cp949')
park = pd.read_csv('국립공원공단_국립공원 로드킬 정보_20231220.csv', encoding='cp949')
cross = pd.read_csv('생태통로 시설정보 목록_충청.csv', encoding='cp949')

KAKAO_MAP_API_KEY = '9d173ba456f2c9a4172ca86dd259f03a'
result = pd.DataFrame()

address = '충청북도 충주시 신니면 화석리 산 58-3'
url = f"https://dapi.kakao.com/v2/local/search/address.json?query={address}"
headers = {"Authorization": f"KakaoAK {KAKAO_MAP_API_KEY }"}

response = requests.get(url, headers=headers)
print("응답 상태 코드:", response.status_code)
print("상세 메시지:", response.text)



# 주소 리스트 추출
address_list = cross['주소']

# 지오코딩 결과 저장할 빈 리스트 생성
geocode_results = []

# 지오코딩 API 호출 및 결과 처리
for address in address_list:
    res = requests.get(
        'https://dapi.kakao.com/v2/local/search/address.json',
        params={'query': address},
        headers={'Authorization': f'KakaoAK {KAKAO_MAP_API_KEY}'}
    )
    
    # JSON 데이터를 딕셔너리로 파싱
    coord = res.json()

    # 기본값 설정 (데이터가 없을 경우 None으로 유지)
    address_name, x, y = None, None, None

    # 'documents' 내에 정보가 있을 때만 처리
    if 'documents' in coord and coord['documents']:
        for doc in coord['documents']:
            try:
                if doc.get('road_address') and all(key in doc['road_address'] for key in ['address_name', 'x', 'y']):
                    address_name = doc['road_address']['address_name']
                    x = doc['road_address']['x']
                    y = doc['road_address']['y']
                    break
                elif doc.get('address') and all(key in doc['address'] for key in ['address_name', 'x', 'y']):
                    address_name = doc['address']['address_name']
                    x = doc['address']['x']
                    y = doc['address']['y']
                    break
            except KeyError:
                print(f"필드가 누락된 항목을 건너뜁니다: {doc}")

    # 결과 리스트에 추가
    geocode_results.append({'address_name': address_name, 'x': x, 'y': y})

# 지오코딩 결과를 데이터프레임으로 변환
geocode_df = pd.DataFrame(geocode_results)

# 기존 place 데이터에 지오코딩 결과 열 추가
place_with_geocode = pd.concat([cross, geocode_df], axis=1)

print("지오코딩 완료! place_with_geocode를 확인하세요.")

# 결과를 CSV 파일로 저장
place_with_geocode.to_csv("geocoding_result_with_original.csv", encoding="euc-kr", index=False)
