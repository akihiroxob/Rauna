#!/usr/bin/env python3
"""Build draft geography report; layer geometry is hand-drawn on the original concept map."""
import argparse, json, subprocess
from html import escape
from pathlib import Path
root=Path(__file__).resolve().parent
p=json.loads((root/"parameters.json").read_text(encoding="utf-8"))
names=json.loads((root/"names.json").read_text(encoding="utf-8"))
r=json.loads((root/"results.json").read_text(encoding="utf-8"))
transport=json.loads((root/"international-transport.json").read_text(encoding="utf-8"))
lil=json.loads((root/"lil-transport.json").read_text(encoding="utf-8"))
watersheds = json.loads((root / "watersheds.json").read_text(encoding="utf-8"))
article=subprocess.run(["pandoc","-f","gfm","-t","html5"],input=(root/"README.md").read_text(encoding="utf-8"),text=True,encoding="utf-8",capture_output=True,check=True).stdout
day=next(x for x in r["daylight"] if x["latitude_deg_north"]==p["forest_reference_latitude_deg_north"])
bars="".join(f'<div class="barrow"><b>{label}</b><div class="track"><div class="bar" style="width:{100*day[k]["daylight_hours"]/24:.2f}%"></div></div><strong>{day[k]["daylight_hours"]:.2f} h</strong></div>' for label,k in (("冬至","winter_solstice"),("春分・秋分","equinox"),("夏至","summer_solstice")))
rows="".join(f'<tr><td>{x["state"]}</td><td>{x["incident_ela_W_m2"][0]}–{x["incident_ela_W_m2"][1]}</td><td>{x["direct_metabolic_share"][0]*100:.2f}–{x["direct_metabolic_share"][1]*100:.2f}%</td></tr>' for x in r["state_local_examples"])
# This SVG uses existing illustration pixels as coordinates, not latitude/longitude.
layers="""<svg viewBox="0 0 1536 1024" xmlns="http://www.w3.org/2000/svg" aria-label="既存の概念地図に追加した暫定的な風、海流、地質のレイヤー">
<defs><marker id="arrowWind" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M1 1 L11 6 L1 11Z" fill="#e8f5ff"/></marker><marker id="arrowWarm" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="6" markerHeight="6" orient="auto"><path d="M1 1 L11 6 L1 11Z" fill="#ff9d76"/></marker><marker id="arrowCold" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="6" markerHeight="6" orient="auto"><path d="M1 1 L11 6 L1 11Z" fill="#9be1f5"/></marker></defs>
<image href="../assets/atlas-display.webp" width="1536" height="1024"/>
<g id="wind" style="display:none" fill="none" stroke="#e8f5ff" stroke-width="7" stroke-dasharray="13 9" stroke-linecap="round" marker-end="url(#arrowWind)">
<path d="M38 194 Q78 190 130 188"/><path d="M752 196 Q848 190 940 195"/><path d="M1434 247 L1503 247"/><path d="M916 365 Q813 365 730 365"/><path d="M1050 582 Q920 579 798 590"/><path d="M1040 742 Q1146 741 1220 742"/>
</g><g id="ocean" style="display:none" fill="none" stroke-linecap="round" stroke-width="11">
<path d="M651 407 Q705 361 700 286 Q729 215 815 217 Q860 207 947 221" stroke="#ff9d76" marker-end="url(#arrowWarm)"/>
<path d="M956 242 Q929 310 945 366 Q932 405 885 425" stroke="#9be1f5" marker-end="url(#arrowCold)"/>
<path d="M1484 376 Q1510 306 1497 196 Q1501 165 1530 162" stroke="#ff9d76" marker-end="url(#arrowWarm)"/>
<path d="M18 163 Q67 163 136 179" stroke="#ff9d76" marker-end="url(#arrowWarm)"/>
<path d="M130 237 Q101 303 120 355" stroke="#9be1f5" marker-end="url(#arrowCold)"/>
<path d="M909 434 Q804 432 693 420" stroke="#9be1f5" marker-end="url(#arrowCold)"/>
</g><g id="tectonics" style="display:none" fill="none" stroke-linecap="round" stroke-width="8" stroke-dasharray="13 10">
<path d="M285 56 Q310 128 315 200 T337 297 Q337 347 328 379" stroke="#ffd47c"/>
<path d="M1454 121 Q1494 208 1490 311 Q1477 359 1442 414" stroke="#ef9263"/>
<path d="M1230 594 Q1274 622 1261 680 Q1218 721 1178 751" stroke="#ef9263"/>
<path d="M886 559 Q932 615 957 705 Q944 788 899 834" stroke="#ffd47c"/>
</g><g id="ela" style="display:none" font-family="system-ui,sans-serif" font-size="23" font-weight="700" text-anchor="middle" paint-order="stroke" stroke="#182d30" stroke-width="5" fill="#f6eaff">
<text x="206" y="652">F 12–18</text><text x="354" y="625">M 20–35</text><text x="367" y="814">C 3–12</text><text x="228" y="876">W 5–12</text>
<text x="755" y="289">海洋 0.6</text><text x="456" y="201">低流束域の例 2.5</text><text x="1200" y="392">地質・流束は別レイヤー</text>
</g></svg>"""
# Names are independent of the original artwork and preserve its stable IDs.
coords={"continent_northwest":(449,100),"continent_east":(1208,99),"continent_south":(803,585),"N2":(425,169),"N2-inland":(493,218),"N3":(463,312),"N4":(1193,207),"N5":(1151,433),"N6":(828,674),"F":(209,716),"M":(348,690),"C":(365,798),"W":(253,879)}
name_labels=[]
capitals = [country["capital"] for country in names["countries"] if "capital" in country]
for entry in names["continents"]+names["countries"]+capitals+names["lil_states"]:
    x,y=coords[entry["id"]]
    name_labels.append(f'<text x="{x}" y="{y}">{escape(entry["name_ja"])}</text>')
