# ESP32-S3 で Fox を表示する

対象は Waveshare ESP32-S3-Touch-AMOLED-1.32。ESP-IDF 5.5.6 と espup の環境を有効にし、`cargo`、`ldproxy`、`espflash` が使える状態で、リポジトリのルートから実行する。ESP-IDF に付属する Xtensa GCC が `PATH` で先に見つかるようにする。

```sh
cd firmware
cargo build --locked --release
```

本体を USB で接続し、同じディレクトリから次のコマンドを実行する。`/dev/cu.usbmodem101` は実際のポートに置き換える。

```sh
ESPFLASH_PORT=/dev/cu.usbmodem101 cargo run --locked --release
```

ファームウェアの書き込み後にシリアルモニターが開く。液晶で Fox のアニメーションを確認し、ログの FPS、内部 SRAM と PSRAM の空き容量を記録する。

## タッチ操作

Fox の画面で上端から下へスワイプすると時計、下端から上へスワイプすると設定、左端から右へスワイプするとメッセージが開く。逆向きのスワイプは反対側の端から始めると Fox の画面に戻る。設定の項目をタップすると詳細が開き、左端中央の矢印をタップすると設定に戻る。

シリアルモニターでは初期化時に `Touch initialized`、画面を切り替えたときに `Screen: Settings` などを確認できる。時計や設定、メッセージは固定のプレビューを表示する。

## 実機での確認

2026年12月11日、リリースビルドを USB 経由で実機に書き込み、Fox のアニメーションと色を目視で確認した。起動後のシリアルログでは 11.8〜12.0 fps で、内部 SRAM の空きは 286 KiB、PSRAM の空きは 8,104 KiB だった。

タッチ対応版では Fox の画面から下端スワイプで設定を開き、本体情報を表示して左端の矢印で設定に戻れることを実機で確認した。シリアルログでも時計への切り替えを確認した。タッチ対応版で Fox を表示している間は 11.3〜11.5 fps で、内部 SRAM の空きは 273 KiB、PSRAM の空きは 8,104 KiB だった。

## Mac 版と共通の描画

両環境は同じ `assets/Fox.a3d` と `crates/renderer/` の Rust・C++ コードを使う。ファームウェアの CMake は共通の C++ ブリッジを ESP-IDF 向けにビルドする。パネル転送時に RGB565 の上位バイトを先頭に置き、DMA バッファを再利用する前に転送の完了を待つ。[Mac シミュレーター](macos-simulator.md)

タッチは I²C で10msごとに読み取り、ボードの液晶の向きに合わせて座標を反転してから共通のジェスチャー判定に渡す。プレビュー画像は `assets/ui/` から読み、画面を切り替えたときに行単位で転送する。

C++ ブリッジやボード側の C コードだけを変更したときは、Cargo が ESP-IDF の再ビルドを省略することがある。`firmware/` で `cargo clean -p esp-idf-sys --release` を実行してからビルドする。
