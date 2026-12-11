# Mac シミュレーターの起動

Rust と Xcode Command Line Tools が使える Mac で、リポジトリのルートから実行する。

```sh
cargo run --locked -p rauna-simulator
```

「Rauna Simulator」ウィンドウに、466×466の円形領域で Fox が表示される。数字キーの `1`〜`3` でアニメーションを切り替え、矢印キーで視点を回す。`Esc` で終了する。

## テスト

次のコマンドで、ウィンドウを開かずに Fox の描画とアニメーション、円の外側のマスク、RGB565 の色変換を確認できる。

```sh
cargo test --locked --workspace
```

## 描画コードと素材

`crates/renderer/` は A3D の描画結果を RGB565 で最大16行ずつ渡す。`simulator/` はその行をウィンドウ表示用に変換し、円の外側を黒く塗る。A3D のヘッダーとライセンスは `rauna-3d-lab` で使用していたリビジョン `c007e425c5d11988c163e188466821d7106d9894` から収録した。Fox の素材も同じサンプルから取り込んだ。[A3D のソース](https://github.com/0015/a3d/tree/c007e425c5d11988c163e188466821d7106d9894)・[Fox の出典](../assets/ATTRIBUTION.md)

ESP32-S3 への接続と実機での描画確認は次の工程で行う。[V1 基本設計](architecture.md)
