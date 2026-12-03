# リル文字 — Lil Ancient v0.2.0 / Lil Standard v0.3.0（暫定）

爪で粘土に描いた弧や鉤の発達をルーツとする文字体系。現代書体は繰り返し書きやすい円弧・直線に整理する。初期字形試案 v0.1 を古代書体、整形した v0.2 を現代標準書体とする。両方の19音素文字を、共通の文字コードと整えた字間でフォント化した。数字も初期案を古代書体、改良案を現代標準書体に割り当てる。十進数字0〜9の10字を追加し、基本29字とする。古代書体は音素文字が成立した後の古い書体の再現案であり、最初の絵文字・所有記号そのものではない。字形・字間・文字コード割当は変更可能な試作段階。

- [文字見本・入力変換ページ](index.html)
- [現代標準見本PNG](specimen.png) / [古代見本PNG](specimen-ancient.png)：実際のTTFによる描画
- [TTF (Lil Standard Regular)](LilStandard-Regular.ttf)：デスクトップ向け
- [標準 WOFF2](LilStandard-Regular.woff2)：Web向け
- [古代 TTF](LilAncient-Regular.ttf) / [古代 WOFF2](LilAncient-Regular.woff2)
- [glyphs.json](glyphs.json)：音素、文字コード、両書体のSVG中心線の編集原本

## 文字コード

19の音素に私用領域（PUA）U+E000〜U+E012、数字0〜9に U+E013〜U+E01C を暫定割当。以前の19文字の割当は変更しない。両書体で数字の送り幅は共通の等幅とする。正式なUnicodeへの独自文字登録ではない。大文字・小文字は区別しない。フォント間で割当を共有し、同じテキストを別書体で表現できるようにする。変換は翻訳ではなく、ラテン文字転写とリル字形を結びつけるためのもの。

TTFにはラテン転写の19字と大文字別名、およびASCII数字0〜9の別名を追加している。一般的なテキストエディタでフォントを選ぶと、ラテン文字のままリル文字の字形を試すことができる。正規のプロジェクトデータは転写または暫定PUAとし、一般のラテン文字がリル文字そのものになったという意味ではない。Webではフォントの適用をPUA範囲に限定する。

スペースを含む。数字は暫定字形。句読点・数学記号の字形・書字方向の正式決定は今後行う。現在の見本は左から右への横書き。未割当の記号はWebでは通常フォントの表示に任せる。

## 再生成

Python 3.9+、Inkscape CLI、fontToolsのWOFF2対応（Brotli）が必要。例：`python3 -m pip install "fonttools[woff]"`。リポジトリルートから以下を実行。

```bash
python3 worldbuilding/language/script/build_font.py
python3 worldbuilding/language/script/build_font.py --check
python3 worldbuilding/language/script/build_preview.py
python3 worldbuilding/language/script/build_preview.py --check
python3 worldbuilding/language/build_dictionary.py
```

Pillowを追加すると `python3 worldbuilding/language/script/test_render.py` で12・16・24・48ピクセルの描画結果の重複の有無と数字の等幅を検査できる。人が実際に読み分けやすいかは別途検討する。PNG見本を再生成する場合は、`python3 worldbuilding/language/script/build_preview.py --specimen --label-font /path/to/DejaVuSans.ttf` を実行。Inkscapeによる輪郭化とfontToolsによる二次曲線化を使用する。依存ソフトのバージョンによって生成バイト列は変化し得る。字形はglyphs.jsonを変更して生成し、TTF・WOFF2を手作業で編集しない。

## 今後

Lil Handwriting（手書き書体）は、標準書体を崩しただけのものとせず、現代の日常的な運筆・筆順・連続性を基に個別の字形を設計する。古代書体・現代標準書体の連続性や類似文字の識別性も必要に応じて検討する。同じ29字のコードを共有する。
