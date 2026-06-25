# -*- coding: utf-8 -*-
"""
울산 고라니 로드킬 DBSCAN 클러스터링
- 입력: 03_울산_차선_피복도.csv
- 출력:
  - 05_울산_DBSCAN_클러스터.csv (원본 + 클러스터 번호)
  - 06_울산_클러스터_집계.csv (클러스터별 요약)
  - 07_울산_DBSCAN_지도.png
"""
import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from sklearn.cluster import DBSCAN

sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(r"C:\Users\user2211\Desktop\산림청ai2026")
CSV_IN = BASE / "03_울산_차선_피복도.csv"
CSV_OUT = BASE / "05_울산_DBSCAN_클러스터.csv"
MAP_OUT = BASE / "07_울산_DBSCAN_지도.png"
SUMMARY_OUT = BASE / "06_울산_클러스터_집계.csv"

EPS_KM = 1.0
MIN_SAMPLES = 3

EXCLUDE_OUTSIDE_ULSAN = True
ULSAN_LAT_RANGE = (35.30, 35.75)
ULSAN_LON_RANGE = (129.00, 129.50)
OUTSIDE_LABEL = -2

COVER_COLS = [
    "시가화_비율",
    "농업_비율",
    "산림_비율",
    "초지_비율",
    "습지_비율",
    "나지_비율",
    "수역_비율",
]


def setup_korean_font():
    font_path = Path("C:/Windows/Fonts/malgun.ttf")
    if font_path.exists():
        font_prop = font_manager.FontProperties(fname=str(font_path))
        plt.rcParams["font.family"] = font_prop.get_name()
    plt.rcParams["axes.unicode_minus"] = False


def is_inside_ulsan(lat, lng):
    return (
        ULSAN_LAT_RANGE[0] <= lat <= ULSAN_LAT_RANGE[1]
        and ULSAN_LON_RANGE[0] <= lng <= ULSAN_LON_RANGE[1]
    )


def to_float(value):
    if value is None:
        return None
    text = str(value).strip()
    if text == "":
        return None
    return float(value)


