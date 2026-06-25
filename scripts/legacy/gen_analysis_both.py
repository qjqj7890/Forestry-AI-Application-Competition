import csv, json

def load_data(cluster_csv, dbscan_csv):
    # 클러스터 집계
    cls = []
    with open(cluster_csv, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        header = next(reader)
        for r in reader:
            if not r[0]:
                continue
            eco = {'eco1':0,'eco2':0,'eco3':0,'eco9':0}
            eco_key = None
            for h in header:
                if 'eczmGr' in h and '1' in h:
                    eco_key = h
                    break
            if eco_key:
                ei = header.index(eco_key)
                if len(r) > ei + 3 and r[ei]:
                    eco = {'eco1':float(r[ei]),'eco2':float(r[ei+1]),'eco3':float(r[ei+2]),'eco9':float(r[ei+3])}
            cls.append({
                'id':int(r[0]),'region':r[1],'cnt':int(r[2]),'lat':float(r[3]),'lng':float(r[4]),
                'lane':float(r[5]),'med':float(r[6]),
                'urban':float(r[7]),'agri':float(r[8]),'forest':float(r[9]),
                'grass':float(r[10]),'wet':float(r[11]),'bare':float(r[12]),'water':float(r[13]),
                **eco
            })

    # 포인트 데이터
    pts = []
    with open(dbscan_csv, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        header = next(reader)
        lat_i = header.index('구조위도')
        lng_i = header.index('구조경도')
        addr_i = header.index('발견주소')
        date_i = header.index('구조일시')
        cl_i = header.index('클러스터')
        for r in reader:
            if not r[lat_i]:
                continue
            cl = int(r[cl_i]) if r[cl_i] else -1
            pts.append({'lat':float(r[lat_i]),'lng':float(r[lng_i]),'addr':r[addr_i],'date':r[date_i],'cl':cl})

    return pts, cls

def gen_html(pts, cls, title, center_lat, center_lng, level, out_path):
    pts_json = json.dumps(pts, ensure_ascii=False)
    cls_json = json.dumps(cls, ensure_ascii=False)
    n_pts = len(pts)
    n_cls = len(cls)

    html = f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{ font-family:'Malgun Gothic',sans-serif; }}
  #map {{ width:100%; height:100vh; }}
  .panel {{
    position:absolute; top:12px; left:12px; z-index:10;
    background:rgba(26,26,46,0.92); color:#eee; border-radius:10px;
    padding:16px 20px; min-width:260px; box-shadow:0 4px 20px rgba(0,0,0,0.4);
  }}
  .panel h2 {{ font-size:15px; color:#a8d8ea; margin-bottom:12px; }}
  .toggle-group {{ display:flex; flex-direction:column; gap:8px; margin-bottom:14px; }}
  .toggle-group label {{
    display:flex; align-items:center; gap:8px; cursor:pointer; font-size:13px;
  }}
  .toggle-group input[type=checkbox] {{ accent-color:#e94560; width:16px; height:16px; }}
  .legend {{ font-size:11px; color:#aaa; margin-top:8px; border-top:1px solid #333; padding-top:8px; }}
  .legend .item {{ display:flex; align-items:center; gap:6px; margin:3px 0; }}
  .legend .dot {{ width:10px; height:10px; border-radius:50%; display:inline-block; }}
  .info-box {{
    position:absolute; bottom:16px; left:12px; z-index:10;
    background:rgba(26,26,46,0.92); color:#eee; border-radius:10px;
    padding:14px 18px; font-size:12px; max-width:420px;
    box-shadow:0 4px 20px rgba(0,0,0,0.4); display:none;
    max-height:80vh; overflow-y:auto;
  }}
  .info-box h3 {{ color:#a8d8ea; font-size:14px; margin-bottom:6px; }}
  .info-box .section {{ color:#a8d8ea; font-size:12px; font-weight:bold; margin:8px 0 4px; border-top:1px solid #333; padding-top:6px; }}
  .info-box .row {{ display:flex; justify-content:space-between; margin:2px 0; }}
  .info-box .bar-bg {{ background:#333; border-radius:3px; height:8px; flex:1; margin-left:8px; }}
  .info-box .bar {{ height:8px; border-radius:3px; }}
</style>
</head>
<body>

<div id="map"></div>

<div class="panel">
  <h2>{title}</h2>
  <div class="toggle-group">
    <label><input type="checkbox" id="togPoints" checked onchange="toggleLayer('points')"> 로드킬 포인트 ({n_pts}건)</label>
    <label><input type="checkbox" id="togKDE" checked onchange="toggleLayer('kde')"> KDE 히트맵</label>
    <label><input type="checkbox" id="togCluster" checked onchange="toggleLayer('cluster')"> DBSCAN 클러스터 ({n_cls}개)</label>
    <label><input type="checkbox" id="togSkyview" onchange="toggleSkyview()"> 스카이뷰</label>
  </div>
  <div class="legend">
    <div class="item"><span class="dot" style="background:#e94560"></span> 클러스터 (크기=건수)</div>
    <div class="item"><span class="dot" style="background:#888"></span> 노이즈 포인트</div>
    <div class="item"><span class="dot" style="background:#4fc3f7"></span> 클러스터 소속 포인트</div>
    <div class="item"><span class="dot" style="background:#ff6600;opacity:0.6"></span> KDE 밀도</div>
  </div>
</div>

<div class="info-box" id="infoBox"></div>

<script src="//dapi.kakao.com/v2/maps/sdk.js?appkey=16bc03c5a048c86590c068a6bf475e06&autoload=false"></script>
<script>
var points = {pts_json};
var clusters = {cls_json};

var map, pointMarkers=[], clusterMarkers=[], clusterCircles=[], kdeCircles=[];
var isSkyview = false;

kakao.maps.load(function() {{
  map = new kakao.maps.Map(document.getElementById('map'), {{
    center: new kakao.maps.LatLng({center_lat}, {center_lng}),
    level: {level}
  }});
  createPoints();
  createClusters();
  createKDE();
}});

function createPoints() {{
  points.forEach(function(p) {{
    var pos = new kakao.maps.LatLng(p.lat, p.lng);
    var circle = new kakao.maps.Circle({{
      center: pos, radius: 80, strokeWeight: 0,
      fillColor: p.cl < 0 ? '#888888' : '#4fc3f7',
      fillOpacity: p.cl < 0 ? 0.35 : 0.6, map: map
    }});
    pointMarkers.push(circle);
  }});
}}

function createClusters() {{
  var maxCnt = 0;
  clusters.forEach(function(c) {{ if(c.cnt > maxCnt) maxCnt = c.cnt; }});

  clusters.forEach(function(c) {{
    var pos = new kakao.maps.LatLng(c.lat, c.lng);
    var radius = 300 + (c.cnt / maxCnt) * 1500;
    var circle = new kakao.maps.Circle({{
      center: pos, radius: radius, strokeWeight: 2,
      strokeColor: '#e94560', strokeOpacity: 0.8,
      fillColor: '#e94560', fillOpacity: 0.2, map: map
    }});
    var ci = clusters.indexOf(c);
    var content = '<div style="background:rgba(233,69,96,0.88);color:#fff;padding:3px 8px;border-radius:4px;font-size:11px;font-weight:bold;white-space:nowrap;cursor:pointer;" '
      + 'onclick="showClusterInfo(' + ci + ')">'
      + 'C' + c.id + ' (' + c.cnt + '건)</div>';
    var overlay = new kakao.maps.CustomOverlay({{
      position: pos, content: content, yAnchor: 2.5, map: map
    }});
    clusterMarkers.push(overlay);
    clusterCircles.push(circle);
  }});
}}

function createKDE() {{
  points.forEach(function(p) {{
    if (p.cl === -2) return;
    var pos = new kakao.maps.LatLng(p.lat, p.lng);
    var circle = new kakao.maps.Circle({{
      center: pos, radius: 700, strokeWeight: 0,
      fillColor: '#ff6600', fillOpacity: 0.06, map: map
    }});
    kdeCircles.push(circle);
  }});
}}

function toggleLayer(layer) {{
  if (layer === 'points') {{
    var show = document.getElementById('togPoints').checked;
    pointMarkers.forEach(function(m) {{ m.setMap(show ? map : null); }});
  }}
  if (layer === 'kde') {{
    var show = document.getElementById('togKDE').checked;
    kdeCircles.forEach(function(c) {{ c.setMap(show ? map : null); }});
  }}
  if (layer === 'cluster') {{
    var show = document.getElementById('togCluster').checked;
    clusterMarkers.forEach(function(m) {{ m.setMap(show ? map : null); }});
    clusterCircles.forEach(function(c) {{ c.setMap(show ? map : null); }});
  }}
}}

function toggleSkyview() {{
  isSkyview = !isSkyview;
  map.setMapTypeId(isSkyview ? kakao.maps.MapTypeId.HYBRID : kakao.maps.MapTypeId.ROADMAP);
}}

function showClusterInfo(idx) {{
  var c = clusters[idx];
  var box = document.getElementById('infoBox');

  var covers = [
    {{name:'시가화', val:c.urban, color:'#e94560'}},
    {{name:'농업', val:c.agri, color:'#ffa726'}},
    {{name:'산림', val:c.forest, color:'#66bb6a'}},
    {{name:'초지', val:c.grass, color:'#aed581'}},
    {{name:'습지', val:c.wet, color:'#4fc3f7'}},
    {{name:'나지', val:c.bare, color:'#bcaaa4'}},
    {{name:'수역', val:c.water, color:'#42a5f5'}}
  ];
  var coverBars = '';
  covers.forEach(function(cv) {{
    coverBars += '<div class="row"><span>' + cv.name + ' ' + cv.val.toFixed(1) + '%</span>'
      + '<div class="bar-bg"><div class="bar" style="width:' + cv.val + '%;background:' + cv.color + '"></div></div></div>';
  }});

  var ecoSection = '';
  if (c.eco1 + c.eco2 + c.eco3 + c.eco9 > 0) {{
    var ecos = [
      {{name:'1등급 (최상)', val:c.eco1, color:'#2e7d32'}},
      {{name:'2등급 (중간)', val:c.eco2, color:'#66bb6a'}},
      {{name:'3등급 (낮음)', val:c.eco3, color:'#aed581'}},
      {{name:'9등급 (도시)', val:c.eco9, color:'#757575'}}
    ];
    var ecoBars = '';
    ecos.forEach(function(e) {{
      ecoBars += '<div class="row"><span>' + e.name + ' ' + e.val.toFixed(1) + '%</span>'
        + '<div class="bar-bg"><div class="bar" style="width:' + e.val + '%;background:' + e.color + '"></div></div></div>';
    }});
    ecoSection = '<div class="section">생태자연도</div>' + ecoBars;
  }} else {{
    ecoSection = '<div class="section">생태자연도</div><div class="row"><span style="color:#888">데이터 없음</span></div>';
  }}

  box.innerHTML = '<h3>클러스터 C' + c.id + ' [' + c.region + '] (' + c.cnt + '건)</h3>'
    + '<div class="row"><span>평균 차선수</span><span>' + c.lane.toFixed(1) + '</span></div>'
    + '<div class="row"><span>중앙분리대 비율</span><span>' + (c.med*100).toFixed(0) + '%</span></div>'
    + '<div class="section">토지피복도</div>' + coverBars
    + ecoSection;
  box.style.display = 'block';
}}
</script>
</body>
</html>'''

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'{out_path}: {n_pts} points, {n_cls} clusters')


# === 충남 ===
pts_c, cls_c = load_data(
    r'd:/Gahyun/2026/산림AI 경진대회/5_충남울산_클러스터별_생태자연도.csv',
    r'd:/Gahyun/2026/산림AI 경진대회/2_충남울산_DBSCAN_클러스터.csv'
)

# 지역별 분리
pts_chung = [p for p in pts_c if p['lat'] > 36]
pts_ulsan = [p for p in pts_c if p['lat'] <= 36]
cls_chung = [c for c in cls_c if c['region'] == '충남']
cls_ulsan = [c for c in cls_c if c['region'] == '울산']

gen_html(pts_chung, cls_chung, '충청남도 고라니 로드킬 분석', 36.75, 126.95, 10,
         r'd:/Gahyun/2026/산림AI 경진대회/roadview_analysis.html')

gen_html(pts_ulsan, cls_ulsan, '울산 고라니 로드킬 분석', 35.55, 129.28, 9,
         r'd:/Gahyun/2026/산림AI 경진대회/analysis_ulsan.html')

# 통합 버전도 생성
gen_html(pts_c, cls_c, '충남+울산 고라니 로드킬 통합 분석', 36.1, 128.1, 12,
         r'd:/Gahyun/2026/산림AI 경진대회/analysis_combined.html')