names_layer='<g id="names" font-family="system-ui,sans-serif" font-size="26" font-weight="800" text-anchor="middle" paint-order="stroke" stroke="#102d2b" stroke-width="6" fill="#fff8d9">'+"".join(name_labels)+'</g>'

river_names = {entry["id"]: entry["name_ja"] for entry in names["landmarks"]}
def render_river_layer(layer_id, view, *, scale, color):
    parts = []
    for river in watersheds["rivers"]:
        if river["view"] != view:
            continue
        lines = [(river["mainstem"], 5)]
        lines.extend((line, 2.5) for line in river["tributaries"] + river.get("mouth_branches", []))
        for line, width in lines:
            points = " ".join(f"{x},{y}" for x, y in line)
            parts.append(
                f'<polyline points="{points}" stroke="#123d46" stroke-width="{(width + 3) * scale:g}"/>'
                f'<polyline points="{points}" stroke="{color}" stroke-width="{width * scale:g}"/>'
            )
        x, y = river["label_at"]
        parts.append(
            f'<text x="{x}" y="{y}" text-anchor="middle" paint-order="stroke" '
            f'font-size="{21 * scale:g}" font-weight="800" fill="#e2fff2" stroke="#123d46" stroke-width="{4 * scale:g}">'
            f'{escape(river_names[river["id"]])}</text>'
        )
    return (
        f'<g id="{layer_id}" style="display:none" fill="none" stroke-linecap="round" stroke-linejoin="round">'
        + "".join(parts) + '</g>'
    )

river_layer = render_river_layer("rivers", "world", scale=1, color="#65f5ba")

