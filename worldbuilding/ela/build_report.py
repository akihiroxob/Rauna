#!/usr/bin/env python3
"""Build reproducible tables and standalone readable HTML from results.json + README.md."""
from __future__ import annotations
import argparse
import html
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
p = json.loads((ROOT / "parameters.json").read_text(encoding="utf-8"))
r = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
g, b, t, s, stock = (r[k] for k in ("planet_energy", "biology", "technology", "spectrum", "reservoir"))
h = html.escape
pct = lambda x: f"{100*x:.2f}%"
def table(head, rows):
    return "| " + " | ".join(head) + " |\n|" + "|".join("---" for _ in head) + "|\n" + "\n".join("| " + " | ".join(str(x) for x in row) + " |" for row in rows) + "\n"
def heading(s): return "\n## " + s + "\n\n"
lines = ["# エラ物理学 — 計算結果 v0.1\n\n", "入力: [parameters.json](parameters.json) ／ 全数値: [results.json](results.json) ／ [モデルの仮定](README.md)。以下はモデルから自動生成。丸め前の値はJSONに保存。\n"]
lines += [heading("地域別入射と吸収"), table(["地域","面積","入射 W/m²","自然吸収率","局所吸収 W/m²"], [
    (z["label_ja"],pct(z["area_fraction"]),f'{z["incident_W_m2"]:g}',pct(z["natural_absorbed_fraction"]),f'{z["natural_absorbed_W_m2_local"]:.3f}') for z in r["zones"]])]
lines += [heading("全球エネルギー収支"), table(["項目","面積平均 W/m²","全球 TW"],[
    (label, f"{g[key]:.5f}",f'{g[key]*r["planet_area_m2"]/1e12:.2f}') for label,key in (
        ("隠れたセクターの投入","hidden_input_W_m2"),("生成損失","generation_loss_W_m2"),("深部伝播損失","transmission_loss_W_m2"),("地表入射","surface_incident_W_m2"),("自然吸収","natural_absorbed_W_m2"),("産業追加吸収","industrial_absorbed_W_m2"),("エラのまま逃散","escape_W_m2"),("通常熱増分（損失・吸収の合計）","extra_ordinary_heat_W_m2"))]),
    f'\n総入力の逃散割合 {pct(g["escape_fraction_of_hidden_input"])}。追加深部熱 {g["deep_extra_heat_TW"]:.2f} TW（地球地熱の {pct(g["deep_heat_ratio_to_earth_geothermal"])}）。総通常熱増分は地球吸収日射の {pct(g["heat_fraction_of_solar"])}、実効放射温度差 {g["delta_effective_radiating_temperature_K"]:+.3f} K（地表気温差ではない）。\n']
