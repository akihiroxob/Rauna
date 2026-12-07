#!/usr/bin/env python3
"""Build draft geography report; layer geometry is hand-drawn on the original concept map."""
import argparse, json, subprocess
from html import escape
from pathlib import Path
root=Path(__file__).resolve().parent
p=json.loads((root/"parameters.json").read_text(encoding="utf-8"))
names=json.loads((root/"names.json").read_text(encoding="utf-8"))
r=json.loads((root/"results.json").read_text(encoding="utf-8"))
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
coords={"continent_northwest":(449,100),"continent_east":(1208,99),"continent_south":(803,585),"F":(209,716),"M":(348,690),"C":(365,798),"W":(253,879)}
name_labels=[]
for entry in names["continents"]+names["lil_states"]:
    x,y=coords[entry["id"]]
    name_labels.append(f'<text x="{x}" y="{y}">{escape(entry["name_ja"])}</text>')
names_layer='<g id="names" font-family="system-ui,sans-serif" font-size="26" font-weight="800" text-anchor="middle" paint-order="stroke" stroke="#102d2b" stroke-width="6" fill="#fff8d9">'+"".join(name_labels)+'</g>'
layers=layers.replace("</svg>",names_layer+"</svg>")
html="""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RAUNA | 地理・気候 設計案</title><style>
*{box-sizing:border-box}body{font:16px/1.8 system-ui,sans-serif;color:#183a35;background:#f6f7f1;margin:0}header{padding:2.4rem max(5vw,1rem);background:#244a43;color:white}header h1{font-size:clamp(2rem,5vw,3.5rem);margin:.25rem 0}header a{color:#d5ece1}main{max-width:1200px;margin:auto;padding:1.2rem}section,article{background:white;border:1px solid #d4ded5;border-radius:12px;padding:1.25rem;margin:1rem 0}h2{line-height:1.45;border-bottom:1px solid #d4ded5;padding-bottom:.4rem}a{color:#20786b}label{display:inline-block;margin-right:1rem}input{accent-color:#437b69}.map{overflow:auto;border-radius:6px}.map svg{width:100%;min-width:650px;height:auto;display:block}.note{font-size:.9rem;color:#547069}.barrow{display:grid;grid-template-columns:100px 1fr 85px;gap:10px;align-items:center;margin:.6rem 0}.track{height:16px;background:#314552;border-radius:5px;overflow:hidden}.bar{height:100%;background:#e6bb69}table{border-collapse:collapse;width:100%;display:block;overflow:auto}th,td{padding:.5rem;border-bottom:1px solid #d4ded5;text-align:left}th{background:#e6eee6}pre{overflow:auto;padding:.8rem;background:#e7eee7;border-radius:6px}@media print{header{background:white;color:#183a35}header a{color:#183a35}section,article{border:0}.map svg{min-width:0}label{display:none}}
</style></head><body><header><small>RAUNA / GEOGRAPHY &amp; CLIMATE</small><h1>地理・気候・エラ分布</h1><p>設計案 · 自然の法則を基礎に、森林から文明へ</p><a href="../index.html">← 設定資料集</a>　<a href="README.md">原本</a>　<a href="results.json">計算結果</a>　<a href="names.json">名称台帳</a></header><main><section><h2>既存地図への概念レイヤー</h2><p>表示項目を切り替える。</p><label><input type="checkbox" data-layer="names" checked>地名</label><label><input type="checkbox" data-layer="wind">風（白い矢印）</label><label><input type="checkbox" data-layer="ocean">海流（暖流・寒流）</label><label><input type="checkbox" data-layer="tectonics">造山帯・島弧候補</label><label><input type="checkbox" data-layer="ela">エラ流束の例（W/m²）</label><div class="map">"""+layers+"""</div><p class="note">既存の概念地図を改変せずに重ねた模式図。海流は代表的な表層の方向、橙色の破線は沈み込み候補、黄色は古い造山帯候補。厳密なプレート境界・気候予測・緯経度ではありません。横スクロールで拡大表示できます。</p></section><section><h2>森林州の昼の長さ（北緯47度）</h2>"""+bars+"""<p class="note">大気屈折・地形を無視。気温・降水量の計算ではない。黄：昼、濃紺：夜。</p><h2>エラ流束と直接依存度</h2><table><tr><th>州</th><th>局所流束 W/m²</th><th>代表種族の依存度</th></tr>"""+rows+"""</table><p class="note">州平均ではなく、居住環境の例。代謝モデルと全球熱収支は既存エラ物理学を参照。</p></section><article>"""+article+"""</article></main><script>for(const input of document.querySelectorAll("input[data-layer]")){input.addEventListener("change",()=>{document.getElementById(input.dataset.layer).style.display=input.checked?"":"none"})}</script></body></html>\n"""
parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true");args=parser.parse_args();path=root/"index.html"
if args.check: assert path.read_text(encoding="utf-8")==html
else: path.write_text(html,encoding="utf-8")
print("geography reading edition verified" if args.check else "wrote geography/index.html")
