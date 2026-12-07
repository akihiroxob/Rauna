#!/usr/bin/env python3
"""Build the self-contained, illustrated reading edition from the Rauna source files.
Requires Python 3.9+ and pandoc on PATH. No network access or external JS/CSS.
"""
from __future__ import annotations
import base64
import csv
import html
import json
import mimetypes
import re
import shutil
import subprocess
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parent.parent
WORLD = ROOT / "Rauna_世界設定_v0.1.md"
SCIENCE = ROOT / "Rauna_科学検証_v0.1.md"
OUT = ROOT / "index.html"
E = html.escape
PARAMS = json.loads((ROOT / "planet_parameters.json").read_text(encoding="utf-8"))

def data_uri(path: Path, mime: str | None = None) -> str:
    mime = mime or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return "data:" + mime + ";base64," + base64.b64encode(path.read_bytes()).decode("ascii")

def image_figure(src: str, alt: str, title: str, caption: str) -> str:
    return f'<figure><img src="{src}" alt="{E(alt)}" loading="lazy"><figcaption><span class="art-caption">{E(title)}</span>{E(caption)}</figcaption></figure>'

def graphic(title: str, svg: str, caption: str) -> str:
    return f'<figure><div class="figure-pretitle">{E(title)}</div><div class="figure-content">{svg}</div><figcaption>{E(caption)}</figcaption></figure>'