transport_modes = {
    "sea": ("国際航路", "#6ee7ff", ""),
    "air": ("国際航空路", "#ffd3f4", "3 12"),
    "land": ("陸上回廊", "#ffdd7d", "14 7"),
}
transport_layers = []
transport_controls = []
transport_rows = []
international_links = {
    node["international_route"]: (node_id, node)
    for node_id, node in lil["nodes"].items() if "international_route" in node
}
nodes = transport["nodes"]
for mode, (label, color, dash) in transport_modes.items():
    layer_id = f"transport-{mode}"
    legend = f'<svg width="32" height="12" aria-hidden="true"><path d="M2 6H30" stroke="{color}" stroke-width="4" stroke-linecap="round" stroke-dasharray="{dash}"/></svg>'
    transport_controls.append(f'<label><input type="checkbox" data-layer="{layer_id}" checked><span class="route-key">{legend}</span>{label}</label>')
    route_lines = []
    active_nodes = {}
    for route in transport["routes"]:
        if route["mode"] != mode:
            continue
        start = nodes[route["from"]]
        end = nodes[route["to"]]
        active_nodes.update({route["from"]: start, route["to"]: end})
        points = " ".join(f"{x},{y}" for x, y in [start["at"], *route["via"], end["at"]])
        route_id = escape(route["id"])
        endpoints = " ↔ ".join(escape(f'{node["name"]}（{node["country"]}）') for node in (start, end))
        domestic_link = ""
        if route["id"] in international_links:
            node_id, node = international_links[route["id"]]
            if node["international_node"] not in (route["from"], route["to"]):
                raise ValueError(f'{route_id}: domestic link does not match an endpoint')
            domestic_link = f' <a href="#lil-node-{escape(node_id)}">{escape(node["name"])}への接続</a>'
        transport_rows.append(f'<tr id="route-{route_id}"><th scope="row">{route_id}</th><td>{label}</td><td>{endpoints}</td><td>{escape(route["purpose"])}{domestic_link}</td></tr>')
        route_lines.append(
            f'<a href="#route-{route_id}" aria-label="{route_id} {endpoints}"><title>{route_id} {endpoints}</title>'
            f'<polyline points="{points}" stroke="transparent" stroke-width="24"/>'
            f'<polyline points="{points}" stroke="#152b34" stroke-width="9" stroke-dasharray="{dash}"/>'
            f'<polyline points="{points}" stroke="{color}" stroke-width="5" stroke-dasharray="{dash}"/></a>'
        )
    markers = "".join(
        f'<circle cx="{node["at"][0]}" cy="{node["at"][1]}" r="6" fill="{color}" stroke="#152b34" stroke-width="2"><title>{escape(node["name"])}</title></circle>'
        for node in active_nodes.values()
    )
    transport_layers.append(f'<g id="{layer_id}" fill="none" stroke-linecap="round" stroke-linejoin="round">{"".join(route_lines)}{markers}</g>')

layers = layers.replace("</svg>", river_layer + "".join(transport_layers) + names_layer + "</svg>")
layers = layers.replace("既存の概念地図に追加した暫定的な風、海流、地質のレイヤー", "地名、河川、自然環境と国際交通網を重ねたラウナの概念地図")


def render_fia_journey(data):
    nodes = data["nodes"]
    journey = data["journeys"]["fia-move"]
    routes = {route["id"]: route for route in data["routes"]}
    styles = {"family": ("#b3efff", 7, ""), "household": ("#ffb2df", 2.7, "5 3")}
    controls, groups, details = [], [], []
    for itinerary in journey["itineraries"]:
        layer_id = escape("fia-" + itinerary["id"])
        title = escape(itinerary["name"])
        color, width, dash = styles[itinerary["id"]]
        controls.append(
            f'<label><input type="checkbox" data-layer="{layer_id}">'
            f'<span class="route-key"><svg width="32" height="12" aria-hidden="true">'
            f'<path d="M2 6H30" stroke="{color}" stroke-width="4" stroke-dasharray="{dash}"/></svg></span>{title}</label>'
        )
        geometry, steps = [], []
        current = journey["origin"]
        for leg in itinerary["legs"]:
            detail = escape(leg["detail"])
            if leg["mode"] == "truck":
                if leg["at"] != current:
                    raise ValueError(f"{layer_id}: local truck leg is disconnected")
                x, y = nodes[current]["at"]
                geometry.append(f'<circle cx="{x}" cy="{y}" r="7" stroke="{color}" stroke-width="2"/>')
                steps.append(f"<li>{detail}</li>")
                continue
            route = routes[leg["route"]]
            if route["mode"] != leg["mode"] or leg["from"] != current:
                raise ValueError(f"{layer_id}: rail leg is disconnected")
            start = route["nodes"].index(current)
            end = route["nodes"].index(leg["to"])
            if abs(start - end) != 1:
                raise ValueError(f"{layer_id}: rail leg must follow an adjacent pair of nodes")
            via = route["via"][min(start, end)]
            current = leg["to"]
            points = [nodes[leg["from"]]["at"], *(via if start < end else reversed(via)), nodes[current]["at"]]
            point_list = " ".join(f"{x},{y}" for x, y in points)
            geometry.append(
                f'<polyline points="{point_list}" stroke="#152b34" stroke-width="{width+1}" stroke-dasharray="{dash}"/>'
                f'<polyline points="{point_list}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>'
            )
            route_id = escape(route["id"])
            steps.append(f'<li>{detail} <a href="#lil-route-{route_id}">{route_id}</a></li>')
        if current != journey["destination"]:
            raise ValueError(f"{layer_id}: itinerary does not reach its destination")
        groups.append(f'<g id="{layer_id}" style="display:none" fill="none" stroke-linecap="round" stroke-linejoin="round" pointer-events="none">{"".join(geometry)}</g>')
        details.append(f'<h4>{title}</h4><ol>{"".join(steps)}</ol>')
    return "".join(controls), "".join(groups), "".join(details)


