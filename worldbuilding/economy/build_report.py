#!/usr/bin/env python3
"""Rebuild the population and economy design brief, derive totals, verify consistency."""
import argparse
import json
import subprocess
from decimal import Decimal
from pathlib import Path

root = Path(__file__).resolve().parent
p = json.loads((root / "parameters.json").read_text(encoding="utf-8"))
gov = json.loads((root.parent / "history/governance.json").read_text(encoding="utf-8"))
pop, currency, econ = p["population"], p["currency"], p["economy"]
n = pop["lil_provisional"]
area = pop["lil_area_km2_provisional"]
states = pop["state_population"]
assert sum(x["population"] for x in states) == n
assert p["reference_year_common_era"] == gov["reference_year_common_era"]
assert 0 < n < pop["planet_provisional"] and area > 0
assert all(0 < x["min"] <= x["max"] for x in p["prices_bemi"])
density = n / area
gdp = n * econ["gdp_per_capita_bemi_year_provisional"]
lower = gov["legislature"]["lower_house"]["seats_provisional"]
upper = gov["legislature"]["upper_house"]["seats_per_state_provisional"]
allocations = [Decimal(x["population"]) * lower / n for x in states]
# All shares in the present baseline are integers; a general electoral
# apportionment method is deliberately not specified.
assert all(s == int(s) for s in allocations) and sum(allocations) == lower
assert len(states) * upper == gov["legislature"]["upper_house"]["total_seats_provisional"]
assert 0 < econ["example_take_home_monthly_wage_bemi"] <= econ["example_gross_monthly_wage_bemi"]
def tbl(headers, rows):
    return "\n".join(["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"] + ["| " + " | ".join(map(str,r)) + " |" for r in rows])