def chapters(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    intro, result = [], []
    current = None
    for line in lines[1:]:
        if line.startswith("## "):
            current = (line[3:], [])
            result.append(current)
        elif current is None:
            intro.append(line)
        else:
            current[1].append(line)
    return "\n".join(intro), [(name, "\n".join(body)) for name, body in result]

LINKS = {
 "Rauna_世界設定_v0.1.md":"#world-intro",
 "Rauna_科学検証_v0.1.md":"#science-intro",
 "maps/world-atlas-01.png":"#world-03",
 "planet_parameters.json":"#appendix-data",
 "sim/README.md":"#appendix-data",
}

def convert(markdown: str, ident: str) -> str:
    # The map is rendered with a bespoke caption and enlarge control.
    markdown = re.sub(r"^!\[.*?\]\(maps/world-atlas-01\.png\)\s*$","",markdown,flags=re.M)
    for old,new in LINKS.items():
        markdown = markdown.replace("]("+old+")","]("+new+")")
    result = subprocess.run(
        ["pandoc","--from=markdown+pipe_tables+fenced_code_blocks","--to=html5","--wrap=none","--id-prefix="+ident+"-"],
        input=markdown,text=True,capture_output=True,check=True).stdout
    # Pandoc prefixes internal anchors; inter-document links must target global sections.
    for target in set(LINKS.values()):
        result=result.replace('href="#'+ident+'-'+target[1:]+'"','href="'+target+'"')
    result = re.sub(r"(<table\b[^>]*>)",r'<div class="table-wrap">\1',result)
    result = result.replace("</table>","</table></div>")
    for label,clazz in [("合意","agreed"),("暫定","provisional"),("未決","unresolved"),("検証","verification")]:
        # Exact table cells and emphasized status words only.
        result=re.sub(rf"(<(?:td|strong)(?: [^>]*)?>){label}(</(?:td|strong)>)",
                      rf'\1<span class="badge {clazz}">{label}</span>\2',result)
    return result

def orbit_svg() -> str:
    # Radii use the finer10k actual distance envelopes. Central planet radius is
    # exaggerated; moon positions are illustrative.
    with (ROOT/"sim/results/summary.csv").open(encoding="utf-8") as f:
        row=next(r for r in csv.DictReader(f) if r["case"]=="finer10k")
    inner_lo,inner_hi=float(row["inner_dist_min"]),float(row["inner_dist_max"])
    outer_lo,outer_hi=float(row["outer_dist_min"]),float(row["outer_dist_max"])
    inner_period,outer_period=float(row["period_days_inner"]),float(row["period_days_outer"])
    min_sep=float(row["min_moon_sep"])
    moons={m["id"]:m for m in PARAMS["moons"]}
    ai=moons["inner"]["initial_jacobi_semimajor_axis_km"]
    ao=moons["outer"]["initial_jacobi_semimajor_axis_km"]
    mi=moons["inner"]["mass_ratio_earth_moon"]*100
    mo=moons["outer"]["mass_ratio_earth_moon"]*100
    scale=239/max(outer_hi,inner_hi,ai,ao)
    cx,cy=239,251
    def circle_range(r0,r1,color):
        return f'<circle cx="{cx}" cy="{cy}" r="{(r0+r1)/2*scale:.2f}" fill="none" stroke="{color}" stroke-width="{(r1-r0)*scale:.2f}" opacity=".35"/>'
    parts=[f'<svg class="diagram" role="img" aria-labelledby="orbits-title" viewBox="0 0 650 505" xmlns="http://www.w3.org/2000/svg"><title id="orbits-title">2つの月の軌道距離の範囲</title>']
    # Make the largest radial range fit into the 500px illustration.
    for lo,hi,col in [(inner_lo,inner_hi,"#a76abd"),(outer_lo,outer_hi,"#537aa7")]:
        parts.append(circle_range(lo,hi,col))
    for r,col in [(ai,"#9764ab"),(ao,"#50749b")]:
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r*scale:.2f}" fill="none" stroke="{col}" stroke-dasharray="5 5" stroke-width="1.8" opacity=".8"/>')
    parts += [
        '<circle cx="239" cy="251" r="9" fill="#5b94b7" stroke="#264f58" stroke-width="1.5"/><path d="M234 247l5-5 7 5-2 5-5-1-3 4z" fill="#b5d0a5"/>',
        '<text x="239" y="276" text-anchor="middle" font-size="12">惑星ラウナ</text>',
        f'<circle cx="{cx-ai*scale:.1f}" cy="{cy}" r="6" fill="#c8abd5" stroke="#9764ab"/><circle cx="{cx+ao*scale/2**.5:.1f}" cy="{cy-ao*scale/2**.5:.1f}" r="12" fill="#b6c8dc" stroke="#50749b"/>',
        '<path d="M415 84H478" stroke="#50749b" stroke-width="1.3"/><rect x="478" y="49" width="164" height="94" rx="9" fill="#e6edf4" stroke="#b9cddd"/>',
        f'<text x="490" y="70" font-weight="700">大月</text><text x="490" y="92" font-size="12">{outer_lo/10000:.1f}～{outer_hi/10000:.1f}万 km</text><text x="490" y="111" font-size="12">平均公転 {outer_period:.2f}日</text><text x="490" y="129" font-size="12">質量：月の{mo:g}%</text>',
        '<path d="M121 245V197H477" fill="none" stroke="#9764ab" stroke-width="1.3"/><rect x="478" y="161" width="164" height="94" rx="9" fill="#f0e9f3" stroke="#d9c5e3"/>',
        f'<text x="490" y="183" font-weight="700">小月</text><text x="490" y="205" font-size="12">{inner_lo/10000:.1f}～{inner_hi/10000:.1f}万 km</text><text x="490" y="224" font-size="12">平均公転 {inner_period:.2f}日</text><text x="490" y="242" font-size="12">質量：月の{mi:g}%</text>',
        '<rect x="478" y="290" width="164" height="94" rx="9" fill="#edf2e9" stroke="#c4d4c5"/>',
        f'<text x="490" y="315" font-size="12">最小月間距離</text><text x="490" y="341" font-size="18" font-weight="700">約{min_sep/10000:.1f}万 km</text><text x="490" y="366" font-size="11">1万年・30分刻み</text>',
        '</svg>'
    ]
    return "".join(parts)