def load_rows():
    with open(CSV_IN, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = list(reader)
    return header, rows


def main():
    setup_korean_font()

    print("=== 1. 데이터 로드 ===")
    header, rows = load_rows()

    lat_col = header.index("구조위도")
    lng_col = header.index("구조경도")
    lane_col = header.index("차선수")
    median_col = header.index("중앙분리대유무")
    cover_idxs = [header.index(c) for c in COVER_COLS]

    row_labels = [None] * len(rows)
    target_indices = []
    lats, lngs = [], []

    for i, row in enumerate(rows):
        lat = float(row[lat_col])
        lng = float(row[lng_col])

        if EXCLUDE_OUTSIDE_ULSAN and not is_inside_ulsan(lat, lng):
            row_labels[i] = OUTSIDE_LABEL
            continue

        target_indices.append(i)
        lats.append(lat)
        lngs.append(lng)

    lats = np.array(lats)
    lngs = np.array(lngs)
    excluded = sum(label == OUTSIDE_LABEL for label in row_labels)
    print(f"  전체: {len(rows)}건, 클러스터링 대상: {len(lats)}건, 권역 밖: {excluded}건")

    if len(lats) == 0:
        raise ValueError("DBSCAN에 사용할 포인트가 없습니다.")

    print("=== 2. DBSCAN 수행 ===")
    coords_rad = np.radians(np.column_stack([lats, lngs]))
    eps_rad = EPS_KM / 6371.0

    db = DBSCAN(eps=eps_rad, min_samples=MIN_SAMPLES, metric="haversine")
    labels = db.fit_predict(coords_rad)

    for idx, label in zip(target_indices, labels):
        row_labels[idx] = int(label)

    n_clusters = len(set(labels) - {-1})
    n_noise = int(np.sum(labels == -1))
    print(f"  클러스터 수: {n_clusters}")
    print(f"  노이즈: {n_noise}건 ({n_noise / len(labels) * 100:.1f}%)")

    print("=== 3. 포인트별 CSV 저장 ===")
    with open(CSV_OUT, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header + ["클러스터"])
        for row, label in zip(rows, row_labels):
            writer.writerow(row + [label])
    print(f"  저장: {CSV_OUT}")

    print("=== 4. 클러스터 집계 ===")
    summary_header = [
        "클러스터",
        "건수",
        "중심위도",
        "중심경도",
        "평균차선수",
        "중앙분리대비율",
        *COVER_COLS,
    ]
    summary_rows = []

    for cid in range(n_clusters):
        mask = labels == cid
        c_lats = lats[mask]
        c_lngs = lngs[mask]
        c_rows = [rows[target_indices[j]] for j in range(len(target_indices)) if labels[j] == cid]

        lanes, medians = [], []
        covers = [[] for _ in COVER_COLS]

        for r in c_rows:
            lane = to_float(r[lane_col])
            median = to_float(r[median_col])
            if lane is not None:
                lanes.append(lane)
            if median is not None:
                medians.append(median)
            for j, ci in enumerate(cover_idxs):
                val = to_float(r[ci])
                if val is not None:
                    covers[j].append(val)

        summary_rows.append(
            [
                cid,
                int(mask.sum()),
                round(float(np.mean(c_lats)), 6),
                round(float(np.mean(c_lngs)), 6),
                round(float(np.mean(lanes)), 1) if lanes else 0,
                round(float(np.mean(medians)), 2) if medians else 0,
                *[round(float(np.mean(c)), 2) if c else 0 for c in covers],
            ]
        )

    summary_rows.sort(key=lambda x: x[1], reverse=True)

    with open(SUMMARY_OUT, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(summary_header)
        writer.writerows(summary_rows)
    print(f"  저장: {SUMMARY_OUT}")

    print("\n=== 상위 10개 클러스터 ===")
    print(f"{'#':>3} {'건수':>4} {'위도':>10} {'경도':>11} {'차선':>4} {'분리대':>5} {'산림%':>5} {'농업%':>5}")
    for r in summary_rows[:10]:
        print(
            f"{r[0]:>3} {r[1]:>4} {r[2]:>10.4f} {r[3]:>11.4f} "
            f"{r[4]:>4.1f} {r[5]:>5.2f} {r[8]:>5.1f} {r[7]:>5.1f}"
        )

    print("=== 5. 지도 저장 ===")
    fig, ax = plt.subplots(figsize=(14, 12))

    noise_mask = labels == -1
    ax.scatter(
        lngs[noise_mask],
        lats[noise_mask],
        c="gray",
        s=10,
        alpha=0.3,
        label=f"노이즈 ({n_noise}건)",
    )

    cmap = plt.colormaps["tab20"].resampled(max(n_clusters, 1))
    for cid in range(n_clusters):
        mask = labels == cid
        count = int(mask.sum())
        ax.scatter(
            lngs[mask],
            lats[mask],
            c=[cmap(cid)],
            s=20 + count * 3,
            alpha=0.7,
            edgecolors="black",
            linewidths=0.3,
        )

    for r in summary_rows[:10]:
        ax.annotate(
            f"C{r[0]}({r[1]}건)",
            (r[3], r[2]),
            fontsize=8,
            fontweight="bold",
            color="red",
            xytext=(5, 5),
            textcoords="offset points",
        )

    ax.set_xlabel("경도", fontsize=12)
    ax.set_ylabel("위도", fontsize=12)
    ax.set_title(
        f"울산 고라니 로드킬 DBSCAN (eps={EPS_KM}km, min={MIN_SAMPLES}건)\n"
        f"클러스터 {n_clusters}개, 노이즈 {n_noise}건",
        fontsize=14,
        fontweight="bold",
    )
    ax.set_aspect("equal")
    ax.legend(loc="lower right")

    plt.tight_layout()
    plt.savefig(MAP_OUT, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"  저장: {MAP_OUT}")


if __name__ == "__main__":
    main()