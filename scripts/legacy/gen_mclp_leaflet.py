import csv, json

CSV_CLUSTER = r'd:/Gahyun/2026/산림AI 경진대회/5_충남울산_클러스터별_생태자연도.csv'
MCDA_8 = r'd:/Gahyun/2026/산림AI 경진대회/8_울산_엔트로피_MCDA.csv'
MCLP_8 = r'd:/Gahyun/2026/산림AI 경진대회/8_울산_MCLP_결과.csv'
MCLP_9 = r'd:/Gahyun/2026/산림AI 경진대회/9_울산_MCLP_통합MCDA기반.csv'
SCORE_9 = r'd:/Gahyun/2026/산림AI 경진대회/9_울산_통합MCDA_스코어추출.csv'

# === 울산 클러스터 기본 정보 로드 ===
ulsan_info = {}
with open(CSV_CLUSTER, 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    header = next(reader)
    for r in reader:
        if not r[0] or r[1] != '울산': continue
        ulsan_info[r[0]] = {
            'id': int(r[0]), 'cnt': int(r[2]), 'lat': float(r[3]), 'lng': float(r[4]),
            'lane': float(r[5]), 'med': float(r[6]),
            'forest': float(r[9]), 'agri': float(r[8]), 'urban': float(r[7])
        }

# === 8번 MCDA 스코어 ===
scores_8 = {}
with open(MCDA_8, 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    h = next(reader)
    for r in reader:
        if not r[0]: continue
        scores_8[r[0]] = float(r[-2])  # 위험도_점수

# === 9번 스코어 ===
scores_9 = {}
with open(SCORE_9, 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    h = next(reader)
    for r in reader:
        if not r[0]: continue
        scores_9[r[0]] = float(r[5])  # 통합MCDA_점수

# === MCLP 결과 파싱 ===
def parse_mclp(path):
    results = {}
    with open(path, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        next(reader)
        for r in reader:
            R, K = float(r[0]), int(r[1])
            sel_ids = r[7].split('|')
            cov_pct = float(r[6])
            results[(R, K)] = {'selected': sel_ids, 'coverage': cov_pct}
    return results

mclp_8 = parse_mclp(MCLP_8)
mclp_9 = parse_mclp(MCLP_9)

# === 클러스터 JSON 생성 ===
def make_clusters_json(scores_dict):
    cls = []
    sorted_ids = sorted(scores_dict.keys(), key=lambda x: -scores_dict[x])
    for rank, cid in enumerate(sorted_ids, 1):
        info = ulsan_info[cid]
        score = scores_dict[cid]
        max_s = max(scores_dict.values())
        min_s = min(scores_dict.values())
        norm = (score - min_s) / (max_s - min_s) if max_s > min_s else 0
        # 색상: 초록(안전) → 빨강(위험)
        r_c = int(46 + norm * 174)
        g_c = int(125 - norm * 80)
        color = f'#{r_c:02x}{g_c:02x}39'
        cls.append({
            'id': info['id'], 'cnt': info['cnt'], 'lat': info['lat'], 'lng': info['lng'],
            'score': round(score, 1), 'rank': rank,
            'lane': info['lane'], 'med': info['med'],
            'forest': info['forest'], 'agri': info['agri'], 'urban': info['urban'],
            'color': color
        })
    return cls

cls_8 = make_clusters_json(scores_8)
cls_9 = make_clusters_json(scores_9)

def make_html(clusters, mclp_results, title, subtitle, out_path):
    # MCLP 시나리오 데이터
    scenarios = {}
    for (R, K), res in mclp_results.items():
        key = f"R{int(R)}K{K}"
        scenarios[key] = {
            'R': R, 'K': K,
            'selected': [int(x) for x in res['selected']],
            'coverage': res['coverage']
        }

    data = {
        'clusters': clusters,
        'scenarios': scenarios
    }

    html = '''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>''' + title + '''</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" crossorigin="">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>
<style>
  :root { --bg:#f4f6f8; --sidebar:#1a3a5c; }
  * { box-sizing:border-box; margin:0; padding:0; }
  html,body { height:100%; }
  body { font-family:"Pretendard","Malgun Gothic",sans-serif; display:flex; overflow:hidden; }
  aside {
    width:360px; min-width:360px; background:var(--sidebar); color:#fff;
    display:flex; flex-direction:column; z-index:1000; overflow:hidden;
  }
  .brand { padding:18px; border-bottom:1px solid rgba(255,255,255,.12); }
  .brand h1 { font-size:16px; line-height:1.4; }
  .brand p { font-size:11px; color:rgba(255,255,255,.55); margin-top:6px; }
  .panel { padding:12px 14px; overflow-y:auto; flex:1; }
  .card {
    background:rgba(255,255,255,.08); border-radius:10px; padding:12px 14px;
    margin-bottom:10px; font-size:12px; line-height:1.6;
  }
  .card h3 { font-size:13px; color:#a8d5ba; margin-bottom:8px; }
  .scenario-btns { display:flex; flex-wrap:wrap; gap:5px; margin-bottom:8px; }
  .scenario-btns button {
    padding:6px 12px; border:none; border-radius:6px; cursor:pointer;
    font-size:11px; font-weight:bold; background:rgba(255,255,255,.12); color:#ccc;
  }
  .scenario-btns button.active { background:#e67e22; color:#fff; }
  .scenario-btns button:hover { background:rgba(255,255,255,.2); }
  .stat-grid { display:grid; grid-template-columns:1fr 1fr; gap:6px; margin-bottom:8px; }
  .stat { background:rgba(0,0,0,.15); border-radius:8px; padding:6px 8px; text-align:center; }
  .stat b { display:block; font-size:16px; color:#fff; }
  .stat span { font-size:10px; color:rgba(255,255,255,.6); }
  table { width:100%; border-collapse:collapse; font-size:11px; }
  th,td { padding:4px; text-align:left; border-bottom:1px solid rgba(255,255,255,.08); }
  th { color:#a8d5ba; font-weight:600; }
  tr.selected td { color:#ffd89a; font-weight:600; }
  tr:hover { background:rgba(255,255,255,.05); cursor:pointer; }
  .legend { display:flex; gap:8px; font-size:10px; color:rgba(255,255,255,.6); margin-top:6px; }
  .legend .dot { width:10px; height:10px; border-radius:50%; display:inline-block; }
  main { flex:1; position:relative; }
  #map { width:100%; height:100vh; }
  .leaflet-popup-content { font-size:12px; line-height:1.5; min-width:200px; }
  .badge { display:inline-block; background:#e67e22; color:#fff; font-size:10px; padding:2px 6px; border-radius:4px; margin-left:4px; }
</style>
</head>
<body>
<aside>
  <div class="brand">
    <h1>''' + title + '''</h1>
    <p>''' + subtitle + '''</p>
  </div>
  <div class="panel">
    <div class="card">
      <h3>MCLP 시나리오 선택</h3>
      <div class="scenario-btns" id="scenBtns"></div>
      <div class="stat-grid">
        <div class="stat"><b id="statK">-</b><span>생태통로 수</span></div>
        <div class="stat"><b id="statR">-</b><span>커버반경(km)</span></div>
        <div class="stat"><b id="statCov">-</b><span>커버율</span></div>
        <div class="stat"><b id="statN">12</b><span>전체 클러스터</span></div>
      </div>
    </div>
    <div class="card">
      <h3>클러스터 순위</h3>
      <table>
        <thead><tr><th>순위</th><th>C</th><th>건수</th><th>점수</th><th>차선</th><th>배치</th></tr></thead>
        <tbody id="rankBody"></tbody>
      </table>
    </div>
    <div class="card">
      <div class="legend">
        <span class="dot" style="background:#c03939"></span> 고위험
        <span class="dot" style="background:#2e7d39"></span> 저위험
        <span class="dot" style="border:2px dashed #e67e22;background:transparent"></span> MCLP 선택+커버
      </div>
    </div>
  </div>
</aside>
<main><div id="map"></div></main>
<script>
var DATA = ''' + json.dumps(data, ensure_ascii=False) + ''';
var map, markers={}, coverLayers=[];
var currentScen = null;

function initMap() {
  map = L.map('map').setView([35.55, 129.3], 11);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom:18, attribution:'&copy; OpenStreetMap'
  }).addTo(map);

  DATA.clusters.forEach(function(c) {
    var m = L.circleMarker([c.lat, c.lng], {
      radius: 7 + Math.sqrt(c.cnt)*3,
      color:'#fff', weight:1.5, fillColor:c.color, fillOpacity:0.85
    }).bindPopup(
      '<b>C'+c.id+'</b> ('+c.rank+'위)<br>'+
      '건수: '+c.cnt+'건 | 점수: '+c.score+'<br>'+
      '차선: '+c.lane+' | 분리대: '+(c.med*100).toFixed(0)+'%<br>'+
      '산림: '+c.forest+'% | 농업: '+c.agri+'% | 시가화: '+c.urban+'%'
    );
    m.addTo(map);
    markers[c.id] = m;
  });

  // 시나리오 버튼
  var btns = document.getElementById('scenBtns');
  var keys = Object.keys(DATA.scenarios).sort();
  keys.forEach(function(k) {
    var s = DATA.scenarios[k];
    var btn = document.createElement('button');
    btn.textContent = 'R='+s.R+'km K='+s.K;
    btn.onclick = function() { setScenario(k); };
    btns.appendChild(btn);
  });

  setScenario(keys[2] || keys[0]);

  var bounds = L.latLngBounds(DATA.clusters.map(function(c){return [c.lat,c.lng];}));
  map.fitBounds(bounds.pad(0.15));
}

function clearCovers() {
  coverLayers.forEach(function(l){map.removeLayer(l);});
  coverLayers = [];
  Object.values(markers).forEach(function(m){
    m.setStyle({color:'#fff', weight:1.5});
  });
}

function setScenario(key) {
  clearCovers();
  currentScen = key;
  var s = DATA.scenarios[key];

  document.getElementById('statK').textContent = s.K;
  document.getElementById('statR').textContent = s.R;
  document.getElementById('statCov').textContent = s.coverage+'%';

  // 버튼 활성화
  var btns = document.querySelectorAll('#scenBtns button');
  btns.forEach(function(b){ b.classList.remove('active'); });
  btns.forEach(function(b){ if(b.textContent==='R='+s.R+'km K='+s.K) b.classList.add('active'); });

  // 선택된 클러스터 강조 + 커버 반경
  s.selected.forEach(function(id) {
    if(markers[id]) {
      markers[id].setStyle({color:'#e67e22', weight:3});
      var c = DATA.clusters.find(function(x){return x.id===id;});
      if(c) {
        var circle = L.circle([c.lat, c.lng], {
          radius: s.R*1000, color:'#e67e22', weight:2,
          dashArray:'8 6', fillColor:'#e67e22', fillOpacity:0.08
        }).addTo(map);
        coverLayers.push(circle);
      }
    }
  });

  // 순위 테이블
  var body = document.getElementById('rankBody');
  body.innerHTML = '';
  DATA.clusters.forEach(function(c) {
    var isSel = s.selected.indexOf(c.id) >= 0;
    var tr = document.createElement('tr');
    if(isSel) tr.className = 'selected';
    tr.innerHTML = '<td>'+c.rank+'</td><td>C'+c.id+'</td><td>'+c.cnt+'</td><td>'+c.score+'</td><td>'+c.lane+'</td><td>'+(isSel?'\\u2705':'')+'</td>';
    tr.onclick = function(){ map.setView([c.lat,c.lng],13); markers[c.id].openPopup(); };
    body.appendChild(tr);
  });
}

initMap();
</script>
</body>
</html>'''

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'{out_path} done')

# === 생성 ===
make_html(cls_8, mclp_8,
    '8번 울산 MCLP (독립 MCDA)',
    'MCDA: 울산 12개 독립 엔트로피 | 서식: 1등급 0.1 (MCDA), 0 (MCLP)',
    r'd:/Gahyun/2026/산림AI 경진대회/8_울산_MCLP_지도.html')

make_html(cls_9, mclp_9,
    '9번 울산 MCLP (통합 MCDA)',
    'MCDA: 충남+울산 61개 통합 엔트로피 → 울산 추출 | 서식: 1등급 0.1 (MCDA), 0 (MCLP)',
    r'd:/Gahyun/2026/산림AI 경진대회/9_울산_MCLP_지도.html')
