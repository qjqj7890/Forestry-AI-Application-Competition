import json

TEMPLATE = open(r'd:/Gahyun/2026/산림AI 경진대회/mclp_template.html', 'r', encoding='utf-8').read()

for R in [1, 2]:
    with open(f'd:/Gahyun/2026/산림AI 경진대회/mclp_R{R}km.json', 'r', encoding='utf-8') as f:
        data = json.load(f)

    html = TEMPLATE
    html = html.replace('__R_KM__', str(R))
    html = html.replace('__DATA__', json.dumps(data, ensure_ascii=False))

    out = f'd:/Gahyun/2026/산림AI 경진대회/7_MCLP_지도_R{R}km.html'
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'{out} done')
