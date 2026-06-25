import csv, json

cls_all = []
with open(r'd:/Gahyun/2026/산림AI 경진대회/5_충남울산_클러스터별_생태자연도.csv', 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    header = next(reader)
    for r in reader:
        if not r[0]: continue
        cls_all.append({
            'id':int(r[0]),'region':r[1],'cnt':int(r[2]),'lat':float(r[3]),'lng':float(r[4]),
            'lane':float(r[5]),'med':float(r[6]),
            'urban':float(r[7]),'agri':float(r[8]),'forest':float(r[9]),
            'grass':float(r[10]),'wet':float(r[11]),'bare':float(r[12]),'water':float(r[13]),
            'eco1':float(r[14]) if r[14] else 0,
            'eco2':float(r[15]) if r[15] else 0,
            'eco3':float(r[16]) if r[16] else 0,
            'eco9':float(r[17]) if r[17] else 0
        })

pts_all = []
with open(r'd:/Gahyun/2026/산림AI 경진대회/2_충남울산_DBSCAN_클러스터.csv', 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    next(reader)
    for r in reader:
        if not r[1]: continue
        pts_all.append({'lat':float(r[1]),'lng':float(r[2]),'addr':r[3],'date':r[0],'cl':int(r[-1])})

print(f"eco check: C{cls_all[0]['id']} eco1={cls_all[0]['eco1']} eco2={cls_all[0]['eco2']}")

HTML_TEMPLATE = open(r'd:/Gahyun/2026/산림AI 경진대회/analysis_template.html', 'r', encoding='utf-8').read()

def make(pts, cls, title, clat, clng, level, outpath):
    html = HTML_TEMPLATE
    html = html.replace('__TITLE__', title)
    html = html.replace('__NPTS__', str(len(pts)))
    html = html.replace('__NCLS__', str(len(cls)))
    html = html.replace('__CLAT__', str(clat))
    html = html.replace('__CLNG__', str(clng))
    html = html.replace('__LEVEL__', str(level))
    html = html.replace('__POINTS__', json.dumps(pts, ensure_ascii=False))
    html = html.replace('__CLUSTERS__', json.dumps(cls, ensure_ascii=False))
    with open(outpath, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'{outpath}: {len(pts)} pts, {len(cls)} cls')

pts_c = [p for p in pts_all if p['lat'] > 36]
pts_u = [p for p in pts_all if p['lat'] <= 36]
cls_c = [c for c in cls_all if c['region'] == '충남']
cls_u = [c for c in cls_all if c['region'] == '울산']

make(pts_c, cls_c, '충청남도 고라니 로드킬 분석', 36.75, 126.95, 10, r'd:/Gahyun/2026/산림AI 경진대회/analysis_chungnam.html')
make(pts_u, cls_u, '울산 고라니 로드킬 분석', 35.55, 129.28, 9, r'd:/Gahyun/2026/산림AI 경진대회/analysis_ulsan2.html')
make(pts_all, cls_all, '충남+울산 통합 분석', 36.1, 128.1, 12, r'd:/Gahyun/2026/산림AI 경진대회/analysis_combined2.html')