def plot_svg() -> str:
    # Exact BIN ranges from the original 100,000-year run; no invented data.
    data=[]
    for row in (ROOT/"sim/results/base100k.txt").read_text().splitlines():
        match=re.search(r"^BIN year=(\d+) inner_dist=([\d.]+)\.\.([\d.]+) outer_dist=([\d.]+)\.\.([\d.]+)",row)
        if match: data.append(tuple(float(x) for x in match.groups()))
    assert len(data)==100 and data[-1][0]==100000
    left,top,w,h=81,30,640,242
    def xp(t):return left+t/100000*w
    def yp(k):return top+(450000-k)/350000*h
    parts=['<svg class="diagram" role="img" aria-labelledby="graph-title" viewBox="0 0 755 320" xmlns="http://www.w3.org/2000/svg"><title id="graph-title">10万年間の各千年区間における衛星距離の最小値と最大値</title>']
    for d in range(100000,450001,50000):
        y=yp(d);parts+=[f'<line x1="{left}" x2="{left+w}" y1="{y:.2f}" y2="{y:.2f}" stroke="#dce3dc"/>',f'<text x="{left-8}" y="{y+4:.2f}" font-size="11" text-anchor="end">{d//10000}万</text>']
    for t in range(0,100001,20000):
        x=xp(t);parts+=[f'<line x1="{x:.2f}" x2="{x:.2f}" y1="{top}" y2="{top+h}" stroke="#e1e7df"/>',f'<text x="{x:.2f}" y="{top+h+17}" font-size="11" text-anchor="middle">{t//10000}万</text>']
    for low,high,col in [(1,2,"#9764ab"),(3,4,"#50749b")]:
        # Treat each BIN as a horizontal step spanning the preceding 1,000 yr.
        hi=[];lo=[]
        for v in data:
            hi += [(xp(v[0]-1000),yp(v[high])),(xp(v[0]),yp(v[high]))]
            lo += [(xp(v[0]-1000),yp(v[low])),(xp(v[0]),yp(v[low]))]
        polygon=" ".join(f"{x:.2f},{y:.2f}" for x,y in hi+list(reversed(lo)))
        parts.append(f'<polygon points="{polygon}" fill="{col}" fill-opacity=".48" stroke="{col}" stroke-width="1.4"/>')
    parts += ['<text x="16" y="16" font-size="11">距離 (km)</text>','<text x="721" y="309" text-anchor="end" font-size="11">経過年</text>',f'<text x="{xp(2000)}" y="{yp(419000)}" fill="#426d95" font-weight="bold">大月</text>',f'<text x="{xp(2000)}" y="{yp(230000)}" fill="#805295" font-weight="bold">小月</text>','</svg>']
    return "".join(parts)

def tide_svg() -> str:
    with (ROOT/"sim/results/summary.csv").open(encoding="utf-8") as f:
        rows={r["case"]:r for r in csv.DictReader(f)}
    left, scale=126,340
    output=['<svg class="diagram" role="img" aria-labelledby="tides-title" viewBox="0 0 710 180" xmlns="http://www.w3.org/2000/svg"><title id="tides-title">潮汐成分の変動範囲</title>']
    for value in [0,.5,1,1.5]:
        x=left+value*scale
        output.append(f'<line x1="{x}" x2="{x}" y1="16" y2="142" stroke="#dce3dc"/><text x="{x}" y="161" text-anchor="middle" font-size="11">{value:.1f}</text>')
    for key,label,y,color in [("spinearth10k","地球型",42,"#7190b4"),("spin10k","ラウナ",97,"#ad82c4")]:
        a=float(rows[key]["spin_tide_metric_min"]);b=float(rows[key]["spin_tide_metric_max"])
        output.append(f'<text x="12" y="{y+5}" font-weight="700">{label}</text><rect x="{left+a*scale:.3f}" y="{y-13}" width="{(b-a)*scale:.3f}" height="26" rx="5" fill="{color}"/><text x="{left+a*scale+5:.2f}" y="{y-18}" font-size="11">{a:.3f}</text><text x="{left+b*scale:.2f}" y="{y-18}" text-anchor="end" font-size="11">{b:.3f}</text>')
    output.append('</svg>')
    return "".join(output)

