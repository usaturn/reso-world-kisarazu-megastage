# ワールド制作

`content/main.json` はこの作品が所有するシーン root（`KisarazuMegaStage`、所有キー `world-kisarazu-megastage`）と、その中に追加する Slot や Component の宣言。共有の `Root` は親候補であって変更対象ではない。床・壁・移動範囲・見通しや照明は制作時に用意し、実機で通行と視点を確認する。保存して開き直したときの確認は Git の記録とは別に行う。

[共通の制作手順](studio.md) に従い、登録・常設 studio worktree・オフライン検証を済ませる。実機に適用した場合は再観測し、上記の移動と保存後の再オープンを確認する。

## 木更津メガステージ（ブロックアウト）

方角は北 = +Z、東 = +X。会場の中心（ステージの中心）が原点で、ステージの床の上面は y = 1.8 m。

- `content/megastage/stage.json`: 75 m x 75 m の床（歩ける）、低い柵（見た目）、高さ 2.5 m の見えない壁（衝突だけ）、バリケード帯（見た目）。
- `content/megastage/venue.json`: 灰色の箱による仮の会場。アリーナの観客の範囲、下段スタンド、上段スタンド、屋根の縁（r 170 m）、トラスとセンターハングビジョンの仮の箱、遠景の欠けを見る目印の板（r 170 m は赤、r 600 m は青）。
- 撮影のカメラは `content/main.json` の `cameras`（`center`・`edge-*`・`corner-*`・`overhead`）。撮影は `resoloop capture content/main.json --camera <名前> --output artifacts/blockout-<名前>.jpg`。
- 実機の反映は AW の `.agents/scripts/studio_worktree.py run`（`--mode diff|apply`）だけで行う。新しい所有キーの初回の apply の前に `bind-state --initial` を使う。

遠景の確認（2026-12-02）: r 600 m の目印（青）は、ステージの中心とステージの縁・角のどのカメラからも欠けずに写った。外景の半径は初期値の 600 m 以上のままにする（縮めない）。確認した位置は y = 3.4 m（目の高さ）と上空 120 m までで、それより高い位置や遠い位置は見ていない。

## Meshy のモデルの作り方

仕様は `assets/meshy/models.json`、上限は `assets/meshy/budget.json`、消費の記録は `assets/meshy/ledger.jsonl`。API キーは環境変数 `MESHY_API_KEY` だけから読む（`plan` 以外は未設定だと終了コード 2）。

1. `uv run --no-project python scripts/meshy.py plan`: 消費・上限・spec ごとの試行回数を表示する（API に接続しない）。`balance` は残りのクレジットを表示する。
2. `generate <spec_id>`: preview と refine を続けて作る。上限・試行回数・残高の確認は最初の request の前に行う。
3. `fetch <spec_id> <attempt>`: 成功した refine の glb とテクスチャを `assets/local/meshy/<spec_id>/a<attempt>/` に保存する（Git に入れない）。
4. 取り込み: `resoloop blender run blender/meshy_import.py --arg=--glb --arg=... --arg=--textures --arg=... --arg=--size --arg=... --arg=--output --arg=... --arg=--name --arg=... --json`（引数は `blender/meshy_import.py` の docstring）→ `resoloop blender export --pack-pbr`（bundle を `content/megastage/bundles/<name>/` に書く）→ `scripts/bundle_fragment.py`（上の「変換」）。

台帳のルール（台帳は上限のガードの入力）:

- 追記するだけにする。手で直さず、行を消さない。`REQUESTING` と `CREATED` の行は消費が未確定なので、見込み（estimated_credits）で数える。残骸に見えても消さない。
- 中断したとき（ポーリングの失敗・タイムアウト・端末の切断）は、`sync <spec_id> <attempt>` を実行して最終の状態を追記する。`generate` がポーリングの失敗で止まっても、`sync` の案内は出ない。`sync` は task id を受け取れなかった `REQUESTING` の行も、見込みで数えていることを表示する。
- `generate` は同時に 1 つだけ実行する。ロックは無く、同じ spec を 2 つ同時に動かすと同じ attempt の番号を取り、台帳の集計が 1 行に畳むので、片方の消費が台帳から消える。別の spec の `generate` も、上限の判定が互いの消費を見落とすので並べない。

## Meshy の試作（ムービングライト 1 台）

Meshy で作って Resonite 用に書き出した bundle `content/megastage/bundles/movinghead-v1/` を、断片にしてステージの北東の角に 1 台置いた。

- 変換: `uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/movinghead-v1 --prefix movinghead --prototype` が `fragment.json` を書く。mesh・材質・テクスチャの provider は 1 組だけ（`movinghead-providers`）、Slot と Component は prototype `movinghead` にして、`content/megastage/props.json` が `$prototype` で置く。同じ機材を増やすときは `props.json` に `$prototype` の行を足すだけでよい。asset の `source` は `main.json` からの相対パスで書く（include 先のファイルからの相対ではない）。
- 置き場所: 位置 (34.5, 1.8, 34.5)。壁の内側の面（x・z = 37.2）から 2.7 m 内側で、底面が床の上面に合う。回転は付けていない。
- 実機の反映: diff は作成だけ（asset 4・Slot 9・Component 8）、apply の後の diff は 0 件。
- 撮影: `closeup-movinghead-front`・`-diag`・`-top`（`main.json` の `cameras`）。画像は Git に入れない。

資源（`report.json`）:

| 項目 | 値 |
|---|---|
| 三角形 | 19,559 |
| 頂点 | 31,523 |
| 材質 | 1（PBS_Metallic）、draw section 1 |
| テクスチャ | base color・normal・ORM（R=metallic, G=1, B=0, A=smoothness）の 3 枚、すべて 2048 x 2048 |
| テクスチャの推定メモリ | 1 枚 約 22.4 MB（RGBA8、ミップ込み）、3 枚で約 67 MB |
| mesh のファイル | 11 MB（JSON） |

台数を増やしてもテクスチャと mesh は共有なので、追加の資源は 1 台ごとに Slot 2 つ・Component 3 つだけ。台数が増えるときに効くのは、描画する三角形（1 台 19,559）の合計である。

所見:

- 寸法: 実寸は x 0.629 m・y 0.900 m・z 0.781 m。目標の奥行き 0.6 m より z が 30% 大きいが、そのまま置いた。撮影では、ステージの角の機材として不自然には見えなかった。
- 面の向きと UV: 正面・斜め・真上のいずれでも、面の裏返り（内側が見える、欠ける）は無い。レンズ、側面の文字、前面の表示窓の絵が読める向きに貼られ、UV の継ぎ目の崩れも見えなかった。
- normal: 凹凸のある面（表示窓の縁、ヨークの縁）に陰影が出て、反転は見えない。
- ORM 側のテクスチャ（金属・つや）: `Metallic = 1.0`・`Smoothness = 1.0` にマップを掛けている。撮影では全体が暗い灰色から黒で、レンズの周りだけ明るい。ブロックアウトの環境に反射する対象が少ないため、金属の反射はほぼ出ない。照明（`rig.json`）を入れた後に、暗すぎないか撮り直して確かめる。
- 色: base color は黒と濃い灰色が中心。ステージの床（ほぼ黒）の上では輪郭が埋もれやすい。

スポーンの位置、skybox、取り除いたテンプレートの Slot は宣言の管理の外にある。記録は [world-setup.md](world-setup.md)。
