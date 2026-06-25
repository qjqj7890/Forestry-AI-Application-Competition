import csv, json

# === 데이터 수집 ===
addrs = {}
with open(r'd:/Gahyun/2026/산림AI 경진대회/2_충남울산_DBSCAN_클러스터.csv', 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    h = next(reader)
    addr_i, cl_i = h.index('발견주소'), h.index('클러스터')
    for r in reader:
        if not r[1]: continue
        cl = r[cl_i]
        if cl not in addrs and int(cl) >= 0:
            addrs[cl] = r[addr_i]

mcda = {}
with open(r'd:/Gahyun/2026/산림AI 경진대회/8_울산_엔트로피_MCDA.csv', 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    h = next(reader)
    for r in reader:
        if not r[0]: continue
        mcda[r[0]] = {'score': float(r[h.index('위험도_점수')]), 'rank': int(r[h.index('순위')]),
                      'eco': float(r[h.index('고라니_서식적합도_MCDA')])}

clusters = []
with open(r'd:/Gahyun/2026/산림AI 경진대회/5_충남울산_클러스터별_생태자연도.csv', 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    h = next(reader)
    for r in reader:
        if not r[0] or r[1] != '울산': continue
        cid = r[0]
        m = mcda.get(cid, {})
        score = m.get('score', 0)
        max_s, min_s = max(v['score'] for v in mcda.values()), min(v['score'] for v in mcda.values())
        norm = (score - min_s) / (max_s - min_s) if max_s > min_s else 0
        rc, gc = int(46 + norm * 174), int(125 - norm * 80)
        clusters.append({
            'id': int(cid), 'cnt': int(r[2]), 'lat': float(r[3]), 'lng': float(r[4]),
            'addr': addrs.get(cid, ''), 'lane': float(r[5]), 'med': float(r[6]),
            'urban': float(r[7]), 'agri': float(r[8]), 'forest': float(r[9]),
            'eco': round(m.get('eco', 0), 1), 'score': round(score, 1),
            'rank': m.get('rank', 99), 'color': f'#{rc:02x}{gc:02x}39'
        })
clusters.sort(key=lambda x: x['rank'])

mclp = {}
with open(r'd:/Gahyun/2026/산림AI 경진대회/8_울산_MCLP_결과.csv', 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    next(reader)
    for r in reader:
        R, K = float(r[0]), int(r[1])
        mclp[f'R{int(R)}K{K}'] = {
            'R': R, 'K': K, 'selected': [int(x) for x in r[7].split('|')],
            'coverage': float(r[6]), 'covCount': int(r[2]), 'totalCount': int(r[3])
        }

data_json = json.dumps({'clusters': clusters, 'scenarios': mclp}, ensure_ascii=False)

html = '''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>8번 울산 MCLP 대시보드 (독립 MCDA)</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" crossorigin="">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>
<style>
  :root { --bg:#f4f6f8; --sidebar:#4a3728; --accent:#d35400; --mclp:#e67e22; }
  * { box-sizing:border-box; margin:0; padding:0; }
  html,body { height:100%; }
  body { font-family:"Pretendard","Malgun Gothic",sans-serif; background:var(--bg); display:flex; overflow:hidden; }
  aside { width:400px; min-width:400px; background:var(--sidebar); color:#fff; display:flex; flex-direction:column; z-index:1000; }
  .brand { padding:20px; border-bottom:1px solid rgba(255,255,255,.12); }
  .brand h1 { font-size:16px; line-height:1.4; }
  .brand p { font-size:11px; color:rgba(255,255,255,.55); margin-top:6px; line-height:1.5; }
  .panel { padding:14px 16px; overflow-y:auto; flex:1; }
  .card { background:rgba(255,255,255,.08); border-radius:10px; padding:12px 14px; margin-bottom:12px; font-size:12px; line-height:1.6; }
  .card h3 { font-size:13px; color:#f5cba7; margin-bottom:8px; }
  .stat-grid { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
  .stat { background:rgba(0,0,0,.15); border-radius:8px; padding:8px 10px; text-align:center; }
  .stat b { display:block; font-size:18px; color:#fff; }
  .stat span { font-size:10px; color:rgba(255,255,255,.6); }
  .btn-row { display:flex; flex-wrap:wrap; gap:5px; margin-bottom:8px; }
  .btn-row button {
    padding:7px 14px; border:none; border-radius:6px; cursor:pointer;
    font-size:11px; font-weight:bold; background:rgba(255,255,255,.12); color:#ccc;
    transition:background .2s;
  }
  .btn-row button.active { background:var(--mclp); color:#fff; }
  .btn-row button:hover { background:rgba(255,255,255,.2); }
  .weights { font-size:11px; color:rgba(255,255,255,.7); line-height:1.7; }
  table { width:100%; border-collapse:collapse; font-size:11px; }
  th,td { padding:5px 4px; text-align:left; border-bottom:1px solid rgba(255,255,255,.08); }
  th { color:#f5cba7; font-weight:600; }
  tr.mclp td { color:#ffd89a; font-weight:600; }
  tr:hover { background:rgba(255,255,255,.05); cursor:pointer; }
  .legend { display:flex; align-items:center; gap:6px; margin-top:6px; }
  .grad { flex:1; height:10px; border-radius:5px; background:linear-gradient(90deg,#2e7d57,#f1c40f,#c0392b); }
  .cover-legend { font-size:10px; color:rgba(255,255,255,.75); margin-top:6px; }
  main { flex:1; position:relative; min-width:0; }
  #map { width:100%; height:100vh; }
  .leaflet-popup-content { font-size:12px; line-height:1.6; min-width:240px; }
  .popup-title { font-size:14px; font-weight:bold; margin-bottom:4px; }
  .popup-addr { color:#666; font-size:11px; margin-bottom:6px; }
  .popup-grid { display:grid; grid-template-columns:1fr 1fr; gap:2px 12px; }
  .popup-grid .label { color:#888; }
  .popup-grid .val { font-weight:bold; }
  .popup-section { color:#d35400; font-weight:bold; margin-top:6px; margin-bottom:2px; font-size:11px; border-top:1px solid #eee; padding-top:4px; }
  .badge-mclp { display:inline-block; background:var(--mclp); color:#fff; font-size:10px; padding:2px 6px; border-radius:4px; margin-left:4px; }
</style>
</head>
<body>
<aside>
  <div class="brand">
    <h1>8번 울산 MCLP 대시보드</h1>
    <p>울산 독립 엔트로피 MCDA (7피처)<br>서식적합도: MCDA 1등급 0.1 / MCLP 1등급 0</p>
  </div>
  <div class="panel">
    <div class="card">
      <h3>요약</h3>
      <div class="stat-grid">
        <div class="stat"><b>12</b><span>전체 클러스터</span></div>
        <div class="stat"><b id="statMclp">-</b><span>MCLP 선정</span></div>
        <div class="stat"><b id="statCov">-</b><span>커버 클러스터</span></div>
        <div class="stat"><b id="statPct">-</b><span>커버율</span></div>
      </div>
    </div>
    <div class="card">
      <h3>MCDA 가중치 (엔트로피)</h3>
      <div class="weights">
        건수 47.3% | 분리대 11.1% | 농업 11.1%<br>
        차선수 9.8% | 산림 8.7% | 서식 6.7% | 시가화 5.4%
      </div>
    </div>
    <div class="card">
      <h3>커버 반경</h3>
      <div class="btn-row" id="rBtns">
        <button onclick="setR(1)">R = 1km</button>
        <button onclick="setR(2)" class="active">R = 2km</button>
      </div>
      <h3>생태통로 수 (K)</h3>
      <div class="btn-row" id="kBtns">
        <button onclick="setK(3)">K=3</button>
        <button onclick="setK(5)" class="active">K=5</button>
        <button onclick="setK(7)">K=7</button>
      </div>
      <div class="cover-legend">
        <div class="legend"><span>낮음</span><div class="grad"></div><span>높음</span></div>
      </div>
    </div>
    <div class="card">
      <h3>위험도 TOP 5</h3>
      <table id="riskTable">
        <thead><tr><th>순위</th><th>C</th><th>건수</th><th>위험도</th><th>차선</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
    <div class="card">
      <h3>MCLP 선정 TOP 5</h3>
      <table id="mclpTable">
        <thead><tr><th>#</th><th>C</th><th>건수</th><th>위험도</th><th>차선</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </div>
</aside>
<main><div id="map"></div></main>
<script>
var DATA = ''' + data_json + ''';
var map, markers={}, coverLayers=[];
var curR=2, curK=5;

function initMap() {
  map = L.map('map').setView([35.55, 129.3], 11);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom:18, attribution:'&copy; OpenStreetMap'
  }).addTo(map);

  DATA.clusters.forEach(function(c) {
    var r = 7 + Math.sqrt(c.cnt)*3;
    var m = L.circleMarker([c.lat, c.lng], {
      radius:r, color:'#fff', weight:1.5, fillColor:c.color, fillOpacity:0.85
    });
    m.bindPopup(makePopup(c));
    m.addTo(map);
    markers[c.id] = m;
  });

  fillRiskTable();
  render();
  var bounds = L.latLngBounds(DATA.clusters.map(function(c){return [c.lat,c.lng];}));
  map.fitBounds(bounds.pad(0.15));
}

function makePopup(c) {
  return '<div class="popup-title">C'+c.id+'</div>'
    +'<div class="popup-addr">'+c.addr+'</div>'
    +'<div class="popup-grid">'
    +'<span class="label">MCDA 순위</span><span class="val">'+c.rank+'위</span>'
    +'<span class="label">발생건수</span><span class="val">'+c.cnt+'건</span>'
    +'<span class="label">위험도</span><span class="val">'+c.score+'</span>'
    +'<span class="label">평균 차선수</span><span class="val">'+c.lane+'</span>'
    +'<span class="label">중앙분리대</span><span class="val">'+(c.med*100).toFixed(0)+'%</span>'
    +'</div>'
    +'<div class="popup-section">토지피복도</div>'
    +'<div class="popup-grid">'
    +'<span class="label">시가화</span><span class="val">'+c.urban+'%</span>'
    +'<span class="label">농업</span><span class="val">'+c.agri+'%</span>'
    +'<span class="label">산림</span><span class="val">'+c.forest+'%</span>'
    +'</div>'
    +'<div class="popup-section">생태자연도</div>'
    +'<div class="popup-grid">'
    +'<span class="label">고라니 서식적합도</span><span class="val">'+c.eco+'</span>'
    +'</div>';
}

function fillRiskTable() {
  var body = document.querySelector('#riskTable tbody');
  var sorted = DATA.clusters.slice().sort(function(a,b){return a.rank-b.rank;});
  sorted.slice(0,5).forEach(function(c) {
    var tr = document.createElement('tr');
    tr.innerHTML = '<td>'+c.rank+'</td><td>C'+c.id+'</td><td>'+c.cnt+'</td><td>'+c.score+'</td><td>'+c.lane+'</td>';
    tr.onclick = function(){map.setView([c.lat,c.lng],13);markers[c.id].openPopup();};
    body.appendChild(tr);
  });
}

function clearCovers() {
  coverLayers.forEach(function(l){map.removeLayer(l);});
  coverLayers=[];
  Object.values(markers).forEach(function(m){m.setStyle({color:'#fff',weight:1.5});});
}

function render() {
  clearCovers();
  var key='R'+curR+'K'+curK;
  var s=DATA.scenarios[key];
  if(!s) return;

  document.getElementById('statMclp').textContent=s.K;
  document.getElementById('statCov').textContent=s.covCount+'/'+s.totalCount;
  document.getElementById('statPct').textContent=s.coverage+'%';

  document.querySelectorAll('#rBtns button').forEach(function(b){
    b.classList.toggle('active', b.textContent.indexOf(curR+'km')>=0);
  });
  document.querySelectorAll('#kBtns button').forEach(function(b){
    b.classList.toggle('active', b.textContent==='K='+curK);
  });

  s.selected.forEach(function(id) {
    if(markers[id]) {
      markers[id].setStyle({color:'#e67e22',weight:3});
      var c=DATA.clusters.find(function(x){return x.id===id;});
      if(c) {
        var circle=L.circle([c.lat,c.lng],{
          radius:s.R*1000, color:'#e67e22', weight:2,
          dashArray:'8 6', fillColor:'#e67e22', fillOpacity:0.08
        }).addTo(map);
        coverLayers.push(circle);
      }
    }
  });

  // MCLP 테이블
  var mBody = document.querySelector('#mclpTable tbody');
  mBody.innerHTML='';
  s.selected.forEach(function(id, i) {
    var c=DATA.clusters.find(function(x){return x.id===id;});
    if(!c) return;
    var tr=document.createElement('tr');
    tr.className='mclp';
    tr.innerHTML='<td>'+(i+1)+'</td><td>C'+c.id+'</td><td>'+c.cnt+'</td><td>'+c.score+'</td><td>'+c.lane+'</td>';
    tr.onclick=function(){map.setView([c.lat,c.lng],13);markers[c.id].openPopup();};
    mBody.appendChild(tr);
  });
}

function setR(r){curR=r;render();}
function setK(k){curK=k;render();}

initMap();
</script>
</body>
</html>'''

with open(r'd:/Gahyun/2026/산림AI 경진대회/8_울산_MCLP_대시보드.html', 'w', encoding='utf-8') as f:
    f.write(html)
print('Done')