lines += [heading("生成・深部伝播効率の感度"), table(["各効率","深部追加熱 W/m²","全球 TW","地球地熱比","設計予算内"],[(pct(x["each_efficiency"]),f'{x["deep_extra_heat_W_m2"]:.5f}',f'{x["deep_extra_heat_TW"]:.2f}',pct(x["ratio_to_earth_geothermal"]),"○" if x["within_design_budget"] else "×") for x in r["efficiency_sweep"]]), f'\n両効率が同値なら必要最低値は {pct(g["minimum_equal_efficiency_for_deep_budget"])}。深部熱予算は地質学の実証値ではなく設計制約。\n']
lines += [heading("自然吸収率の感度"),table(["自然吸収率倍率","自然吸収 W/m²","追加産業捕集 W/m²","総追加熱 W/m²","実効放射温度差 K"],[(f'{x["multiplier"]:g}',f'{x["natural_absorbed_W_m2"]:.4f}',f'{x["industrial_absorbed_W_m2"]:.4f}',f'{x["extra_ordinary_heat_W_m2"]:.4f}',f'{x["delta_effective_radiating_temperature_K"]:+.3f}') for x in r["absorption_sweep"]]),f'\n全て吸収された反事実ケースでは通常熱増分 {r["all_absorbed_counterfactual"]["extra_ordinary_heat_W_m2"]:.3f} W/m²、実効放射温度差 {r["all_absorbed_counterfactual"]["delta_effective_radiating_temperature_K"]:+.3f} K。\n']
ref=b["reference"]
lines += [heading("代表生物の代謝"),f'基準の有効代謝需要 {ref["useful_requirement_W"]:g} W。直接エラ利用 {ref["useful_ela_W"]:.4f} W（{pct(ref["direct_ela_share"])}）、食物由来 {ref["food_derived_useful_power_W"]:.4f} W。\n\n', table(["局所流束 W/m²","直接吸収 W","有効エラ W","直接依存度","食物由来の有効 W"],[(f'{x["incident_W_m2"]:g}',f'{x["absorbed_W"]:.3f}',f'{x["useful_ela_W"]:.3f}',pct(x["direct_ela_share"]),f'{x["food_derived_useful_power_W"]:.3f}') for x in b["flux_sweep"]]),f'\n5–15%対応の線形域流束：{b["target_linear_flux_W_m2"][0]:.2f}–{b["target_linear_flux_W_m2"][1]:.2f} W/m²。\n\n', table(["有効代謝需要 W","基準流束での直接依存度"],[(x["useful_requirement_W"],pct(x["direct_ela_share"])) for x in b["requirement_sweep"]]),f'\n生産者の吸収 {b["plant_absorbed_W_m2_temperate"]:.3f} W/m²、粗化学エネルギー生産 {b["plant_gross_chemical_W_m2_temperate"]:.3f} W/m²。\n']
lines += [heading("供給源の寿命例"),f'初期貯蔵相当量 {p["planetary"]["accessible_hidden_energy_initial_J"]:.1e} J、一定出力での初期寿命 {stock["constant_output_initial_lifetime_years"]/1e9:.2f} 十億年。45億年経過を仮定すると消費 {stock["consumed_J_example"]:.3e} J、残量 {stock["remaining_J_example"]:.3e} J、残存寿命 {stock["remaining_lifetime_years_example"]/1e9:.2f} 十億年。\n']
lines += [heading("周波数と物理量"),table(["周波数 Hz","波長 m","量子エネルギー eV"],[(f'{x["frequency_Hz"]:.2e}',f'{x["wavelength_m"]:.3e}',f'{x["quantum_energy_eV"]:.4g}') for x in s["signal_band"]+s["metabolic_band"]+[s["high_energy_threshold"]]]),f'\n上半球等方入射を仮定した基準温帯域エネルギー密度 {s["uniform_upward_hemisphere_energy_density_J_m3_temperate"]:.3e} J/m³。代謝帯を単一代表周波数で近似した粒子数流束 {s["monochromatic_harvest_number_flux_m2_s_temperate"]:.3e} m⁻² s⁻¹（代謝帯の実際の粒子数とは異なる）。\n']
lines += [heading("発電"),f'全球の追加捕集 {t["global_ela_input_TW"]:.3f} TW、電力出力 {t["global_electric_TW"]:.3f} TW。基準温帯の電力密度 {t["temperate_site"]["net_electric_W_m2"]:.2f} W/m²、高流束域 {t["hotspot_site"]["net_electric_W_m2"]:.2f} W/m²。\n\n',table(["電力出力 W","温帯供給面積 m²","高流束域供給面積 m²"],[(f'{x["electric_W"]:,}',f'{x["area_m2"]:,.2f}',f'{y["area_m2"]:,.2f}') for x,y in zip(t["temperate_site"]["catchment_examples"],t["hotspot_site"]["catchment_examples"])]),f'\n高流束域のみに全球の採取を割り当てる例では、供給面積 {t["hotspot_only_catchment_km2_example"]:,.0f} km²（該当地域の {pct(t["hotspot_area_fraction_example"])}）。実際の設置可否は未検証。\n']
md = "".join(lines)
def convert(data):
    return subprocess.run(["pandoc","-f","gfm","-t","html5"],input=data,text=True,encoding="utf-8",capture_output=True,check=True).stdout
readme = (ROOT / "README.md").read_text(encoding="utf-8")
parts = [("入射と熱・逃散",[
    ("深部発熱",g["deep_extra_heat_W_m2"],"#ae6d47"),("自然吸収",g["natural_absorbed_W_m2"],"#709c76"),("産業追加捕集",g["industrial_absorbed_W_m2"],"#b38a47"),("宇宙へ逃散",g["escape_W_m2"],"#7594bf")])]
