# Forestry AI Application Competition

**Ecological corridor location optimization model**

고라니 로드킬 데이터 기반 생태통로 최적 입지 선정 모델

## Overview
충청남도·울산 지역의 야생동물(고라니) 차량 충돌 데이터를 분석하여, DBSCAN 클러스터링 → 엔트로피 가중 MCDA → MCLP 최적 배치를 통해 생태통로 설치 최적 위치를 도출하는 프로젝트입니다.

## Data Structure

```
data/
├── legacy_highway_analysis/    # 이전 분석: 고속도로 구간별 로드킬 (참고용)
├── preprocessing/              # 전처리: 야생동물 구조 데이터 (충청·울산)
├── analysis/                   # 분석: DBSCAN → MCDA → MCLP 결과
└── existing_corridors/         # 기존 생태통로 위치 데이터
```

## Pipeline

![분석 파이프라인](docs/flowchart.png)

1. **Data Collection** — 충청남도·울산 야생동물 구조 데이터 (고라니, 차량충돌), 토지피복도, 생태자연도, 도로 구조 정보
2. **Preprocessing** — DMS→DD 좌표 변환, 500m 버퍼 토지피복 비율 산출, 생태자연도 등급 결합, 차선수·중앙분리대 수작업 조사
3. **DBSCAN Clustering** — eps=1km, min_samples=3 → 충남 49 + 울산 12 = 61개 클러스터
4. **Entropy-weighted MCDA** — 7개 피처 자동 가중치 산출, 위험도 스코어링, 다중공선성 검토
5. **MCLP Optimization** — 생태통로 최적 배치 (K=3,5,7,10 / R=1,2km 시나리오)
6. **Visualization** — Leaflet 대시보드 (독립/통합 모델, 시나리오 토글, 위성뷰)
