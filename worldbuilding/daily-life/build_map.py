#!/usr/bin/env python3
"""Generate the Norasera town map from the town and regional transport data."""
import argparse
from html import escape
import json
from math import dist, isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "norasera-map.json").read_text(encoding="utf-8"))
NETWORK = json.loads((ROOT.parent / "geography/lil-transport.json").read_text(encoding="utf-8"))
PLACES = DATA["places"]
EDGES = DATA["walking_edges"]


def points_text(points):
    return " ".join(f"{x},{y}" for x, y in points)


def edge_points(edge):
    return [PLACES[edge["from"]]["at"], *edge["via"], PLACES[edge["to"]]["at"]]


def walking_paths():
    speed = DATA["map"]["reference_walking_speed_m_per_min"]
    for edge in EDGES.values():
        points = edge_points(edge)
        length = sum(dist(a, b) for a, b in zip(points, points[1:]))
        if not isclose(length, edge["minutes"] * speed):
            raise ValueError(f"Walking time and geometry disagree: {edge}")
    for route in DATA["walking_routes"]:
        edges = [EDGES[key] for key in route["edges"]]
        if any(a["to"] != b["from"] for a, b in zip(edges, edges[1:])):
            raise ValueError(f"Walking route is disconnected: {route['id']}")
        yield route, edges, sum(edge["minutes"] for edge in edges)


def regional_paths():
    links = DATA["regional_links"]
    arrival = DATA["fia_arrival"]
    regional_routes = {route["id"]: route for route in NETWORK["routes"]}
    town = DATA["regional_node"]
    for mode in ("rail", "road"):
        if town not in regional_routes[links[mode]["route"]]["nodes"]:
            raise ValueError(f"Regional {mode} does not serve the town")
    journey = NETWORK["journeys"][arrival["journey"]]
    if journey["destination"] != town:
        raise ValueError("Moving journey terminates in another town")
    legs = {item["id"]: item["legs"] for item in journey["itineraries"]}
    for itinerary in legs.values():
        last_rail = next(leg for leg in reversed(itinerary) if leg["mode"] == "rail")
        if last_rail["route"] != links["rail"]["route"] or last_rail["to"] != town:
            raise ValueError("Rail arrival disagrees with the moving journey")
    if legs["household"][-1]["at"] != town:
        raise ValueError("Missing local truck connection")
    rail = links["rail"]["points"]
    siding = links["rail"]["freight_siding"]
    platform_x, _ = PLACES[arrival["passenger_stop"]]["at"]
    platform = next(point for point in rail if point[0] == platform_x)
    freight = PLACES[arrival["freight_stop"]]["at"]
    passenger_path = [*reversed(rail[rail.index(platform):]), PLACES[arrival["passenger_stop"]]["at"]]
    freight_path = [*reversed(rail[rail.index(siding[-1]) + 1:]), *reversed(siding[siding.index(freight):])]
    truck_path = [freight, *arrival["truck_via"], PLACES[arrival["truck_destination"]]["at"]]
    return rail, siding, links["road"]["points"], passenger_path, freight_path, truck_path


def polyline(points, css_class):
    return f'<polyline class="{css_class}" points="{points_text(points)}"/>'


def marker(key, place):
    x, y = place["at"]
    label_x, label_y = place["label"]
    name = escape(place["name"])
    kind = escape(place["kind"])
    leader = "" if label_x == x else f'<path class="leader" d="M{x} {y} L{label_x} {label_y}"/>'
    return (
        f'<g id="place-{escape(key)}" class="place {kind}"><title>{name}</title>'
        f'{leader}<circle cx="{x}" cy="{y}" r="13"/>'
        f'<text x="{label_x}" y="{label_y}">{name}</text></g>'
    )