def magic_figure() -> str:
    return """<figure><div class="figure-pretitle">魔素の生成と利用 — 仮説モデル</div><div class="figure-content"><div class="flow-grid">
    <div class="flow-step"><span>01 / RESERVOIR</span><strong>未知の場</strong>エネルギー供給源。総量・補給機構は未決。</div>
    <div class="flow-step"><span>02 / CONVERSION</span><strong>マントル</strong>高温高圧、特殊な物質構造で魔素へ変換。</div>
    <div class="flow-step"><span>03 / PROPAGATION</span><strong>地殻・大気・地下</strong>透過・吸収・散乱。地質や周波数で分布に差。</div>
    <div class="flow-step"><span>04 / USE</span><strong>生命・技術</strong>特定帯域を吸収、感知、変換。有限の出力。</div>
    </div></div><figcaption>創作上の仮説。通常の地熱だけがエネルギー供給源なのではなく、地熱や圧力は変換を成立させる条件の一部。</figcaption></figure>"""

def skin_figure() -> str:
    svg="""<svg class="diagram" role="img" aria-labelledby="skin-title" viewBox="0 0 650 290" xmlns="http://www.w3.org/2000/svg">
    <title id="skin-title">体毛から皮膚の魔素吸収細胞への概念図</title>
    <defs><marker id="skin-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#9d71b2"/></marker></defs>
    <rect x="34" y="104" width="410" height="35" rx="5" fill="#f0c8a8"/><rect x="34" y="139" width="410" height="75" fill="#e9b6ad"/><rect x="34" y="214" width="410" height="54" rx="5" fill="#e9d7ad"/>
    <path d="M70 110q18-45 1-72M133 110q20-40 3-70M201 110q10-42-4-68M268 110q20-50 1-75M338 110q16-48 0-70M403 110q10-37-4-63" stroke="#998064" stroke-width="7" fill="none" stroke-linecap="round"/>
    <g stroke="#9d71b2" stroke-width="2.5" stroke-dasharray="5 5" marker-end="url(#skin-arrow)">
    <path d="M91 17V153"/><path d="M167 17V153"/><path d="M244 17V153"/><path d="M319 17V153"/><path d="M390 17V153"/></g>
    <g fill="#b398d0" stroke="#80619b"><ellipse cx="91" cy="170" rx="15" ry="17"/><ellipse cx="167" cy="170" rx="15" ry="17"/><ellipse cx="244" cy="170" rx="15" ry="17"/><ellipse cx="319" cy="170" rx="15" ry="17"/><ellipse cx="390" cy="170" rx="15" ry="17"/></g>
    <path d="M44 238Q90 219 138 239T237 239T342 239T435 238" stroke="#c67572" stroke-width="7" fill="none" stroke-linecap="round"/>
    <g stroke="#73867a" stroke-width="1.5"><path d="M423 38h45"/><path d="M425 119h43"/><path d="M417 170h51"/><path d="M438 237h30"/></g>
    <text x="475" y="42">体毛</text><text x="475" y="123">表皮</text><text x="475" y="174" font-weight="bold">魔素吸収細胞</text><text x="475" y="240">血管・体内循環</text><text x="35" y="15" fill="#9164aa" font-weight="bold">特定帯域の魔素</text></svg>"""
    return graphic("魔素吸収器官の構想",svg,"生体構造は暫定案。特定周波数の魔素を吸収して生体利用可能なエネルギーへ変換する。感覚器官は別に存在する案。")

def timeline_figure() -> str:
    return """<figure><div class="figure-pretitle">文明発展の概略</div><div class="figure-content"><div class="timeline">
    <div><strong>先史・農耕</strong><small>定住・栽培・道具</small></div>
    <div><strong>都市国家</strong><small>文字・税・交易</small></div>
    <div><strong>王権・貴族</strong><small>資源・権利・法</small></div>
    <div><strong>科学・産業化</strong><small>魔素技術・教育・交通</small></div>
    <div><strong>現代文明</strong><small>立憲・連邦・情報社会</small></div>
    </div></div><figcaption>年代や各国の歴史は未確定。文明発展を一本道とせず、地域ごとの異なる歴史を想定する。</figcaption></figure>"""