flow = '<div class="flow">' + "".join(f'<div style="flex:{value};background:{color}" title="{h(label)}: {value:.4f} W/m²"></div>' for label,value,color in parts[0][1]) + '</div><div class="legend">'+"".join(f'<span><i style="background:{color}"></i>{h(label)} {value:.3f} W/m²</span>' for label,value,color in parts[0][1])+'</div>'
cap = p["biology"]["regulated_direct_share_cap"]
chart_rows = "".join(f'<div class="barrow"><span>{x["incident_W_m2"]:g} W/m²</span><div class="track"><div class="bar" style="width:{100*x["direct_ela_share"]/cap:.4f}%"></div></div><strong>{pct(x["direct_ela_share"])}</strong></div>' for x in b["flux_sweep"])
cards = "".join(f'<div class="metric"><small>{label}</small><strong>{value}</strong><span>{note}</span></div>' for label,value,note in [("直接エラ依存度",pct(ref["direct_ela_share"]),"温帯の代表知的種族"),("通常熱の増分",f'{g["extra_ordinary_heat_W_m2"]:.3f} W/m²',"全球平均"),("エラの逃散",pct(g["escape_fraction_of_hidden_input"]),"投入エネルギー比"),("深部追加熱",f'{g["deep_extra_heat_TW"]:.1f} TW',"設計上限内")])
style = """
:root{color-scheme:light;--ink:#19332f;--muted:#5c706b;--line:#d8e2d9;--paper:#f7f8f2;--accent:#247467}*{box-sizing:border-box}body{font:16px/1.8 system-ui,-apple-system,"Hiragino Sans","Yu Gothic",sans-serif;color:var(--ink);background:var(--paper);margin:0}header{padding:3.5rem max(5vw,1.2rem);background:#163e39;color:#f5f4e4}header small{letter-spacing:.15em;color:#cedcbd}header h1{font-size:clamp(2rem,5vw,3.6rem);margin:.5rem 0;line-height:1.18}header p{max-width:44rem}nav{display:flex;flex-wrap:wrap;gap:.7rem 1.6rem}header a{color:#d8eccb}main{max-width:1100px;margin:auto;padding:1.5rem 1.25rem 4rem}h1,h2,h3{line-height:1.35}h2{margin-top:2.3rem;border-bottom:1px solid var(--line);padding-bottom:.5rem}h3{margin-top:1.5rem}a{color:var(--accent);overflow-wrap:anywhere}article,section.panel{background:white;border:1px solid var(--line);border-radius:14px;padding:clamp(1rem,3vw,2rem);margin:1.2rem 0}article h1{font-size:1.6rem}blockquote{border-left:3px solid var(--accent);margin:1rem 0;padding:0 1rem;color:var(--muted)}.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:.7rem}.metric{display:flex;flex-direction:column;background:#e9f0e5;padding:1rem;border-radius:10px}.metric strong{font-size:1.6rem}.metric small,.metric span{color:var(--muted)}.flow{height:27px;display:flex;overflow:hidden;border-radius:6px;gap:2px}.flow div{min-width:2px}.legend{display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;margin-top:.8rem;font-size:.85rem}.legend i{height:10px;width:10px;display:inline-block;margin-right:5px}.barrow{display:grid;grid-template-columns:100px 1fr 65px;gap:10px;align-items:center;font-size:.88rem;margin:.3rem 0}.track{height:11px;background:#e7ebe6;border-radius:3px;overflow:hidden}.bar{height:100%;background:#589b82}.barrow strong{text-align:right;font-variant-numeric:tabular-nums}table{border-collapse:collapse;width:100%;font-size:.9rem;margin:1rem 0;display:block;overflow-x:auto}th,td{padding:.55rem .6rem;border-bottom:1px solid var(--line);white-space:nowrap;text-align:left}th{background:#e9f0e5}td{font-variant-numeric:tabular-nums}pre{padding:1rem;background:#edf2ec;border-radius:8px;overflow:auto}code{overflow-wrap:anywhere}footer{color:var(--muted);font-size:.85rem}details{border-top:1px solid var(--line);padding:.7rem 0}summary{cursor:pointer;font-weight:700}@media print{body{background:white}header{background:white;color:#183b32;padding:1rem}header a,header small{color:#183b32}article,section.panel{border:0;padding:0}.metric{border:1px solid #ddd}nav{display:none}table{display:table}h2{break-after:avoid}}
"""
out = f'<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RAUNA | エラ物理学 v0.1</title><style>{style}</style></head><body><header><small>RAUNA / SCIENCE SUPPLEMENT 01</small><h1>エラ物理学</h1><p>生命と文明を豊かにするが、万能ではない。<br>定量的な作業基準 v0.1 · 2026-12-03</p><nav><a href="../index.html">← 世界設定資料集</a><a href="#overview">概要</a><a href="#principles">物理と生態</a><a href="#computed">計算結果</a><a href="parameters.json">入力 JSON</a><a href="results.json">結果 JSON</a></nav></header><main><section class="panel" id="overview"><h2 style="margin-top:0">設計基準の概要</h2><p>合意済みの依存度目標と、架空物理の暫定パラメータから計算した結果。気候や地質の詳細シミュレーションではない。</p><div class="metrics">{cards}</div><h3>全球のエネルギー収支</h3>{flow}<h3>局所流束と代表知的種族の直接エラ依存度</h3>{chart_rows}<p>通常の代謝帯は恒常性制御により15%で飽和するモデル。高エネルギー帯の安全性は別問題。</p></section><article id="principles">{convert(readme)}</article><article id="computed">{convert(md)}</article><footer>Markdown・JSON を原本とする生成閲覧版。図と表は計算モデルから生成。外部リソース不要。</footer></main></body></html>\n'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    for path, content in [(ROOT/"results.md",md),(ROOT/"index.html",out)]:
        if args.check:
            assert path.read_text(encoding="utf-8")==content, f"{path.name} stale"
        else:
            path.write_text(content,encoding="utf-8")
    print("result tables and HTML verified" if args.check else "wrote results.md and index.html")
if __name__=="__main__":
    main()
