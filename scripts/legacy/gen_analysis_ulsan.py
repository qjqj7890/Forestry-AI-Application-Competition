import csv, json

# 포인트 데이터
pts = []
with open(r'd:/Gahyun/2026/산림AI 경진대회/05_울산_DBSCAN_클러스터.csv', 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    for r in reader:
        if not r[3]:
            continue
        cl = int(r[-1]) if r[-1] else -1
        pts.append({'lat':float(r[3]),'lng':float(r[4]),'addr':r[6],'date':r[1],'cl':cl})

# 클러스터 집계
cls = []
with open(r'd:/Gahyun/2026/산림AI 경진대회/06_울산_클러스터_집계.csv', 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    for r in reader:
        if not r[0]:
            continue
        cls.append({'id':int(r[0]),'cnt':int(r[1]),'lat':float(r[2]),'lng':float(r[3]),
                    'lane':float(r[4]),'med':float(r[5]),
                    'urban':float(r[6]),'agri':float(r[7]),'forest':float(r[8]),
                    'grass':float(r[9]),'wet':float(r[10]),'bare':float(r[11]),'water':float(r[12])})

pts_json = json.dumps(pts, ensure_ascii=False)
cls_json = json.dumps(cls, ensure_ascii=False)
n_pts = len(pts)
n_cls = len(cls)

html = f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>울산 로드킬 KDE + DBSCAN 분석</title>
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
    padding:14px 18px; font-size:12px; max-width:400px;
    box-shadow:0 4px 20px rgba(0,0,0,0.4); display:none;
  }}
  .info-box h3 {{ color:#a8d8ea; font-size:14px; margin-bottom:6px; }}
  .info-box .row {{ display:flex; justify-content:space-between; margin:2px 0; }}
  .info-box .bar-bg {{ background:#333; border-radius:3px; height:8px; flex:1; margin-left:8px; }}
  .info-box .bar {{ height:8px; border-radius:3px; }}
</style>
</head>
<body>

<div id="map"></div>

<div class="panel">
  <h2>울산 고라니 로드킬 분석</h2>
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
    center: new kakao.maps.LatLng(35.55, 129.28),
    level: 9
  }});
  createPoints();
  createClusters();
  createKDE();
}});

function createPoints() {{
  points.forEach(function(p) {{
    var pos = new kakao.maps.LatLng(p.lat, p.lng);
    var circle = new kakao.maps.Circle({{
      center: pos,
      radius: 80,
      strokeWeight: 0,
      fillColor: p.cl === -1 || p.cl === -2 ? '#888888' : '#4fc3f7',
      fillOpacity: p.cl === -1 || p.cl === -2 ? 0.35 : 0.6,
      map: map
    }});
    pointMarkers.push(circle);
  }});
}}

function createClusters() {{
  var maxCnt = 0;
  clusters.forEach(function(c) {{ if(c.cnt > maxCnt) maxCnt = c.cnt; }});

  clusters.forEach(function(c) {{
    var pos = new kakao.maps.LatLng(c.lat, c.lng);
    var radius = 300 + (c.cnt / maxCnt) * 1200;

    var circle = new kakao.maps.Circle({{
      center: pos,
      radius: radius,
      strokeWeight: 2,
      strokeColor: '#e94560',
      strokeOpacity: 0.8,
      fillColor: '#e94560',
      fillOpacity: 0.2,
      map: map
    }});

    var content = '<div style="background:rgba(233,69,96,0.88);color:#fff;padding:3px 8px;border-radius:4px;font-size:11px;font-weight:bold;white-space:nowrap;cursor:pointer;" '
      + 'onclick="showClusterInfo(' + clusters.indexOf(c) + ')">'
      + 'C' + c.id + ' (' + c.cnt + '건)</div>';
    var overlay = new kakao.maps.CustomOverlay({{
      position: pos,
      content: content,
      yAnchor: 2.5,
      map: map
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
      center: pos,
      radius: 600,
      strokeWeight: 0,
      fillColor: '#ff6600',
      fillOpacity: 0.06,
      map: map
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
  var bars = '';
  covers.forEach(function(cv) {{
    bars += '<div class="row"><span>' + cv.name + ' ' + cv.val.toFixed(1) + '%</span>'
      + '<div class="bar-bg"><div class="bar" style="width:' + cv.val + '%;background:' + cv.color + '"></div></div></div>';
  }});

  box.innerHTML = '<h3>클러스터 C' + c.id + ' (' + c.cnt + '건)</h3>'
    + '<div class="row"><span>평균 차선수</span><span>' + c.lane.toFixed(1) + '</span></div>'
    + '<div class="row"><span>중앙분리대 비율</span><span>' + (c.med*100).toFixed(0) + '%</span></div>'
    + '<div style="margin-top:6px;">' + bars + '</div>';
  box.style.display = 'block';
}}
</script>
</body>
</html>'''

with open(r'd:/Gahyun/2026/산림AI 경진대회/analysis_ulsan.html', 'w', encoding='utf-8') as f:
    f.write(html)

print(f'Done: {n_pts} points, {n_cls} clusters')