rows = [(s["name_ja"]+"州",f'{s["population"]/10000:g}万人',f'{100*s["population"]/n:.1f}%',int(a),upper,s["historical_industries_ja"]) for s,a in zip(states,allocations)]
md=f"""# ラウナ — 人口・経済・通貨・物価

共暦{p["reference_year_common_era"]}年の設計基準。[閲覧版](index.html) ／ [設定データ](parameters.json) ／ [政治制度](../history/governance.html)

人口・面積・所得・物価は生活設定を整合させるための暫定基準で、人口史・経済の数値シミュレーション結果や現実の価格統計ではない。

## 1. 人口と国家規模

| 指標 | 設計値 |
|---|---:|
| ラウナ総人口 | 約{pop["planet_provisional"]/100000000:g}億人 |
| リル連邦の人口 | {n/10000:,.0f}万人 |
| リル国土面積 | {area/10000:g}万 km² |
| リル人口密度 | {density:.1f}人/km² |

国土面積は概念地図から計測したものではない。森林等の保全や地域の歴史的分布を重視し、比較的低い人口密度を設定する。世界人口・国土面積・人口構成は今後詳細地図と人口史で再調整できる。全国家に六形態系統が存在する必要はない。

{tbl(["州","人口","比率","国民院議席案","州代表院議席案","歴史的な産業"],rows)}

州別人口の合計はリル人口に一致する。国民院の定数120を人口比で割り振った例は54・20・16・30議席、州代表院は各州6の計24。ただし端数処理や実際の選挙制度は未決。産業は地域の歴史的傾向であり、形態系統や州で職業・産業を固定しない。

## 2. 経済体制

市場経済を基礎に、教育・医療・社会保障を公共制度が支える混合経済。企業間競争、雇用、所得格差、税金、失業等が存在する。株式会社、証券市場、保険会社、中央銀行と民間銀行、預金・融資・信用創造の仕組みを想定する。所得税・法人税・消費税相当の税、公的医療保険・年金・失業保険、子育て・教育支援、エラ資源利用の税や利用料を設ける。公益性の高いエラ供給網、上下水道等は公的規制を受ける。

## 3. 通貨

正式単位案は**ベミ（Bemi）**。リル語辞書の一般語 `bemi`（通貨・お金）に由来する。通貨名と一般語は文脈で区別する。

| 項目 | 設計案 |
|---|---|
| 通貨単位 | 1ベミ |
| 補助単位 | 0.01ベミ（名称未定） |
| 硬貨 | {"、".join(currency["coins_bemi"])} ベミ |
| 紙幣 | {"、".join(currency["notes_bemi"])} ベミ |
| 発行・金融政策 | リル中央銀行 |
| 制度 | 信用貨幣。エラで価値を裏付けない |
| 決済手段 | 現金、口座振替、電子決済 |

会話や価格を設計するとき、1ベミを日本円100円程度の購買力のイメージとして扱う。ただし実在の為替レートではない。最小硬貨は0.1ベミなので、0.01ベミ単位の価格は帳簿・電子決済で扱う。現金は合計支払い額を最寄りの0.1ベミに丸める補足案とし、丸めの法的細目は未決。貨幣の正式な図案・肖像・文字は未決。

## 4. 日常の価格

{tbl(["商品・サービス","価格（ベミ）"], [(x["item_ja"],str(x["min"])+"〜"+str(x["max"])) for x in p["prices_bemi"]])}

例：月30ベミのお小遣いから12ベミの本と2ベミのお菓子を買うと、残り16ベミ。価格とお小遣いは地域、品質、家庭、時期で異なる。給食費は実費と公的補助による負担額を区別して今後設計する。

## 5. 所得と経済規模

| 指標 | 設計値 |
|---|---:|
| 一人当たり年間GDP | {econ["gdp_per_capita_bemi_year_provisional"]:,}ベミ |
| リル年間GDP（人口×一人当たりGDP） | {gdp/100000000:,.0f}億ベミ |
| 常勤職の月給の例（額面） | {econ["example_gross_monthly_wage_bemi"]:,}ベミ |
| 同（控除後） | {econ["example_take_home_monthly_wage_bemi"]:,}ベミ |

月給例は平均や中央値の確定値ではない。税率・社会保険料率や所得分布は未決。住民の体格や食性が地球人と異なるため、食料・衣料・住宅等の消費量と価格を単純に地球から換算しない。

## 6. 更新方法

```bash
python3 worldbuilding/economy/build_report.py
python3 worldbuilding/economy/build_report.py --check
```

原本は `parameters.json` と本生成スクリプト。人口合計、議席配分案、GDPと一人当たりGDPの整合性を検証する。人口動態・国別産業構造・金融政策・税率・物価変動の詳細は今後必要に応じて追加する。
"""
article = subprocess.run(["pandoc","-f","gfm","-t","html5"],input=md,text=True,encoding="utf-8",capture_output=True,check=True).stdout
css = """*{box-sizing:border-box}body{margin:0;background:#f6f7f1;color:#183a35;font:16px/1.8 system-ui,sans-serif}header{padding:2rem max(5vw,1rem);background:#244a43;color:white}header h1{font-size:clamp(2rem,5vw,3.4rem);margin:.2rem 0}header a{color:#d5ece1}main{max-width:1100px;margin:auto;padding:1rem}article,section{background:white;border:1px solid #d4ded5;border-radius:12px;padding:1.25rem;margin:1rem 0}article>h1{display:none}h2{border-bottom:1px solid #d4ded5;padding-bottom:.3rem}a{color:#20786b}table{display:block;overflow:auto;border-collapse:collapse;width:100%}th,td{padding:.55rem;text-align:left;border-bottom:1px solid #d4ded5;vertical-align:top}th{background:#e6eee6}pre{overflow:auto;padding:.7rem;background:#edf1e9}.barrow{display:grid;grid-template-columns:5.5rem 1fr 5rem;align-items:center;gap:.7rem;margin:.6rem 0}.track{background:#e2ebe2;height:15px;border-radius:4px;overflow:hidden}.bar{height:100%;background:#618773}.note{font-size:.9rem;color:#547069}@media print{header{background:white;color:#183a35}header a{color:#183a35}article,section{border:0}table{display:table}}"""
bars = "".join(f'<div class="barrow"><b>{s["name_ja"]}</b><div class="track"><div class="bar" style="width:{s["population"]/n*100:.2f}%"></div></div><strong>{s["population"]/10000:g}万人</strong></div>' for s in states)
html=f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RAUNA | 人口・経済・通貨・物価</title><style>{css}</style></head><body><header><small>RAUNA / ECONOMY OF LIL</small><h1>人口・経済・通貨・物価</h1><p>共暦{p["reference_year_common_era"]}年の生活設計</p><a href="../index.html">← 設定資料集</a>　<a href="README.md">設定概要</a>　<a href="parameters.json">設定データ</a></header><main><section><h2>リルの州別人口</h2>{bars}<p class="note">設計上の人口構成。帯は連邦人口に占める割合。</p></section><article>{article}</article></main></body></html>\n"""
parser=argparse.ArgumentParser()
parser.add_argument("--check",action="store_true")
args=parser.parse_args()
for filename, output in (("README.md",md),("index.html",html)):
    path=root/filename
    if args.check:
        assert path.read_text(encoding="utf-8")==output, filename
    else:
        path.write_text(output,encoding="utf-8")
print(f"Population {n:,}; density {density:.3f}; GDP {gdp:,}; lower house {list(map(int, allocations))}; verified.")
