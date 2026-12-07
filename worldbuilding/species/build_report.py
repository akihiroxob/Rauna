#!/usr/bin/env python3
"""Render the six major lineages from their registry and Markdown source."""
import argparse
import json
import subprocess
from html import escape
from pathlib import Path

root = Path(__file__).resolve().parent
data = json.loads((root / "species.json").read_text(encoding="utf-8"))
lineages = data["lineages"]
assert len(lineages) == len({x["id"] for x in lineages}) == 6
article = subprocess.run(
    ["pandoc", "-f", "gfm", "-t", "html5"],
    input=(root / "README.md").read_text(encoding="utf-8"),
    text=True, encoding="utf-8", capture_output=True, check=True,
).stdout
cards = []
for x in lineages:
    lo, hi = x["adult_height_cm"]
    assert 0 < lo <= hi <= 120
    cards.append(f'''<div class="lineage"><small>{escape(x["label_ja"])}</small><h3>{escape(x["analogue_ja"])}</h3><p>{escape(x["ancestral_habitat_ja"])}</p><div class="track" aria-hidden="true"><span style="left:{lo / 120 * 100:.3f}%;width:{(hi - lo) / 120 * 100:.3f}%"></span></div><strong>{lo}–{hi} cm</strong></div>''')
html = '''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RAUNA | 知的種族</title><style>
*{box-sizing:border-box}body{margin:0;background:#f6f7f1;color:#183a35;font:16px/1.8 system-ui,sans-serif}header{background:#244a43;color:white;padding:2rem max(5vw,1rem)}header h1{font-size:clamp(2rem,5vw,3.5rem);margin:.2rem 0}header a{color:#d5ece1}main{max-width:1100px;margin:auto;padding:1.2rem}section,article{background:white;padding:1.2rem;margin:1rem 0;border:1px solid #d4ded5;border-radius:12px}h2{border-bottom:1px solid #d4ded5;padding-bottom:.3rem}a{color:#20786b}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:.8rem}.lineage{border:1px solid #cddbcf;border-radius:8px;padding:1rem;background:#f4f7ed}.lineage h3,.lineage p{margin:.25rem 0}.track{height:9px;background:#dbe5dd;border-radius:6px;position:relative;margin:1rem 0 .2rem}.track span{position:absolute;background:#547e69;height:100%;border-radius:6px}.note{color:#547069;font-size:.9rem}table{display:block;overflow:auto;border-collapse:collapse}th,td{padding:.5rem;border-bottom:1px solid #d4ded5;text-align:left}th{background:#e6eee6}@media print{header{background:white;color:#183a35}header a{color:#183a35}section,article{border:0}.lineage{break-inside:avoid}}
</style></head><body><header><small>RAUNA / SAPIENT LINEAGES</small><h1>知的種族</h1><p>共通祖先から多様な姿へ</p><a href="../index.html">← 設定資料集</a>　<a href="README.md">原本</a>　<a href="species.json">台帳</a></header><main><section><h2>六つの主要系統</h2><p>共通祖先から環境に適応。六系統の分岐順は未決です。</p><div class="grid">''' + "".join(cards) + '''</div><p class="note">帯は成人身長の設計範囲（0–120 cmの共通スケール）。現代の居住域・職業を表すものではありません。</p></section><article>''' + article + '''</article></main></body></html>\n'''
parser = argparse.ArgumentParser()
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
path = root / "index.html"
if args.check:
    assert path.read_text(encoding="utf-8") == html
else:
    path.write_text(html, encoding="utf-8")
print("species reading edition verified" if args.check else "wrote species/index.html")