# District fills show land use. The positions of individual buildings are illustrative.
TERRAIN = """
<defs>
  <pattern id="woods" width="60" height="52" patternUnits="userSpaceOnUse">
    <path d="M10 22l9-16 9 16h-6v7h-6v-7zm29 23 8-15 8 15h-5v5h-6v-5z" fill="#58785c" opacity=".53"/>
  </pattern>
  <pattern id="housing" width="65" height="68" patternUnits="userSpaceOnUse">
    <rect x="9" y="9" width="20" height="14" rx="2" fill="#c7aa88"/>
    <rect x="35" y="32" width="15" height="18" rx="2" fill="#c7aa88"/>
    <circle cx="20" cy="47" r="5" fill="#a2a378"/>
  </pattern>
  <pattern id="fields" width="26" height="26" patternUnits="userSpaceOnUse" patternTransform="rotate(25)">
    <path d="M0 1H26" stroke="#cbbb76" stroke-width="4" opacity=".65"/>
  </pattern>
</defs>
<path d="M0 0H2000V245L1770 253 1618 192 1490 223 1280 229 1200 280 1050 310 920 286 728 338 534 291 450 320 290 310 160 365 0 316Z" fill="#a9bd91"/>
<path d="M0 0H2000V245L1770 253 1618 192 1490 223 1280 229 1200 280 1050 310 920 286 728 338 534 291 450 320 290 310 160 365 0 316Z" fill="url(#woods)"/>
<path d="M60 490L465 398 555 504 676 582 656 777 516 856 146 911 60 765Z M1690 850L1940 801 1993 927 1963 1102 1750 1112Z" fill="#eadeca"/>
<path d="M60 490L465 398 555 504 676 582 656 777 516 856 146 911 60 765Z M1690 850L1940 801 1993 927 1963 1102 1750 1112Z" fill="url(#housing)"/>
<path d="M699 444Q801 387 908 443T936 590Q806 641 685 573Z" fill="#c5d3a1" stroke="#a2b58c" stroke-width="4"/>
<path d="M1280 380q115-95 234-19t48 123q-159 47-266-5zm46 40q105-69 185 0m-149 26q66-34 109-3" transform="translate(120 0)" fill="none" stroke="#b5ad84" stroke-width="4"/>
<path d="M27 1250L450 1305 512 1540H0Z M1665 1430L1760 1475 2000 1520V1540H1630Z" fill="url(#fields)"/>
<path d="M1550 -20C1436 173 1535 308 1325 494S1227 737 1267 886 1165 1068 1182 1220 1120 1440 1150 1560" fill="none" stroke="#aac5c7" stroke-width="28"/>
<path d="M1550 -20C1436 173 1535 308 1325 494S1227 737 1267 886 1165 1068 1182 1220 1120 1440 1150 1560" fill="none" stroke="#d1e4db" stroke-width="11"/>
<g class="district"><text x="620" y="166">タルナ大森林</text><text x="282" y="910">北西住宅街</text><text x="970" y="1035">中心街</text><text x="1520" y="773">東部</text><text x="375" y="1405">南部農地</text></g>
<g class="map-reference">
  <path d="M1867 188V89l-13 23m13-23 13 23" fill="none" stroke="currentColor" stroke-width="6"/>
  <text x="1867" y="73" text-anchor="middle">北</text>
  <path d="M80 1456v-10h300v10m-150-10v10" fill="none" stroke="currentColor" stroke-width="5"/>
  <text x="80" y="1500">0</text><text x="380" y="1500" text-anchor="end">300 m</text>
</g>
"""

