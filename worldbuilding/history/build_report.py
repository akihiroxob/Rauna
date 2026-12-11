#!/usr/bin/env python3
"""Render and validate the Rauna school-history outline from history.json."""
import argparse
import json
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent
data = json.loads((root / "history.json").read_text(encoding="utf-8"))
events = data["events"]
monarchs = data["monarchs"]
current = data["current_monarch"]
federation = data["federation"]
calendar_origin = "\n\n".join(data["calendar"]["origin_details_ja"])
year = data["reference_year_common_era"]
assert all(e["start_year"] <= e["end_year"] <= year and e["start_year"] != 0 and e["end_year"] != 0 for e in events)
assert all(a["start_year"] <= b["start_year"] for a, b in zip(events, events[1:]))
assert sum(e["start_year"] == 1 for e in events) == 1
assert [m["number"] for m in monarchs] == list(range(1, len(monarchs) + 1))
assert len({m["name"] for m in monarchs}) == len(monarchs)
assert monarchs[0]["start_year"] == federation["established_year"] == federation["constitution_year"]
assert all(a["start_year"] < a["end_year"] == b["start_year"] for a, b in zip(monarchs, monarchs[1:]))
assert monarchs[-1]["number"] == current["number"] and monarchs[-1]["end_year"] is None
assert federation["constitution_year"] <= federation["universal_suffrage_year"] <= year
assert current["birth_year"] < monarchs[-1]["start_year"] <= year
assert all(set(m["name"].lower()) <= set("aiuoepbtdkgmnshrlyw") for m in monarchs)
age = year - current["birth_year"]
reign = year - monarchs[-1]["start_year"]
assert age > reign >= 0
def year_text(n):
    return f"共暦前{-n}年" if n < 0 else "共暦元年" if n == 1 else f"共暦{n}年"
def event_date(e):
    a, b = e["start_year"], e["end_year"]
    return (year_text(a) if a == b else year_text(a) + "〜" + year_text(b)) + ("頃" if e["approximate"] else "")
