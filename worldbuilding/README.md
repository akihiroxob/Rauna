# RAUNA — 惑星ラウナ 設定資料 v0.1

2026-12-02。継続的な設定設計の基準点。

## 内容

| ファイル | 役割 |
|---|---|
| [Rauna_世界設定_v0.1.md](Rauna_世界設定_v0.1.md) | 設定の本体。合意・暫定・未決を区別 |
| [Rauna_科学検証_v0.1.md](Rauna_科学検証_v0.1.md) | 数値実験の条件、結果、式、根拠、出典、限界 |
| [planet_parameters.json](planet_parameters.json) | 惑星と衛星の機械可読パラメータ |
| [language/README.md](language/README.md) | リル語の言語仕様・辞書（v0.1に対する追補） |
| [language/index.html](language/index.html) | リル語辞書・検索閲覧版 |
| [ela/README.md](ela/README.md) | エラ物理学の定量設定・前提・根拠（v0.1に対する追補） |
| [ela/index.html](ela/index.html) | エラ物理学の閲覧版・計算結果・グラフ |
| [calendar/README.md](calendar/README.md) | 天文・暦と週制度（v0.1に対する追補） |
| [calendar/index.html](calendar/index.html) | 天文・暦の閲覧版と月齢モデル |
| [geography/README.md](geography/README.md) | 地理・気候・エラ分布の設計案と根拠 |
| [geography/index.html](geography/index.html) | 世界地図・国際交通網・リル連邦の都市と交通網・昼長・地域エラ流束 |
| [species/README.md](species/README.md) | 知的種族の六系統・共通祖先・身体設計 |
| [species/index.html](species/index.html) | 知的種族の閲覧版と身長の目安 |
| [history/README.md](history/README.md) | 歴史の大年表・連邦成立・歴代君主（作業版） |
| [history/index.html](history/index.html) | 歴史の閲覧版 |
| [history/governance.md](history/governance.md) | 政治制度・法律・行政 |
| [history/governance.html](history/governance.html) | 政治制度の閲覧版 |
| [economy/README.md](economy/README.md) | 人口・通貨・所得・物価の基準 |
| [economy/index.html](economy/index.html) | 経済の閲覧版 |
| [ミルナとノラセラの暮らし](daily-life/README.md) | 人物、家庭、学校、コンパクトでの交流 |
| [ノラセラの一年](daily-life/norasera-year.md) | 季節ごとの家族、学校、市場、交通と年渡りの暮らし |
| [ノラセラの家族・学校・街の予定](daily-life/norasera-household-year.md) | 家族の勤務と迎え、友達と会う機会、季節で変わる予定 |
| [ノラセラの立地と地形](daily-life/norasera-terrain.md) | 森・丘・沢・市街の位置関係と、雪や増水の影響 |
| [年渡りと荒天時のノラセラ](daily-life/norasera-services.md) | 3日間の公共サービスと、雪・増水時の運用案 |
| [ノラセラ市街地図](daily-life/norasera-map.html) | 施設の配置案、徒歩経路、フィアの到着経路 |
| [ミルナの家とノラセラ初等学校](daily-life/milna-school.html) | 家と学校の間取り、朝の支度と放課後の動線 |
| [ミルナの一日](daily-life/simulation-player.html) | 日付から学校日・週末・長期休暇を判定する日課の試作 |
| [世界設定の更新方針と作業順](setting-maintenance.md) | 設定の扱い、地図と生活シミュレーションの作業順 |
| [リル連邦の交通とエラ動力](transport/README.md) | 都市間交通、エネルギー供給、車両・船舶・航空機の設計案 |
| [maps/world-atlas-01.png](maps/world-atlas-01.png) | 惑星の概念地図・魔素分布・国家・州 |
| [sim/README.md](sim/README.md) | 再計算するための方法 |
| sim/src/ | 実際に使用したC++ソース2本（変更していない） |
| sim/results/ | 実行時の原ログ10本、集計CSV |
| sim/reproduce.sh | 元の実験を再現するスクリプト（新規出力ディレクトリ） |
| sim/summarize.py | 既存ログを集計するPythonスクリプト |
| SHA256SUMS.txt | この版のファイルのチェックサム |

世界設定はこのディレクトリ内の資料を基準とする。新しい設定を作る前に世界設定書と分野別の追補を読み、同じ項目に後から修正が入っていれば追補を参照する。定量的な設定を変更するときは科学検証記録を確認し、必要に応じて再計算する。

図は概念図、二重衛星の安定性は限定的な数値検証結果であり、架空物理の実在や数十億年の安定は証明していない。

## 閲覧版 HTML

人口・経済・通貨は [economy/index.html](economy/index.html) にまとめました。州別人口、議席の配分案、ベミの単位、日常の価格・所得の設計値を収録します。