STYLE = """
:root{color-scheme:light;font:16px/1.55 system-ui,sans-serif;color:#233c31;background:#f6f3e9}
*{box-sizing:border-box}body{margin:0}a{color:#215847;text-underline-offset:.18em}
header,main{max-width:1500px;margin:auto;padding:22px clamp(16px,4vw,55px)}
header{padding-block:32px 16px}nav{display:flex;flex-wrap:wrap;gap:.55rem 1.4rem;font-size:.87rem}h1{margin:.55rem 0 0;font-size:clamp(2rem,4vw,3.4rem);letter-spacing:.04em;line-height:1.15}h2{font-size:1.12rem;margin:0 0 .55rem}
.layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(224px,270px);gap:22px;align-items:start}
.map-scroll{overflow:auto;border:1px solid #a5ae94;border-radius:12px;background:#f3ebd8}
svg{display:block;width:100%;min-width:670px;height:auto}
.district{fill:#58664f;font-size:35px;text-anchor:middle;letter-spacing:4px;font-weight:700;opacity:.83}
.map-reference{color:#35483b;fill:currentColor;font:600 28px system-ui}
polyline{fill:none;stroke-linecap:round;stroke-linejoin:round}
.local-road{stroke:#aa9678;stroke-width:23}.road-interior{stroke:#fcf1d9;stroke-width:16}
.bridge-deck{stroke:#786f5b;stroke-width:23}.bridge-surface{stroke:#f5e8cb;stroke-width:15}
.walk-base{stroke:#8e816b;stroke-width:5;stroke-dasharray:9 8}
.rail-base{stroke:#424c48;stroke-width:15}.rail-center{stroke:#eee8d2;stroke-width:5;stroke-dasharray:3 10}
.walk-active{stroke:#33725c;stroke-width:13}.passenger{stroke:#356799;stroke-width:13}
.freight{stroke:#a14666;stroke-width:8;stroke-dasharray:17 9}.truck{stroke:#ad5b28;stroke-width:11;stroke-dasharray:12 11}
.place{color:#243e32}.place text,.rail-direction{fill:currentColor;font-weight:750;font-size:29px;text-anchor:middle;stroke:#faf2dc;stroke-width:9;paint-order:stroke;stroke-linejoin:round}
.place circle{fill:#fff3d7;stroke:currentColor;stroke-width:6}.place.home{color:#844c38}.place.nature{color:#39644b}.place.transit{color:#3c5170}
.place .leader{stroke:currentColor;stroke-width:2;fill:none;opacity:.4}.rail-direction{font-size:24px}
.panel{padding:17px;background:#fffcf2;border:1px solid #d0cbb7;border-radius:12px}.panel section+section{border-top:1px solid #e2d9c6;margin-top:18px;padding-top:16px}
.options{display:grid;gap:.35rem}label{display:flex;align-items:center;gap:.5rem;cursor:pointer}input{flex:none;accent-color:#295a46}
.option-time{margin-left:auto;font-weight:700;white-space:nowrap}.note{color:#526457;font-size:.9rem}
.key{display:inline-block;width:19px;border-top:3px solid #356799;margin-right:.35rem}.key.freight{border-color:#a14666;border-top-style:dashed}.key.truck{border-color:#ad5b28;border-top-style:dashed}
.description{max-width:74ch;margin-top:24px}
.trail-table{width:100%;border-collapse:collapse;font-size:.9rem;text-align:left;margin-bottom:1rem}
.trail-table th,.trail-table td{padding:.4rem;border-top:1px solid #d0cbb7}
.trail-table td:nth-child(2){white-space:nowrap}
@media(max-width:820px){.layout{display:flex;flex-direction:column}.panel{order:-1;width:100%}.map-scroll{width:100%}.options{grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}}
"""

SCRIPT = """
for(const input of document.querySelectorAll('input[data-layer]')){
  input.addEventListener('change',()=>{
    if(input.type==='radio'){
      for(const option of document.querySelectorAll('input[name=walking]')){
        document.getElementById(option.dataset.layer).style.display=option.checked?'':'none';
      }
    }else{
      document.getElementById(input.dataset.layer).style.display=input.checked?'':'none';
    }
  });
}
function selectLinkedRoute(){
  const route = {'#forest-loop':'forest-loop','#walk-market-from-home':'market-from-home'}[location.hash];
  if(!route) return;
  const option = document.querySelector(`input[data-layer="walk-${route}"]`);
  option.checked = true;
  option.dispatchEvent(new Event('change'));
}
window.addEventListener('hashchange',selectLinkedRoute);
selectLinkedRoute();
"""