def render_lil_map(data):
    nodes = data["nodes"]
    modes = {"rail": ("鉄道", "#70ebcb", ""), "road": ("道路", "#ffd47c", "4 2.5")}
    state_names = {state["id"]: state["name_ja"] for state in names["lil_states"]}
    controls, groups, node_rows, route_rows = [], [], [], []
    controls.append('<label><input type="checkbox" data-layer="lil-rivers">河川（太線は本流・細線は支流と分流）</label>')
    groups.append(render_river_layer("lil-rivers", "lil", scale=0.55, color="#7fbcff"))
    for mode, (label, color, dash) in modes.items():
        layer_id = f"lil-{mode}"
        controls.append(
            f'<label><input type="checkbox" data-layer="{layer_id}" checked>'
            f'<span class="route-key"><svg width="32" height="12" aria-hidden="true">'
            f'<path d="M2 6H30" stroke="{color}" stroke-width="4" stroke-dasharray="{dash}"/></svg></span>{label}</label>'
        )
        lines = []
        for route in data["routes"]:
            if route["mode"] != mode:
                continue
            route_id = escape(route["id"])
            title = escape(route["name"])
            start, *stops = route["nodes"]
            points = [nodes[start]["at"]]
            if len(stops) != len(route["via"]):
                raise ValueError(f'{route["id"]}: each pair of stops needs a geometry entry')
            for stop, via in zip(stops, route["via"]):
                points.extend([*via, nodes[stop]["at"]])
            point_list = " ".join(f"{x},{y}" for x, y in points)
            lines.append(
                f'<a href="#lil-route-{route_id}" aria-label="{title}"><title>{title}</title>'
                f'<polyline points="{point_list}" stroke="transparent" stroke-width="8"/>'
                f'<polyline points="{point_list}" stroke="#152b34" stroke-width="4.5" stroke-dasharray="{dash}"/>'
                f'<polyline points="{point_list}" stroke="{color}" stroke-width="2.2" stroke-dasharray="{dash}"/></a>'
            )
            stops_text = " → ".join(escape(nodes[stop]["name"]) for stop in route["nodes"])
            route_rows.append(f'<tr id="lil-route-{route_id}"><th scope="row">{title}</th><td>{label}</td><td>{stops_text}</td><td>{escape(route["role"])}</td></tr>')
        groups.append(f'<g id="{layer_id}" fill="none" stroke-linecap="round" stroke-linejoin="round">{"".join(lines)}</g>')

    markers = []
    for node_id, node in nodes.items():
        node_id = escape(node_id)
        title = escape(node["name"])
        x, y = node["at"]
        label_x, label_y = node["label_at"]
        dot = (
            f'<circle cx="{x}" cy="{y}" r="3.6" fill="#fff" stroke="#152b34" stroke-width="1.5"/>'
            if node["kind"] == "city" else
            f'<path d="M{x} {y-4} l4 4 -4 4 -4 -4Z" fill="#ffd3f4" stroke="#152b34" stroke-width="1.5"/>'
        )
        map_label = "国境連絡点" if node["kind"] == "border" else title
        markers.append(
            f'<a href="#lil-node-{node_id}" aria-label="{title}"><title>{title}</title>{dot}'
            f'<text x="{label_x}" y="{label_y}">{map_label}</text></a>'
        )
        population = f'{node["population"]:,}人' if "population" in node else "—"
        link = ""
        if "international_route" in node:
            international_route = escape(node["international_route"])
            link = f' <a href="#route-{international_route}">国際経路 {international_route}</a>'
        node_rows.append(
            f'<tr id="lil-node-{node_id}"><th scope="row">{title}</th>'
            f'<td>{escape(state_names[node["state"]])}</td><td>{population}</td><td>{escape(node["role"])}{link}</td></tr>'
        )
    view_box = " ".join(map(str, data["view_box"]))
    journey_controls, journey_layers, journey_details = render_fia_journey(data)
    svg = (
        f'<svg viewBox="{view_box}" xmlns="http://www.w3.org/2000/svg" aria-label="リル連邦の都市と交通網">'
        '<image href="../assets/atlas-display.webp" width="1536" height="1024"/>'
        + "".join(groups) + journey_layers
        + '<g class="lil-markers" text-anchor="middle">' + "".join(markers) + '</g></svg>'
    )
    return f"""
<section id="lil-transport"><h2>リル連邦の都市と交通網</h2>
<p>リル連邦の拡大図。白丸は都市、ひし形は国際交通の接続点。地図上の拠点や経路を選ぶと、一覧で詳細を確認できます。</p>
<div class="transport-controls" role="group" aria-label="リル連邦の交通網の表示">{"".join(controls)}</div>
<div id="fia-move" class="transport-controls" role="group" aria-label="フィアの引っ越し経路の表示">{journey_controls} <a href="#fia-move-details">引っ越し経路の詳細</a></div>
<div class="map lil-map">{svg}</div>
<p class="note">地図上の位置は設計案です。人口はノラセラの既存設定と、新たに提案する各都市の人口を掲載しています。<a href="lil-transport.json">都市と交通網のデータ</a></p>
<h3 id="fia-move-details">フィアの引っ越し</h3>
<p>旧居のあるウェダルアからノラセラへ。線は鉄道区間、家財の経路に表示する丸い輪は市内のトラック区間を示します。家族と家財の鉄道区間は同じで、乗る列車とウェダミラでの乗り継ぎ・積み替え先が異なります。<a href="../daily-life/norasera-map.html#fia-arrival">ノラセラ市内の到着経路</a></p>
{journey_details}
<h3>都市・国際接続点</h3>
<table><thead><tr><th scope="col">拠点</th><th scope="col">州</th><th scope="col">人口</th><th scope="col">役割</th></tr></thead><tbody>{"".join(node_rows)}</tbody></table>
<h3>鉄道と道路</h3>
<table><thead><tr><th scope="col">路線</th><th scope="col">種別</th><th scope="col">経由地</th><th scope="col">役割</th></tr></thead><tbody>{"".join(route_rows)}</tbody></table></section>
"""


