# 木更津メガステージ 夜空

`night-sky.png` は 4096 × 2048 の PNG RGB8。正距円筒図法で、横方向が方位 360° の一周。左右端は同じ経線でつながる。Resonite での方位の向きは未確認のため、全周の明るさをそろえた。

| 行 | 対応する位置 |
| --- | --- |
| 0 | 天頂 |
| 683 付近 | 仰角 30° |
| 853 付近 | 仰角 15°、会場の屋根の上に見える範囲の目安 |
| 1024 | 地平線 |
| 2047 | 天底 |

## 生成と仕上げ

- 承認済みの `night-sky-proto.png`（2048 × 1024）から天頂、地平線、天底の色を採った。暗い紺の天頂とマゼンタ・琥珀色の光害を引き継ぎ、屋根の上にも色が見えるよう、地平線から仰角 30° 付近まで光を広げた。地平線より下は暗い色のグラデーションにした。
- 試作の画像 `night-sky-proto.png` はリポジトリから消し（commit `6138ed6`）、控えは制作した studio worktree の `assets/local/codex/layers-far/` にある。
- Codex で生成した元画像は 1774 × 887 の 1 枚。指示は、正距円筒図法の夜空で、暗い紺の地にマゼンタ・琥珀色の薄雲を全周に置くこと。星、月、地上の建物、文字、ロゴ、透かしは入れないようにした。
- 生成元の緯度ごとの平均色を引いて薄雲の変化を取り出し、屋根の上に見える高さへ移して NumPy で描いた地色と合成した。左右端から 200 px の範囲で色を補正し、つなぎ目の色をそろえた。天頂・天底の各 32 行は行ごとに色をそろえた。
- 星は固定の乱数シードで配置し、本番の解像度で 1 px の点を直接描いた。天頂・天底の各 32 行と左右端は星の配置範囲から外した。

## ローカルでの再生成と検査

制作した studio worktree の `assets/local/codex/layers-far/` に、生成元の `sky-original.png`、試作の控え、スクリプトを置いた。次のコマンドを worktree のルートから実行する。ビルドはパノラマも同時に出力する。

```bash
uv run --no-project --with pillow --with numpy python assets/local/codex/layers-far/build_images.py
uv run --no-project --with pillow --with numpy python assets/local/codex/layers-far/verify_images.py --previews
```

検査は寸法・形式・容量、左右端と極の色、天頂と仰角 15〜30° の帯の輝度、帯を 8 分割したときの方位ごとの輝度を確認する。`--previews` で夜空の縮小画像と、ステージ中央からの透視合成を `assets/local/codex/layers-far/previews/` に出力する。