def build():
    options, overlays, trail_rows = [], [], []
    trail_total = 0
    for index, (route, edges, minutes) in enumerate(walking_paths()):
        key = route["id"]
        start = escape(PLACES[edges[0]["from"]]["name"])
        end = escape(PLACES[edges[-1]["to"]]["name"])
        label = escape(route["label"]) if "label" in route else f"{start} → {end}"
        checked = " checked" if index == 0 else ""
        display = "" if index == 0 else ' style="display:none"'
        options.append(f'<label><input type="radio" name="walking" data-layer="walk-{key}"{checked}>{label}<span class="option-time">{minutes}分</span></label>')
        overlay = "".join(polyline(edge_points(edge), "walk-active") for edge in edges)
        overlays.append(f'<g id="walk-{key}"{display}>{overlay}</g>')
        if key == "forest-loop":
            trail_total = minutes
            for edge in edges:
                origin, destination = (PLACES[edge[side]] for side in ("from", "to"))
                observation = escape(destination.get("observation", "入口で出発の支度をする。"))
                trail_rows.append(f'<tr><th scope="row">{escape(origin["name"])} → {escape(destination["name"])}</th><td>{edge["minutes"]}分</td><td>{observation}</td></tr>')
    rail, siding, road, passenger, freight, truck = regional_paths()
    base_rail = "".join(polyline(points, css) for points in (rail, siding) for css in ("rail-base", "rail-center"))
    base_road = "".join(polyline(road, css) for css in ("local-road", "road-interior"))
    base_walk = "".join(polyline(edge_points(edge), "walk-base") for edge in EDGES.values())
    bridges = "".join(
        polyline(place["span"], css)
        for place in PLACES.values() if "span" in place
        for css in ("bridge-deck", "bridge-surface")
    )
    markers = "".join(marker(key, place) for key, place in PLACES.items())
    width, height = DATA["map"]["width_m"], DATA["map"]["height_m"]
    return f"""<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ノラセラ市街地図 | ラウナ</title><style>{STYLE}</style></head>
<body><header>
<nav aria-label="関連資料"><a href="index.html">ミルナとノラセラの暮らし</a><a href="milna-school.html">ミルナの家と学校の間取り</a><a href="../geography/index.html#lil-node-norasera">リル連邦の交通網</a><a href="../geography/index.html#fia-move">フィアの州間移動</a></nav>
<h1>ノラセラ市街地図</h1>
</header><main>
<div class="layout">
<div class="map-scroll" tabindex="0" aria-label="ノラセラ中心部の地図。横にスクロールできます">
<svg viewBox="0 0 {width} {height}" role="img" aria-labelledby="map-title">
<title id="map-title">ノラセラの住宅街、中心街、鉄道駅と貨物駅</title>
<rect width="{width}" height="{height}" fill="#f3ebd8"/>
{TERRAIN}{base_road}{base_rail}{bridges}{base_walk}{"".join(overlays)}
<g id="fia-passenger" style="display:none">{polyline(passenger, "passenger")}</g>
<g id="fia-freight" style="display:none">{polyline(freight, "freight")}{polyline(truck, "truck")}</g>
<text class="rail-direction" x="200" y="1108">← R2 セラミラ方面</text>
<text class="rail-direction" x="1820" y="1330">D2 ウェダミラ方面 →</text>
<text class="rail-direction" x="1800" y="1510">R2 ウェダミラ方面 →</text>
{markers}</svg></div>
<aside class="panel">
<section><h2>徒歩経路</h2><div class="options">{"".join(options)}</div>
<p class="note">選んだ経路を緑で表示します。</p></section>
<section id="fia-arrival"><h2>フィアの到着</h2>
<div class="options">
<label><input type="checkbox" data-layer="fia-passenger"><span><span class="key"></span>家族の列車</span></label>
<label><input type="checkbox" data-layer="fia-freight"><span><span class="key freight"></span>家財の列車とトラック</span></label>
</div>
<p class="note"><span class="key truck"></span>橙色の破線は、貨物駅から住宅街へ向かう配送区間です。</p></section>
</aside></div>
<div class="description">
<p>市街地の中心部を描いた配置案。徒歩経路は毎分75 mを目安に、既存の徒歩時間に合わせて配置しました。縮尺はこの市街図の設計用です。</p>
<section id="forest-loop"><h2>タルナ大森林の周回</h2>
<p>入口から散策路を一周して入口に戻るまで、歩く時間は合計{trail_total}分。</p>
<table class="trail-table"><thead><tr><th scope="col">区間</th><th scope="col">徒歩</th><th scope="col">到着地での観察・行動</th></tr></thead>
<tbody>{"".join(trail_rows)}</tbody></table></section>
<p>家族の列車はウェダミラ方面からセラナ地域線（R2）で旅客駅に着きます。家財は同じ方面から来る貨物列車で南部の貨物駅に着き、トラックで住宅街へ向かいます。配送口は経路を示すための候補地点で、新居の位置と住所は未決です。</p>
<p><a href="norasera-map.json">施設と経路の編集データ</a></p>
</div></main><script>{SCRIPT}</script></body></html>
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = ROOT / "norasera-map.html"
    html = build()
    if args.check:
        if output.read_text(encoding="utf-8") != html:
            raise SystemExit("Norasera map is stale")
        print("Norasera map and walking distances verified")
    else:
        output.write_text(html, encoding="utf-8")
        print("Wrote norasera-map.html")