html="""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RAUNA | 地理・気候 設計案</title><style>
*{box-sizing:border-box}body{font:16px/1.8 system-ui,sans-serif;color:#183a35;background:#f6f7f1;margin:0}header{padding:2.4rem max(5vw,1rem);background:#244a43;color:white}header h1{font-size:clamp(2rem,5vw,3.5rem);margin:.25rem 0}header a{color:#d5ece1}main{max-width:1200px;margin:auto;padding:1.2rem}section,article{background:white;border:1px solid #d4ded5;border-radius:12px;padding:1.25rem;margin:1rem 0}h2{line-height:1.45;border-bottom:1px solid #d4ded5;padding-bottom:.4rem}a{color:#20786b}label{display:inline-block;margin-right:1rem}input{accent-color:#437b69}.route-key{display:inline-flex;vertical-align:middle;background:#152b34;border-radius:4px;margin:0 .3rem}.transport-controls{margin:.5rem 0}.map a:focus polyline:last-child,.map a:hover polyline:last-child{stroke:white;stroke-width:8}tr:target{background:#ffefb9}.map{overflow:auto;border-radius:6px}.map svg{width:100%;min-width:650px;height:auto;display:block}.lil-map{max-width:800px;margin:auto}.lil-map svg{min-width:460px}.lil-map a:hover polyline:last-child,.lil-map a:focus polyline:last-child{stroke-width:3.3}.lil-markers{font:700 9px system-ui,sans-serif;fill:white;stroke:#152b34;stroke-width:2.5;stroke-linejoin:round;paint-order:stroke}.lil-markers a:hover,.lil-markers a:focus{fill:#ffd47c}.note{font-size:.9rem;color:#547069}.barrow{display:grid;grid-template-columns:100px 1fr 85px;gap:10px;align-items:center;margin:.6rem 0}.track{height:16px;background:#314552;border-radius:5px;overflow:hidden}.bar{height:100%;background:#e6bb69}table{border-collapse:collapse;width:100%;display:block;overflow:auto}th,td{padding:.5rem;border-bottom:1px solid #d4ded5;text-align:left}th{background:#e6eee6}pre{overflow:auto;padding:.8rem;background:#e7eee7;border-radius:6px}@media print{header{background:white;color:#183a35}header a{color:#183a35}section,article{border:0}.map svg{min-width:0}label{display:none}}
</style></head><body>
<header><small>RAUNA / GEOGRAPHY &amp; CLIMATE</small><h1>地理・気候・エラ分布</h1><p>設計案 · 自然の法則を基礎に、森林から文明へ</p><a href="../index.html">← 設定資料集</a>　<a href="README.md">原本</a>　<a href="results.json">計算結果</a>　<a href="names.json">名称台帳</a></header>
<main>
<section id="world-map"><h2>既存地図への概念レイヤー</h2><p>表示項目を切り替える。<a href="#lil-transport">リル連邦の拡大図へ</a></p><label><input type="checkbox" data-layer="names" checked>地名</label><label><input type="checkbox" data-layer="rivers">河川（太線は本流・細線は支流）</label><label><input type="checkbox" data-layer="wind">風（白い矢印）</label><label><input type="checkbox" data-layer="ocean">海流（暖流・寒流）</label><label><input type="checkbox" data-layer="tectonics">造山帯・島弧候補</label><label><input type="checkbox" data-layer="ela">エラ流束の例（W/m²）</label>
<div class="transport-controls" role="group" aria-label="国際交通網の表示">"""+ "".join(transport_controls) +"""</div>
<div class="map">"""+layers+"""</div><p class="note">既存の概念地図を改変せずに重ねた模式図。海流は代表的な表層の方向、橙色の破線は沈み込み候補、黄色は古い造山帯候補。厳密なプレート境界・気候予測・緯経度ではありません。横にスクロールすると地図の続きを見られます。</p>
<h3>国際交通網の設計案</h3><p>各経路を選ぶと、下の一覧で両端の拠点と用途を確認できます。都市名が未決の拠点は、位置と役割で示します。<a href="international-transport.json">国際交通網のデータ</a></p><table><thead><tr><th scope="col">経路</th><th scope="col">種別</th><th scope="col">拠点</th><th scope="col">用途と経路</th></tr></thead><tbody>"""+ "".join(transport_rows) +"""</tbody></table></section>
"""+render_lil_map(lil)+"""
<section><h2>森林州の昼の長さ（北緯47度）</h2>"""+bars+"""<p class="note">大気屈折・地形を無視。気温・降水量の計算ではない。黄：昼、濃紺：夜。</p><h2>エラ流束と直接依存度</h2><table><tr><th>州</th><th>局所流束 W/m²</th><th>代表種族の依存度</th></tr>"""+rows+"""</table><p class="note">州平均ではなく、居住環境の例。代謝モデルと全球熱収支は既存エラ物理学を参照。</p></section>
<article>"""+article+"""</article></main>
<script>for(const input of document.querySelectorAll("input[data-layer]")){input.addEventListener("change",()=>{document.getElementById(input.dataset.layer).style.display=input.checked?"":"none"})}</script></body></html>\n"""
parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true");args=parser.parse_args();path=root/"index.html"
if args.check: assert path.read_text(encoding="utf-8")==html
else: path.write_text(html,encoding="utf-8")
print("geography reading edition verified" if args.check else "wrote geography/index.html")