歴史の大年表は [history/index.html](history/index.html) で閲覧できます。農耕から共暦2460年の現代、リル連邦の成立、歴代7名の君主と現国王をまとめた作業版です。年表と君主一覧の編集原本は [history/history.json](history/history.json) です。[政治制度・法律・行政](history/governance.html) も追補しています。

知的種族は [species/index.html](species/index.html) で閲覧できます。共通祖先と六つの主要系統（ネコに似た立体森林適応型を含む）の採用、身体設計案と未決事項を記録しました。

地理・気候の設計案は [geography/index.html](geography/index.html) で閲覧できます。元地図を保持し、風・海流・地質・エラ流束の概念レイヤーを追加しました。

天文・暦は [calendar/index.html](calendar/index.html) で閲覧できます。古代5日制・現代7日制を合意事項として記録し、30日均等暦、時・分・秒の単位と月齢計算を収録しています。

エラ物理学は [ela/index.html](ela/index.html) で閲覧できます。直接依存度5〜15％を目標に、全球熱収支・生物の代謝・発電を定量化した作業基準です（詳細は [ela/README.md](ela/README.md)）。

リル語辞書は [language/index.html](language/index.html) で検索できます。世界設定書 v0.1 の言語関連項目に対する、新しい合意・暫定語彙は [language/grammar.md](language/grammar.md) と辞書原本に記録しています。

`index.html` をブラウザで開く。CSS、JavaScript、図、イラストと原本・計算データが1ファイルに埋め込まれており、閲覧にサーバーやネット接続は不要。参考文献の外部リンクを開く場合のみ別途接続が必要。章検索、目次、地図拡大、印刷レイアウトを用意した。

### 再生成

Python 3.9+（Python標準ライブラリのみ）と pandoc が必要。リポジトリのルートから：

```bash
python3 worldbuilding/scripts/build_atlas.py
python3 worldbuilding/daily-life/build_map.py
python3 worldbuilding/daily-life/build_milna_school.py
python3 worldbuilding/daily-life/build_simulation.py
```

閲覧用HTMLは生成物。Markdownを本文の編集原本として扱うこと。惑星パラメータJSONとCSVは概要・検証図のデータに使用する。大幅な章構成変更、検証条件の変更、図の構成変更はビルドスクリプト内の章と図の対応を合わせて更新する。

## Gitでの管理

このディレクトリは開発コードと独立した世界設定資料の管理領域。閲覧版も同じディレクトリ内に収録する。

- Markdown：設定と検証の原本。変更履歴やレビュー対象。
- JSON：定量的な世界設定。
- language/：リル語の仕様、辞書JSON、検索閲覧版HTMLおよび再生成コード。
- ela/：エラ物理学の定量設定、JSON、計算モデル、結果、閲覧版と再生成コード。
- calendar/：天文・暦の追補、週制度、暫定暦法、計算結果と閲覧版。
- geography/：地理・気候・エラ分布の設計案、地図レイヤーと簡易計算。
- species/：知的種族の設定、機械可読台帳、閲覧版と再生成コード。
- history/：歴史年表、連邦・王家の設定データ、MarkdownとHTMLの再生成コード。
- economy/：人口・経済・通貨・物価の設定値と再生成コード。
- maps/ と assets/：原地図および閲覧用イラスト（構想画）。
- sim/src/、sim/results/：原コード・計算済みの一次資料。変更した場合は新たな実験の記録として管理し、元のログを消さない。
- scripts/、site/：HTML生成コード・テンプレート・装飾・操作。
- index.html：GitHub Pages用の生成HTML。原本を更新した際は再生成してコミットする。
- SHA256SUMS.txt：この配布版の内容検証用。編集後は元のハッシュと一致しなくなる。

GitHub Pagesはリポジトリ所有者が設定する。リポジトリルートを公開元にする場合は `worldbuilding/` が閲覧入口になる。開発文書の `docs/` はこの資料集のために使用しない。公開範囲は事前に確認する。

更新例：設定を決めたなら対応するMarkdownの「暫定」を「合意」へ更新し、定量条件を変更したならJSON・科学検証・新しい計算ログも合わせて更新。HTMLは原本から再生成する。

## 追加イラストについて

- assets/forest-state.webp：森林州の景観・居住地の構想画。月の見かけの大きさ、建築物、人物の形などは演出であり、正確な天体・建築モデルではない。
- assets/student-room.webp：寮の個室の構想画。家具・建築の寸法やスタイルは未確定。
- assets/atlas-display.webp：maps/world-atlas-01.png の閲覧用圧縮画像。地図の元PNGも保存。

イラスト2枚は2026-12-02に新規生成した概念画であり、世界設定の決定事項そのものではない。