def table(headers, rows):
    return "\n".join(["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])
md = f"""# ラウナ史 — 歴史の大年表

**共暦{year}年版（世界設定・作業版）**

[閲覧版](index.html) ／ [年表・王家データ](history.json) ／ [現代の政治制度](governance.md) ／ [設定資料集](../README.md)

ラウナの学校で学ぶ歴史の概説を想定し、農耕の始まりから現代までの大きな流れと、主舞台であるリルの歴史をまとめた。実在世界の歴史ではない。年代・出来事・人名は既存の設計案を集約した作業上の設定で、詳細確定前は修正可能。共暦{year}年を現在の基準年として使用する。共暦に0年は置かない。「頃」は概略の年代である。

## 1. 歴史の大年表

{table(["年代", "時代", "範囲", "出来事", "概要"], [(event_date(e),e["era_ja"],e["scope_ja"],e["title_ja"],e["summary_ja"]) for e in events])}

各地の文明発展は同時・均一ではない。共暦元年は国際的な紀年法の成立であり、リル連邦の建国とは異なる。農耕・文字・産業化などの年次はラウナの設定上の目安。資源・通商を巡る対立（2160〜2172年頃）と協定（2172年頃）は、連邦成立の理由を補う新規暫定案であり、戦争の固有名詞や詳細な勝敗は設定していない。

### メルザ紀年協定

{calendar_origin}

[メルザの河口と潮](../geography/index.html#メルザの河口と潮)・[港の潮汐暦](../calendar/index.html#港の潮汐暦)

## 2. リルはどのように成立したか

{table(["現在の州", "連邦成立以前", "歴史的な特色"], [(r["name_ja"]+"州", r["former_polity_ja"],r["feature_ja"]) for r in data["regions"]])}

森林・山岳・地下都市・川沿いの地域は、資源・技術・物流の相互依存関係を築いた。一方、土地やエラ資源の支配は政治的な対立を生んだ。共同協議と市民の改革運動を経て、共暦{federation["established_year"]}年に連邦が成立。セラナの王室を連邦の象徴として引き継ぎ、四州の自治・共通法・議会による統治を憲法で保障した。共暦{federation["universal_suffrage_year"]}年に普通選挙を実現した。

現代の州は特定の形態系統だけの居住区ではない。各地域の特色は歴史的傾向であり、産業や職業を独占する制度ではない。エラはエネルギー資源、通貨は信用貨幣であり、混同しない。国の発展はエラだけでなく農業、労働、交易、研究、政治制度にも依存する。

## 3. リル連邦の歴代君主

{table(["代", "君主", "在位（共暦）", "在位中の主な歴史"], [(m["number"],m["name_ja"]+"（"+m["name"]+"）",str(m["start_year"])+"〜"+(str(m["end_year"]) if m["end_year"] is not None else "現在"),m["era_event_ja"]) for m in monarchs])}

この一覧は共暦{federation["established_year"]}年以降の**連邦の君主**を対象とし、セラナ王国時代の全君主を含まない。在位終了年と次の即位年は同じ移行年を記載し、日付と世代関係は未決。憲法制定後の政策は議会・政府・市民などが主体となって実施しており、在位中の出来事を君主個人の政治的功績とみなさない。

## 4. 現在の国王

- **{monarchs[-1]["name_ja"]}（{monarchs[-1]["name"]}）**：リル連邦第{current["number"]}代国王。
- 生年：共暦{current["birth_year"]}年。基準年との差は{age}年（誕生日未設定のため満年齢の日付は未確定）。
- 即位：共暦{monarchs[-1]["start_year"]}年。基準年との差は{reign}年。
- 外見：{current["appearance_ja"]}、身長{current["height_cm"]}cm、{current["fur_ja"]}。
- 趣味：{"、".join(current["hobbies_ja"])}。
- 家族：{current["family_ja"]}。個々の名前・生年は未決。
- 公務：{current["duties_ja"]}。
- 王位継承：{federation["succession_ja"]}

初代連邦国王はキツネ系に近い外見、現国王はネコ系に近い外見とする設計案。ラウナの六つの主要な形態系統は同一種で、系統間の婚姻と生殖が可能。王位継承権は形態系統によって変わらない。

## 5. 覚えておきたい年

- **共暦元年**：メルザ紀年協定の成立。
- **共暦{federation["established_year"]}年**：リル連邦の成立・連邦憲法制定。
- **共暦{federation["universal_suffrage_year"]}年**：リルの普通選挙の実現。
- **共暦{monarchs[-1]["start_year"]}年**：現国王{monarchs[-1]["name_ja"]}の即位。
- **共暦{year}年**：現在（作業基準年）。

## 6. 未決事項

""" + "\n".join("- " + q for q in data["open_questions_ja"]) + """

## 更新方法

年表・君主一覧の編集原本は `history.json`。本書と閲覧版は次のコマンドで再生成する。

```bash
python3 worldbuilding/history/build_report.py
python3 worldbuilding/history/build_report.py --check
```

関連資料：[暦](../calendar/README.md)、[地理](../geography/README.md)、[知的種族](../species/README.md)、[エラ物理学](../ela/README.md)。

"""
article = subprocess.run(["pandoc", "-f", "gfm", "-t", "html5"], input=md, text=True, encoding="utf-8", capture_output=True, check=True).stdout
html = f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RAUNA | 歴史の大年表</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f6f7f1;color:#183a35;font:16px/1.8 system-ui,sans-serif}}header{{padding:2.4rem max(5vw,1rem);background:#244a43;color:white}}header h1{{font-size:clamp(2rem,5vw,3.4rem);margin:.2rem 0}}header a{{color:#d5ece1}}main{{max-width:1140px;margin:auto;padding:1.2rem}}article{{background:white;border:1px solid #d4ded5;border-radius:12px;padding:clamp(.8rem,3vw,2rem)}}article>h1{{display:none}}h2{{border-bottom:1px solid #d4ded5;padding-bottom:.3rem}}a{{color:#20786b}}table{{display:block;overflow:auto;border-collapse:collapse;width:100%;margin:1rem 0}}th,td{{padding:.65rem;vertical-align:top;border-bottom:1px solid #d4ded5;text-align:left}}th{{background:#e6eee6}}td:first-child{{min-width:100px;font-weight:650}}td:nth-child(4){{min-width:125px}}table:first-of-type td:last-child{{min-width:220px}}tr:nth-child(even){{background:#f6f8f3}}.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:.8rem;margin:1rem 0}}.stat{{padding:1rem;border:1px solid #d4ded5;border-radius:10px;background:white}}.stat strong{{display:block;font-size:1.6rem;color:#376457}}.stat small{{color:#547069}}pre{{overflow:auto;background:#e7eee7;padding:.8rem}}@media print{{header{{color:#183a35;background:white}}header a{{color:#183a35}}article{{border:0;padding:0}}table{{display:table;font-size:10pt}}td,th{{min-width:0!important;padding:.35rem}}tr{{break-inside:avoid}}}}
</style></head><body><header><small>RAUNA / HISTORY OF LIL</small><h1>歴史の大年表</h1><p>農耕の始まりから、共暦{year}年の現代へ</p><a href="../index.html">← 設定資料集</a>　<a href="README.md">年表（Markdown）</a>　<a href="history.json">設定データ</a>　<a href="governance.html">政治制度・法律</a></header><main><div class="stats"><div class="stat"><small>連邦成立</small><strong>共暦{federation["established_year"]}年</strong></div><div class="stat"><small>普通選挙</small><strong>共暦{federation["universal_suffrage_year"]}年</strong></div><div class="stat"><small>現国王</small><strong>{monarchs[-1]["name_ja"]}</strong>第{current["number"]}代</div></div><article>{article}</article></main></body></html>\n'''
gov = json.loads((root / "governance.json").read_text(encoding="utf-8"))
assert gov["reference_year_common_era"] == year
assert gov["constitution_year"] == federation["constitution_year"]
assert gov["universal_suffrage_year"] == federation["universal_suffrage_year"]
assert gov["head_of_state"]["name"] == monarchs[-1]["name"]
upper = gov["legislature"]["upper_house"]
assert upper["state_count"] == len(data["regions"])
assert upper["seats_per_state_provisional"] * upper["state_count"] == upper["total_seats_provisional"]
gov_article = subprocess.run(["pandoc", "-f", "gfm", "-t", "html5"], input=(root / "governance.md").read_text(encoding="utf-8"), text=True, encoding="utf-8", capture_output=True, check=True).stdout
css = html.split("<style>", 1)[1].split("</style>", 1)[0]
gov_html = f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RAUNA | 政治制度・法律・行政</title><style>{css}</style></head><body><header><small>RAUNA / GOVERNANCE OF LIL</small><h1>政治制度・法律・行政</h1><p>共暦{year}年のリル連邦</p><a href="../index.html">← 設定資料集</a>　<a href="index.html">歴史の大年表</a>　<a href="governance.md">原本</a></header><main><article>{gov_article}</article></main></body></html>\n"""
parser = argparse.ArgumentParser()
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
for filename, output in (("README.md", md), ("index.html", html), ("governance.html", gov_html)):
    p = root / filename
    if args.check:
        assert p.read_text(encoding="utf-8") == output, filename
    else:
        p.write_text(output, encoding="utf-8")
print(f"Validated {len(events)} timeline entries and {len(monarchs)} consecutive federal reigns; current king: {age} years by year difference, {reign} years since accession.")