def map_figure(uri: str) -> str:
    return f"""<figure><div class="figure-pretitle">WORLD ATLAS / 01 — 概念地図</div><img src="{uri}" alt="ラウナの概念地図。北西の主大陸の西岸にN1、州の拡大図には森林州F、山岳州M、地下州C、水域州W。紫は相対的な魔素強度。"><div class="map-controls"><span>紫：魔素の強い地域 ／ 実線：国境 ／ 破線：州境</span><button type="button" data-open-map>地図を拡大</button></div><div class="state-key"><div><b>F</b>森林州</div><div><b>M</b>山岳州</div><div><b>C</b>地下州</div><div><b>W</b>水域州</div></div><figcaption><b>地図 v0.1（暫定）</b>　N1〜N6は主要国の識別記号であり、海陸比・投影・地理座標・プレート境界・国名は未確定。</figcaption></figure>"""

def file_link(path: Path, label: str, description: str, mime=None) -> str:
    return f'<a class="filecard" href="{data_uri(path,mime)}" download="{E(path.name)}"><strong>{E(label)} ↓</strong><small>{E(description)}</small></a>'

def build() -> None:
    if not shutil.which("pandoc"): raise SystemExit("pandoc is required to regenerate the reading edition.")
    for folder in ("daily-life", "transport"):
        source = ROOT / folder / "README.md"
        title = source.read_text(encoding="utf-8").splitlines()[0].removeprefix("# ")
        body = convert(source.read_text(encoding="utf-8"), folder)
        page = f'''<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title><link rel="stylesheet" href="../site/style.css">
<main class="main"><nav><a href="../index.html">ラウナ設定資料集</a> ／ <a href="README.md">編集原本</a></nav>
{body}</main></html>'''
        (source.parent / "index.html").write_text(page, encoding="utf-8")
    w_intro,w_ch=chapters(WORLD);s_intro,s_ch=chapters(SCIENCE)
    hero=data_uri(ROOT/"assets/forest-state.webp")
    room=data_uri(ROOT/"assets/student-room.webp")
    atlas=data_uri(ROOT/"assets/atlas-display.webp")
    # A separate full-resolution map for dialog zoom would duplicate bytes;
    # the same display-quality image is used, with the original PNG in assets.
    world_extras={
      2: graphic("二重衛星系 — 数値実験の軌道範囲",orbit_svg(),"公転面を上から見た距離の範囲。衛星の位置は例示で、天体の大きさは読みやすさのため誇張。1万年・30分刻みの結果。"),
      3: map_figure(atlas),
      4: magic_figure(),
      5: skin_figure(),
      6: timeline_figure(),
      11: image_figure(room,"巨木の森を望む学生寮の個室、机とベッドと本棚","寮生活の構想画","自立生活を学ぶ教育施設の個室イメージ。建物・家具・種族の外見は未確定。"),
    }
    science_extras={
      "C":graphic("10万年にわたる衛星距離の推移",plot_svg(),"保存された1000年区間ごとの極値を帯として描画。基準ケース・2時間刻み。離散サンプルの範囲であり、30分刻みの1万年結果より精密ではない。"),
      "E":graphic("合成潮汐成分の観測範囲",tide_svg(),"地球の月単体の平均距離での値を1とした軌道面内成分。海面の高さや全潮汐力を表すものではない。"),
    }
    nav_world=[];nav_science=[];sections=[]
    for k,(title,body) in enumerate(w_ch):
        ident=f"world-{k:02d}"
        short=re.sub(r"^\d+\.\s*","",title)
        nav_world.append(f'<a href="#{ident}">{k:02d}　{E(short)}</a>')
        sections.append(f'<section class="chapter" id="{ident}" data-title="{E(title)}"><div class="chapter-tag">WORLD / {k:02d}</div><h2>{E(title)}</h2>{world_extras.get(k,"")}{convert(body,ident)}</section>')
    s_sections=[]
    for title,body in s_ch:
        tag=title.split(".")[0];ident=f"science-{tag.lower()}"
        short=re.sub(r"^[A-Z]\.\s*","",title)
        nav_science.append(f'<a href="#{ident}">{E(tag)}　{E(short)}</a>')
        s_sections.append(f'<section class="chapter science" id="{ident}" data-title="{E(title)}"><div class="chapter-tag">EVIDENCE / {E(tag)}</div><h2>{E(title)}</h2>{science_extras.get(tag,"")}{convert(body,ident)}</section>')
    file_entries=[
      (WORLD,"世界設定・Markdown","UTF-8 / 編集用原本","text/markdown"),
      (SCIENCE,"科学検証・Markdown","UTF-8 / 数式・条件・出典","text/markdown"),
      (ROOT/"planet_parameters.json","惑星パラメータ","JSON / 定量設定","application/json"),
      (ROOT/"sim/results/summary.csv","計算結果一覧","CSV / 10ケースの集計","text/csv"),
      (ROOT/"sim/src/twomoons.cpp","軌道計算ソース","C++17 / 実験の原コード","text/plain"),
      (ROOT/"sim/src/twomoons-spin.cpp","自転・潮汐計算ソース","C++17 / 実験の原コード","text/plain"),
      (ROOT/"sim/reproduce.sh","再実行スクリプト","Bash / 10ケースの再現","text/plain"),
      (ROOT/"sim/summarize.py","ログ集計スクリプト","Python 3 / CSV生成","text/plain"),
    ]
    downloads=''.join(file_link(*item) for item in file_entries)
    logs=''.join(file_link(p,p.stem+".txt","保存された実行時の出力ログ","text/plain") for p in sorted((ROOT/"sim/results").glob("*.txt")))
    page=(ROOT/"site/template.html").read_text(encoding="utf-8")
    planet=PARAMS["planet"]
    grav=planet["gm_km3_s2"]/(planet["mean_radius_km"]**2)*1000
    replacements={
      "@@STAT_MOONS@@":str(len(PARAMS["moons"])),
      "@@STAT_DAY@@":f'{planet["solar_day_seconds"]/3600:g}',
      "@@STAT_YEAR@@":f'{planet["orbital_year_days_world_approx"]:g}',
      "@@STAT_GRAV@@":f'{grav:.1f}',
      "@@STAT_TILT@@":f'{planet["obliquity_deg_initial"]:g}',
      "@@STAT_STATES@@":str(len(PARAMS["society"]["states_map_ids"])),
      "@@CSS@@":(ROOT/"site/style.css").read_text(),
      "@@JS@@":(ROOT/"site/app.js").read_text(),
      "@@HERO@@":hero,"@@ATLAS@@":atlas,
      "@@NAV_WORLD@@":"".join(nav_world),"@@NAV_SCIENCE@@":"".join(nav_science),
      "@@WORLD_INTRO@@":convert(w_intro,"world-intro"),
      "@@SCIENCE_INTRO@@":convert(s_intro,"science-intro"),
      "@@WORLD_CHAPTERS@@":"".join(sections),"@@SCIENCE_CHAPTERS@@":"".join(s_sections),
      "@@DATA_DOWNLOADS@@":downloads,"@@LOG_DOWNLOADS@@":logs,
    }
    for key,value in replacements.items():
        if key not in page: raise ValueError(f"Missing template placeholder: {key}")
        page=page.replace(key,value)
    assert not re.search(r"@@[A-Z_]+@@",page)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(page,encoding="utf-8")
    print(f"{OUT}: {OUT.stat().st_size:,} bytes; {len(w_ch)} world chapters, {len(s_ch)} science chapters")

if __name__=="__main__": build()
