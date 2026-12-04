# ワールド制作

`content/main.json` はこの作品が所有するシーン root（`KisarazuMegaStage`、所有キー `world-kisarazu-megastage`）と、その中に追加する Slot や Component の宣言。共有の `Root` は親候補であって変更対象ではない。床・壁・移動範囲・見通しや照明は制作時に用意し、実機で通行と視点を確認する。保存して開き直したときの確認は Git の記録とは別に行う。

[共通の制作手順](studio.md) に従い、登録・常設 studio worktree・オフライン検証を済ませる。実機に適用した場合は再観測し、上記の移動と保存後の再オープンを確認する。

## 木更津メガステージ（ブロックアウト）

方角は北 = +Z、東 = +X。会場の中心（ステージの中心）が原点で、ステージの床の上面は y = 1.8 m。

- `content/megastage/stage.json`: 直径 50 m の円形の床（歩ける）と、その下の台（どちらも円柱）。ブロックアウトの時点では 75 m x 75 m の床・低い柵（見た目）・高さ 2.5 m の見えない壁（衝突だけ）・バリケード帯（見た目）だったが、[円形のステージ（round-stage）](#円形のステージround-stage)で床と台を円形にし、柵・見えない壁・バリケード帯を取り除いた。
- `content/megastage/venue.json`: 灰色の箱による仮の会場。アリーナの観客の範囲、下段スタンド、上段スタンド、屋根の縁（r 170 m）、トラスとセンターハングビジョンの仮の箱、遠景の欠けを見る目印の板（r 170 m は赤、r 600 m は青）。これはブロックアウトの時点の構成で、灰色の箱のうち観客の範囲と下段スタンドは[近景の観客と下段スタンド](#近景の観客と下段スタンド)、上段スタンド・屋根の縁・目印の板は[遠景のパノラマ・看板・夜空](#遠景のパノラマ看板夜空)で、本制作の版に置き換えて消した。トラスとビジョンの仮の箱は、[トラス・ビジョンの枠と機材の配置（props-rig）](#トラスビジョンの枠と機材の配置props-rig)で置き換えて消した。
- 撮影のカメラは `content/main.json` の `cameras`（`center`・`edge-*`・`corner-*`・`overhead`）。撮影は `resoloop capture content/main.json --camera <名前> --output artifacts/blockout-<名前>.jpg`。
- 実機の反映は AW の `.agents/scripts/studio_worktree.py run`（`--mode diff|apply`）だけで行う。新しい所有キーの初回の apply の前に `bind-state --initial` を使う。

遠景の確認（2026-12-02）: r 600 m の目印（青）は、ステージの中心とステージの縁・角のどのカメラからも欠けずに写った。外景の半径は初期値の 600 m 以上のままにする（縮めない）。確認した位置は y = 3.4 m（目の高さ）と上空 120 m までで、それより高い位置や遠い位置は見ていない。

## Meshy のモデルの作り方

仕様は `assets/meshy/models.json`、上限は `assets/meshy/budget.json`、消費の記録は `assets/meshy/ledger.jsonl`。API キーは環境変数 `MESHY_API_KEY` だけから読む（`plan` 以外は未設定だと終了コード 2）。

1. `uv run --script scripts/meshy.py plan`: 消費・上限・spec ごとの試行回数を表示する（API に接続しない）。`balance` は残りのクレジットを表示する。（変わったこと: `finish`（#18）で、前の `uv run --no-project python scripts/meshy.py plan` を直した。`--no-project python` はスクリプトの先頭の依存の宣言（`pydantic`）を読まず、`scripts/meshy.py` は最上位で `pydantic` を読み込むので、この環境では import で止まる。`--script` は、スクリプト自身が `sync` の案内に出す形と同じ。読んだ結論で、`meshy.py` は実行していない）
2. `generate <spec_id>`: preview と refine を続けて作る。上限・試行回数・残高の確認は最初の request の前に行う。
3. `fetch <spec_id> <attempt>`: 成功した refine の glb とテクスチャを `assets/local/meshy/<spec_id>/a<attempt>/` に保存する（Git に入れない）。5 つのファイル（`model.glb`・`base_color.png`・`metallic.png`・`roughness.png`・`normal.png`）の URL がそろわなければ、ファイルを 1 つも保存せずに止まる。ダウンロードがタイムアウト・切断・読み取りの途中の切断（`IncompleteRead`）で失敗したときは、URL を取り直して 1 回だけやり直す。
4. 取り込み: `resoloop blender run blender/meshy_import.py --arg=--glb --arg=... --arg=--textures --arg=... --arg=--size --arg=... --arg=--output --arg=... --arg=--name --arg=... --json`（引数は `blender/meshy_import.py` の docstring）→ `resoloop blender export --pack-pbr`（bundle を `content/megastage/bundles/<name>/` に書く。ここでは引数を略した。`--output`・`--name`・`--parent` を含む全部の引数の例は、[ムービングライトの部品（movinghead-v2）](#ムービングライトの部品movinghead-v2)の「作り方」の手順 3 と、[ステージの機材（Meshy、`<id>-v1`）](#ステージの機材meshyid-v1)の「作り方」の手順 3）→ `scripts/bundle_fragment.py ... --relative-report`（下の「変換」。`report.json` の絶対パスを相対パスに直す。「2D の層の試作」の「`report.json` の絶対パス」）。

台帳のルール（台帳は上限のガードの入力）:

- 追記するだけにする。手で直さず、行を消さない。`REQUESTING` と `CREATED` の行は消費が未確定なので、見込み（estimated_credits）で数える。残骸に見えても消さない。
- 中断したとき（ポーリングの失敗・タイムアウト・端末の切断）は、`sync <spec_id> <attempt>` を実行して最終の状態を追記する。`generate` がポーリングの失敗で止まったときは、エラーの後ろに `sync` のコマンド（`uv run --script scripts/meshy.py sync <spec_id> <attempt>`）が出る。ポーリングの読み取りの途中の切断（`IncompleteRead`）も、タイムアウトと同じく失敗として数えて取り直す（続けて失敗すると止まる）。`sync` は task id を受け取れなかった `REQUESTING` の行も、見込みで数えていることを表示する。preview の待ちで止まった試行は、`sync` で台帳の行を閉じられるだけで、refine へは進められない（`fetch` は成功した refine が無いので止まる）。作り直すときは次の `generate` を実行する（新しい試行になり、試行の回数の上限に数え、preview から払い直す）。
- `generate` は同時に 1 つだけ実行する。ロックは無く、同じ spec を 2 つ同時に動かすと同じ attempt の番号を取り、台帳の集計が 1 行に畳むので、片方の消費が台帳から消える。別の spec の `generate` も、上限の判定が互いの消費を見落とすので並べない。

## Meshy の試作（ムービングライト 1 台）

この試作の bundle `movinghead-v1` は、台座・ヨーク・ヘッドに分けた `movinghead-v2` に置き換えて消した（[ムービングライトの部品（movinghead-v2）](#ムービングライトの部品movinghead-v2)）。消したファイルは commit `495e9b1`（`main` にある）で辿れる。下の変換のコマンドは、bundle を消したので今は動かない。この節のほかの記述は試作の記録として残す。

Meshy で作って Resonite 用に書き出した bundle `content/megastage/bundles/movinghead-v1/` を、断片にしてステージの北東の角に 1 台置いた。（変わったこと: 「北東の角」は、正方形のステージの北東の隅の近く（下の「置き場所」の、壁の内側の面から 2.7 m 内側）のこと。[円形のステージ（round-stage）](#円形のステージround-stage)でステージを円形にし、壁を取り除いたので、今のステージに角と壁は無い。この 1 台も、`movinghead-v2` に置き換えたときに消した）

- 変換: `uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/movinghead-v1 --prefix movinghead --prototype --relative-report` が `fragment.json` を書き、`report.json` の絶対パスを相対パスに直す。mesh・材質・テクスチャの provider は 1 組だけ（`movinghead-providers`）、Slot と Component は prototype `movinghead` にして、`content/megastage/props.json` が `$prototype` で置く。同じ機材を増やすときは `props.json` に `$prototype` の行を足すだけでよい。asset の `source` は `main.json` からの相対パスで書く（include 先のファイルからの相対ではない）。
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

スポーンの位置、ワールドの既定の skybox（`Root/Skybox`）、夜空の `Skybox` の有効化、取り除いたテンプレートの Slot は宣言の管理の外にある。記録は [world-setup.md](world-setup.md)。

## 2D の層の試作（北の観客・パノラマ・夜空）

観客と会場の外の見た目（画風・服装・色）を決めるため、北のアリーナ 1 区画の観客のカード、西 → 北 → 東の半周のパノラマ 2 層、夜空の skybox を低い解像度で置いた。全周と高い解像度は後の本制作で作る。

観客のカードの試作（`crowd-proto-v1`・`crowd-mat`・南・東・西の灰色の箱）と下段スタンドの仮の箱は、本制作の版に置き換えて消した（[近景の観客と下段スタンド](#近景の観客と下段スタンド)）。この節の観客の記述は試作の記録として残す。

パノラマと夜空の試作（bundle `panorama-proto-v1`、画像の `images/proto/`（観客のアトラスの試作 `crowd-atlas-proto.png` と `README.md` を含む）、材質の Slot `pano-stand-materials`・`pano-city-materials`、夜空の Slot `sky-proto`）と、上段スタンドと屋根の縁の灰色の箱・目印の板 16 枚も、本制作の版に置き換えて消した（[遠景のパノラマ・看板・夜空](#遠景のパノラマ看板夜空)）。消したファイルは commit `6138ed6` より前の履歴にある。この節のパノラマと夜空の記述も試作の記録として残す。

- 観客のカード: bundle `content/megastage/bundles/crowd-proto-v1/`（`blender/crowd_cards.py` が作る）。カードの中心を x ±69 m・z 42.5〜69.5 m に収めて、2.0 m 四方（0.92〜1.08 倍）のカード 2,422 枚を千鳥に並べ、すべて会場の中心を向ける。傾いたカードの端と倍率のため、mesh の範囲は x ±69.7 m・z 41.6〜70.24 m、上端は最大 2.16 m。アトラスは 4 × 2 のセル（1 セル = 1 枚のカード、1 m = 256 px）。`venue.json` の `arena-crowd` が prototype `crowd-proto` を `$prototype` で置く。北の灰色の箱（`arena-ring-n`）は外し、仮の箱は南・東・西の 3 つ（`arena-ring-s`・`-e`・`-w`）にした
- パノラマ: bundle `content/megastage/bundles/panorama-proto-v1/`（`blender/panorama.py` が作る）。内向きの円筒 2 つで、上段スタンドと屋根の縁の層（r 114.5 m、高さ 0〜44.96 m）と外景の層（r 600 m、高さ 0〜471.24 m）。画像の左端 = 真西、中央 = 真北、右端 = 真東。スタンドの層は高さ 34 m より下を不透明にして、後ろの仮の灰色の箱（上段スタンド・屋根の縁・目印）を隠す。外景の層は屋根の縁より上（ステージの中心からは高さ約 165〜200 m より上）だけが見える
- 夜空: `night-sky-proto.png`（正距円筒図法 2048 × 1024）を `Projection360Material`（`Projection` = `View`）に貼り、`Skybox` の Component を `panorama` の下の Slot `sky-proto` に置いた。**有効にはしていない**（下の「skybox」）
- 画像: `content/megastage/images/proto/`。作り方と生成の指示の要点は同じ場所の `README.md`

### 画像とメッシュの担当

| もの | 担当 | 理由 |
|---|---|---|
| 観客のアトラス `crowd-atlas-proto.png` | Codex（画像生成と Pillow・NumPy の切り抜き） | 写実の人物は画像生成の方が速く質が高い |
| 上段スタンドの層 `pano-stand-proto.png` | Codex | 夜のスタジアムの写真に近い質感 |
| 外景の層 `pano-city-proto.png` | Codex | 同上 |
| 夜空 `night-sky-proto.png` | Codex | 同上 |
| カードのメッシュ（`blender/crowd_cards.py`） | Antigravity（Blender） | 並べ方（行・列・揺らぎ・乱数の種）をスクリプトで再現できる |
| パノラマの円筒（`blender/panorama.py`） | Antigravity（Blender） | 同上 |
| 看板の文字（後の子） | Antigravity（Blender） | 文字を崩さずに描ける |
| 断片への変換・材質・配置・反映・撮影 | Claude Code | 実機への反映は Claude Code だけが行う |

2D の画像に Meshy は使わない。Codex と Antigravity は自分の担当のパスだけをパスを指定して commit し、push・PR はしない。

### 材質

書き出しの bundle の材質は定数色の仮のもの（`CrowdCardsProto`・`PanoStandProto`・`PanoCityProto`）。断片に変えるときに、宣言の側で定義した材質に差し替える。

試作のときのコマンド（`crowd-proto-v1` と `panorama-proto-v1` は消したので、2 行とも今は動かない。今の観客のコマンドは[断片への変換](#断片への変換)、今のパノラマのコマンドは[遠景のパノラマ・看板・夜空](#遠景のパノラマ看板夜空)の「断片への変換」）:

```bash
uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/crowd-proto-v1 --prefix crowd-proto --prototype --material CrowdCardsProto=crowd-proto-unlit --relative-report
uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/panorama-proto-v1 --prefix pano-proto --prototype --material PanoStandProto=pano-stand-unlit --material PanoCityProto=pano-city-unlit --relative-report
```

- `--material NAME=KEY`: Blender の材質名 `NAME` の Component（書き出しの名前は `mat_material_<NAME>_<8 桁の 16 進数>`）への参照を、`$component:KEY` に向け直す。その材質と、その材質だけが使っていた texture の provider と asset は断片から落とす。中身が無くなった provider のまとめの Slot（`Blender_Providers` など）も落とす。`--prototype` のときは、中身の無い `<prefix>-providers` の Slot が 1 つ残る（何も参照しない空の Slot で、害は無い）。一致する材質がちょうど 1 つでなければ、何も書かずに終了コード 1
- 宣言の側の材質（`venue.json`）: `FrooxEngine.UnlitMaterial`（`BlendMode` = `Cutout`、`AlphaCutoff` = 0.5、`Sidedness` = `Double`）と `FrooxEngine.StaticTexture2D`（`WrapModeU/V` = `Clamp`、`MipMaps` = true）。光と影は画像の中に描き、照明は受けない
- 両面（`Double`）にするのは、ステージの縁・角のカメラから見ると、区画の端のカードの裏側が見えることがあるため
- 同じ型の Component を 1 つの Slot に 2 つ以上置かない。`validate` が `APPLY_COMPONENT_IDENTITY_RISK` を出す（再接続や並べ替えの後に、key だけで Component を特定できなくなる）。パノラマの材質は Slot `pano-stand-materials`・`pano-city-materials` に分けている
- 透過の画像は、アルファを 0 と 255 だけにし、透明の画素の RGB を周りの不透明の色で埋める（ミップで縁の色が光らないように）

### `report.json` の絶対パス

`resoloop blender export` の `report.json` には、書き出した studio worktree の絶対パス（`source`・`applyFile`・`outputDirectory`）が入る。公開するリポジトリに入れる前に、`bundle_fragment.py --relative-report` でリポジトリの root（`main.json` のあるディレクトリの親）からの相対パスに直す。

- 1 行の JSON の形は保つ。直すのは `/` で始まる文字列の値だけ。root の外の絶対パスがあれば、`fragment.json` も `report.json` も書かずに終了コード 1
- 文中に入った絶対パスや、辞書のキーの絶対パスは直さない。commit の前に `grep -rn -E '/workspaces/|/home/|/tmp/' content/megastage/bundles/<name>` で残りが無いことを確かめる
- `--relative-report` を付けないときは、`report.json` を読みも書きもしない。既存の `movinghead-v1` の `report.json` も同じ方法で直した

### skybox

- 宣言の `Skybox`（試作の `night-sky-proto-skybox`、今の `night-sky-skybox`）には `IsActive` を書かない。ResoniteLink では `IsActive` を書けず（apply は成功するが値が入らない）、ResoLoop には Component のメソッド（Set Active）を呼ぶコマンドが無い
- 昼と夜は利用者が別のツールで切り替える。宣言の apply が切り替えを上書きしないよう、有効にするのはその切り替えのツールか、インスペクターの `Skybox` の Set Active に任せる
- ワールドの既定の skybox（`Root/Skybox` の `ProceduralSkyMaterial`）は、宣言では変えていない（ワールドの設定で変えた値は [world-setup.md](world-setup.md)）。夜空を有効にした後、環境光を描き直すために `Exposure` へ一時的に書き込み、値は元に戻した（[world-setup.md の「環境光の描き直し」](world-setup.md#環境光の描き直し)）

### 承認（2026-12-02）

利用者が Resonite の撮影（`center`・`edge-n`・`corner-ne`）と、夜空を重ねたステージ中央からの合成を見て、次の方向を承認した。修正は 1 回（外景の描き直し）。

- 服装: 案 A（黒・濃紺のテックウェアに細い LED）と案 B（反射素材・鮮やかな差し色のストリートファッション）を混ぜる。アトラスの上の段が A、下の段が B
- 画風・色: 写実寄りの観客と、夜の上段スタンド（西はシアン寄り、東はマゼンタ寄り）。観客のカードの明るさは今のまま
- 外景: 高い建物はモスクだけ。モスクは北西（湖に向かって左）にあり、屋根越しにドームと尖塔が見える。木更津湖は北の遠くに少し見えるだけで、対岸は見せない。ほかは低い街並みの灯りで、東に見本市会場と観覧車を低く置く。最初の試作の巨大都市・アーコロジーは、利用者の指示（「周囲の高層建築はモスクがある。それ以外にはない。」）で取りやめた
- 夜空: 下書きの方向（暗い紺の天頂、地平線のマゼンタ・琥珀色の光害）で skybox を作る
- 昼と夜: 利用者が別のツールで切り替える。昼にしても、スタンドと外景の絵は夜のまま（昼の版は作らない）

### 撮影と所見

- 撮影: `resoloop capture content/main.json --camera <名前> --output artifacts/layers-proto-<名前>.jpg`（`center`・`edge-n`・`corner-ne`）。画像は Git に入れない
- 実機の反映: 最初の diff の集計は作成 31・更新 0・削除 1（`arena-ring-n` だけ）。apply の結果は Slot 9・Component 16・asset 6 の作成と Slot 1 の削除。apply（`--prune --yes`）の後の diff は 0 件
- 修正の反映: skybox の追加と材質の Slot の分割は作成 7・更新 6・削除 1（`pano-proto-materials` だけ）。外景の描き直しは asset 1 つの取り込みだけ。どちらも apply の後の diff は 0 件
- `center` からは北のアリーナの観客が見えない。ステージの縁の柵（`stage.json` の `fence-n`、上端 2.8 m）が、カード（上端は最大 2.16 m）を視線から隠すため。目の高さ 3.4 m から柵の上端を通る視線は、いちばん奥（z 70.24 m）でも高さ 2.27 m にある。`edge-n`・`corner-ne` からは見える（この柵は、後に[円形のステージ（round-stage）](#円形のステージround-stage)で取り除いた）
- 外景の層のうちステージから見えるのは、屋根の縁より上に出るモスク（ドームと尖塔）だけ。湖・低い街並み・見本市会場と観覧車（上端 約 80 m）は絵に描いてあるが、今のカメラの位置からは上段スタンドの層に隠れる
- カードとスタンドの層の間に、下段スタンドの仮の灰色の箱（`lower-tiers`）が帯になって見える。下段スタンドのカードは後の本制作で置く
- カードはスタンドの層より明るく見える

### 資源

| 項目 | 値 |
|---|---|
| カード | 三角形 4,844、頂点 9,688、mesh 1、材質 1 |
| パノラマ | 三角形 720、頂点 724（2 層で 360・362 ずつ）、mesh 2、材質 2 |
| 材質 | `UnlitMaterial` 3、`Projection360Material` 1 |
| `crowd-atlas-proto` | 2048 × 1024、約 10.7 MiB（RGBA8、ミップ込み） |
| `pano-stand-proto` | 4096 × 512、約 10.7 MiB |
| `pano-city-proto` | 4096 × 1024、約 21.3 MiB |
| `night-sky-proto` | 2048 × 1024、約 10.7 MiB（RGBA8 として、ミップ込み） |
| テクスチャの合計 | 約 53 MiB |

## 近景の観客と下段スタンド

ステージのどこから見ても近くの観客が奥行きのある群衆に見えるよう、アリーナと下段スタンドの全周に観客のカードとペンライトを置き、下段スタンドを段々の客席にした。担当の分け方は試作と同じ（[画像とメッシュの担当](#画像とメッシュの担当)）。

- 観客とペンライト: bundle `content/megastage/bundles/arena-crowd-v1/`（`blender/crowd_cards.py` が作る。乱数の種 20261203。子キー `round-arena` で `arena-crowd-v2` に置き換え、v1 は消した。この節の数と形は v1 のもので、v2 で変わった所は括弧に書いた。[アリーナの観客とロープ（round-arena）](#アリーナの観客とロープround-arena)）
  - カードは 20,270 枚（アリーナ 4,771、下段スタンド 15,499。v2 は 23,266 枚で、アリーナ 7,767、下段スタンドは同じ）。2.0 m 四方を 0.92〜1.08 倍にし、会場の中心に向けてから ±6° 揺らし、半数を左右反転する
  - アリーナの行はバリケードの正方形に沿い（最前列は中心から約 43 m）、外側の縁は円 r 69 m（バリケード帯は、後に[円形のステージ（round-stage）](#円形のステージround-stage)で取り除いた。観客の詰め直しは子キー `round-arena` で行う。v2 は円の行で、最前列のカードの中心は r 28.5 m）。下段スタンドは各段に 1 列
  - カードの下の辺は立つ面より 0.08 m 下に沈める。アトラスの足の線はセルの行 490 で、その下の透明な余白（約 0.08 m）を床の下に入れるため、静止時の足の裏は立つ面の高さに来る
  - ペンライトは 13,346 個（v2 は 15,226 個）。`crowd-atlas.json` に記録した上げた手の位置（27 セルに 28 か所）に、確率 0.75 で 0.12 m × 0.48 m（カードの倍率をかける）の板を、カードの 0.04 m 手前に置く。手の角度に合わせて傾ける
- 下段スタンド: bundle `content/megastage/bundles/lower-tiers-v1/`（`blender/tiers.py` が作る）
  - 会場の中心を中心とする円形。前の壁は r 70 m・高さ 2.4 m、段は 48（奥行き 0.9 m・高さ 0.4 m、最上段の床 21.2 m）、背の壁は r 113.2 m・高さ 22.4 m
  - 通路は 22.5° ごとに 16 本（幅 1.4 m）。通路の中心線から 1.8 m 以内にはカードを置かない
  - 上段スタンドのパノラマの円筒（r 114.5 m）と同心なので、段の上端とパノラマの継ぎ目の高さがどの方位でも同じになる
  - 衝突判定は付けない。材質は `venue-palette` の `tier-mat`（`PBS_Metallic`、色を `[0.05, 0.06, 0.09, 1]` に暗くした）
  - 変わったこと: [床と段の質感（surfaces）](#床と段の質感surfaces)で `lower-tiers-v2` に替え、v1 は `git rm` で消した。客席の段・前の壁・背の壁の形と高さは同じで、通路 16 本を 1 段 0.45 m × 0.2 m の階段にし、材質を `tier-mat`（暗くした色の代わりに、コンクリートのテクスチャと弱い発光にした）・`tier-nosing-mat`・`tier-glow-mat` の 3 つにした
- 画像: `content/megastage/images/crowd/`（作り方は同じ場所の `README.md`）
  - `crowd-atlas.png`: 4096 × 2048、横 8 × 縦 4 のセル（1 セル = 512 px = 2.0 m）。上の 2 段が案 A、下の 2 段が案 B。試作の 8 セルを残し、新しい 24 セルを足した
  - `crowd-atlas.json`: セルごとの案・人数・足の行・上げた手の位置（セルの中の画素）と角度
  - `penlight-sprite.png`: 128 × 512、白で RGB = アルファ。下端の中央が手の位置

### 後の子が使う名前

照明（子キー `show-lighting`）と観客の動き（子キー `show-crowd`）が使う。名前の形は変えない。

| もの | key | 内容 |
|---|---|---|
| 観客の Slot | `crowd-<sector>-<g>` | `sector` は `n`・`e`・`s`・`w`、`g` は 0〜3。16 個。Slot `crowd-cards` の下にある。位置と回転は apply の管理から外した（`managedFields` は `scale` だけ。`show-crowd` で変えた） |
| ペンライトの Slot | `penlight-<sector>-<g>` | 同じ区画と組の `crowd-<sector>-<g>` の子。観客の Slot を動かすと一緒に動く |
| ペンライトの材質 | `penlight-material-<g>` | `FrooxEngine.UnlitMaterial`（`BlendMode` = `Additive`、`Sidedness` = `Double`、`ZWrite` = `Off`、`TintColor` の既定値 (1.0, 0.35, 0.8, 1)）。4 つの区画で共有する。1 つずつ Slot `penlight-material-<g>-slot` に置いた。`TintColor` は `initialFields` に置き、観客の動き（`show-crowd`）の `Crowd` だけが駆動する（プリセットごとの色 × 光って見える倍率 × 波。照明は駆動しない） |
| 観客のカードの材質 | `crowd-unlit` | `FrooxEngine.UnlitMaterial`（`Cutout`、`AlphaCutoff` 0.5、`Double`）。全区画で 1 つ |
| 組の数 | 4 | 区画ごとに 4 つ |
| 上下の受け口 | `crowd-bob-<g>` | `[FrooxEngine]FrooxEngine.ValueMultiDriver<float3>`。4 区画の組 `g` の観客の Slot の位置を駆動する。Slot `crowd-bob-<g>-slot`（`crowd-drives` の下）。`show-crowd` で足した |
| 左右の受け口 | `crowd-sway-<g>` | `[FrooxEngine]FrooxEngine.ValueMultiDriver<floatQ>`。同じ 4 つの Slot の回転を駆動する。Slot `crowd-sway-<g>-slot`（同じ）。`show-crowd` で足した |

- 方位は上から見て時計回りに測り、北（+Z）を 0°、東（+X）を 90° とする。区画 `n` は −45°〜45°、`e` は 45°〜135°、`s` は 135°〜225°、`w` は 225°〜315°
- 組 `g` は、区画の始まりから 22.5° ずつ時計回りに 0〜3 と数える（`n-0` は −45°〜−22.5°）。組の境目は下段スタンドの通路の位置に合わせた。組の番号の順に光らせると、区画の中を時計回りに波が進む
- 1 つの `crowd-<sector>-<g>` に、その方位の範囲のアリーナと下段スタンドのカードをまとめた
- Slot の原点はすべて会場の中心（0, 0, 0）で、回転は無い。回すと会場の中心のまわりに回る
- 上下に揺らすときは、静止時の位置から下向き（0〜−0.06 m）にだけ動かす。静止時の足の裏はすでに立つ面の高さにあるので、上げるとその分だけ足が浮いて見える。下げた足は、不透明のアリーナの床と段の床・蹴上げに隠れる。0.06 m より深く下げると、足首から上が床に沈んで見える
- prototype `crowd` は 1 回しか置けない。名前をそのまま key にした Slot には prototype の `${key}-` が付かないので、2 回置くと key がぶつかる
- `show-crowd` で、16 個の観客の Slot の位置と回転を apply の管理から外し、受け口 8 個（`crowd-bob-<g>`・`crowd-sway-<g>`）が駆動する形にした。宣言の位置 (0, 0, 0) と回転 [0, 0, 0, 1] は断片に残る（新しいワールドで作るときにこの値が入ることは、回転では照明の節で確かめたが、位置では試していない）。apply は以後、この 2 つを書かない。受け口の既定値は静止時の位置と回転なので、駆動していないときの見た目は変わらない（[観客の動き（show-crowd）](#観客の動きshow-crowd)）

### 断片への変換

```bash
uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/arena-crowd-v1 --prefix crowd --prototype \
    --material CrowdCards=crowd-unlit --material Penlight0=penlight-material-0 --material Penlight1=penlight-material-1 \
    --material Penlight2=penlight-material-2 --material Penlight3=penlight-material-3 \
    --name-key 'crowd-[nesw]-[0-3]|penlight-[nesw]-[0-3]' \
    --unmanaged-position crowd-n-0 --unmanaged-position crowd-n-1 --unmanaged-position crowd-n-2 --unmanaged-position crowd-n-3 \
    --unmanaged-position crowd-e-0 --unmanaged-position crowd-e-1 --unmanaged-position crowd-e-2 --unmanaged-position crowd-e-3 \
    --unmanaged-position crowd-s-0 --unmanaged-position crowd-s-1 --unmanaged-position crowd-s-2 --unmanaged-position crowd-s-3 \
    --unmanaged-position crowd-w-0 --unmanaged-position crowd-w-1 --unmanaged-position crowd-w-2 --unmanaged-position crowd-w-3 \
    --unmanaged-rotation crowd-n-0 --unmanaged-rotation crowd-n-1 --unmanaged-rotation crowd-n-2 --unmanaged-rotation crowd-n-3 \
    --unmanaged-rotation crowd-e-0 --unmanaged-rotation crowd-e-1 --unmanaged-rotation crowd-e-2 --unmanaged-rotation crowd-e-3 \
    --unmanaged-rotation crowd-s-0 --unmanaged-rotation crowd-s-1 --unmanaged-rotation crowd-s-2 --unmanaged-rotation crowd-s-3 \
    --unmanaged-rotation crowd-w-0 --unmanaged-rotation crowd-w-1 --unmanaged-rotation crowd-w-2 --unmanaged-rotation crowd-w-3 \
    --relative-report
uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/lower-tiers-v1 --prefix tiers --prototype --material TierSeat=tier-mat --relative-report
```

- `--name-key REGEX`: 名前（Blender の object 名）が REGEX に完全に一致する Slot の key を、その名前にする。書き出しの key は `object_<名前>_<8 桁の 16 進数>` で、書き出し直すと変わることがあるため、後の子が使う key は名前から作る。その Slot への `$slot:`・`$slot-member:` の参照も向け直す。Component と asset の key は変えない
- 一致する Slot が無い、一致した名前が重なる、ほかの key とぶつかる、正規表現が不正のときは、何も書かずに終了コード 1。`--name-key` を付けないときの出力は今までと同じ
- `--unmanaged-position NAME`（繰り返し可）: `show-crowd` で `scripts/bundle_fragment.py` に足した引数。その名前の Slot に、位置以外の宣言した transform（`rotation`・`scale`）を `managedFields` として付ける。宣言の位置は断片に残る。apply は以後その位置を書かないので、受け口の driver が位置を駆動しても diff に出ない。同じ Slot に `--unmanaged-rotation`（[ムービングライトの部品（movinghead-v2）](#ムービングライトの部品movinghead-v2)の手順 4）も付けると、位置と回転の両方を外し、`managedFields` は `scale` だけになる。上のコマンドは 16 個の `crowd-<sector>-<g>` に両方を付ける
- 同じ引数の中で名前が重なる、その名前の Slot が 1 つでない、外した後に管理する transform が残らないときは、何も書かずに終了コード 1（`--unmanaged-rotation` と同じ形）。`--unmanaged-position` を付けないときの出力は今までと同じ（足した後の script で、`movinghead-v2` の手順 4 と、この 2 つの引数を除いた上の `arena-crowd-v1` のコマンドを実行し、どちらの `fragment.json` も変わらないことを `git diff` で確かめた）
- `venue.json` の `arena-crowd` が prototype `crowd` を `crowd-cards` として、`lower-tiers` が prototype `tiers` を `tier-steps` として 1 回ずつ置く
- 変わったこと: 上の `lower-tiers-v1` の行は、bundle を消し、Blender の材質 `TierSeat` も無くなったので、今は動かない。今の `lower-tiers-v2` のコマンドは[床と段の質感（surfaces）](#床と段の質感surfaces)の「下段スタンドの階段（surfaces）」

### 反映と撮影

- 反映前の diff は、作成 167（asset 38・Component 83・Slot 46）、更新 1（`tier-mat` の `AlbedoColor`）、削除 10（試作のカード・灰色の箱・材質・下段スタンドの仮の箱の Slot。中の Slot 34 と Component 53 を含む）。apply（`--prune --yes`）の後の diff は 0 件
- `--prune` は、state にある asset の記録を消さない。試作の `crowd-atlas-proto` と `crowd-proto-mesh_CrowdProtoN_6a6294ac` の記録が state に残る。これを参照していた Component は Slot ごと消え、apply の後の diff は 0 件
- 撮影: `resoloop capture content/main.json --camera <名前> --output artifacts/layers-near-<名前>.jpg`（10 個のカメラ）。ステージの外は、追跡外の撮影用の文書（`artifacts/` の下、カメラだけを書いたもの）で、アリーナの中（`[0, 1.7, 56]` から内向きと外向き）と北東の上空（`[75, 45, 75]`）から撮った
- `corner-*`・`edge-*` からは、近くの観客の大きさの違う人が前後に重なって見え、平らな看板には見えない。カードの四角い縁・すき間・足元の浮きは見えない。ペンライトはピンクの柔らかい棒に見え、四角い縁は見えない
- `center` からは、アリーナの観客が今もステージの縁の柵（`stage.json` の `fence-n`）に隠れて見えない（[撮影と所見](#撮影と所見)の試作のときと同じ。この柵は、後に[円形のステージ（round-stage）](#円形のステージround-stage)で取り除いた）。下段スタンドの観客は柵の上に見え、通路は黒い縦の筋に見える。段の上端とパノラマの継ぎ目はほとんど目立たない。最上段の観客の頭は背の壁の上端より約 0.9 m 上に出るが、パノラマの層に重なって見える
- 東・南・西の段の上には、上段スタンドの灰色の仮の箱と r 600 m の目印が見える。パノラマの層が北の半周の試作だけのためで、全周は子キー `layers-far` で作る（近景の撮影の時点。灰色の箱・目印・北の半周の試作は、[遠景のパノラマ・看板・夜空](#遠景のパノラマ看板夜空)で全周の版に置き換えて消した）
- ステージの外（飛行で出たとき）: 会場の欠けや崩れは無い。数 m まで近づくと、アトラスの画素の粗さと切り抜きの縁のぎざぎざが見える。観客の中からステージの方を見るとカードの裏が見え、両面表示のため正面の絵が左右反転して見える。ペンライトはカードの手前（会場の中心の側）にあるので、裏から見ると反転した手と位置がずれる。上空からは、カードが放射状の細い筋に見える

### 資源

| 項目 | 値 |
|---|---|
| 観客とペンライト（`arena-crowd-v1`） | 三角形 67,232（カード 40,540・ペンライト 26,692）、頂点 134,464、mesh 32、draw sections 32、材質 5（`crowd-unlit`・`penlight-material-0`〜`3`） |
| 下段スタンド（`lower-tiers-v1`） | 三角形 37,632、頂点 66,192、mesh 4、材質 1（`tier-mat`） |
| 合計 | 三角形 104,864、頂点 200,656、mesh 36 |
| `crowd-atlas` | 4096 × 2048、約 42.7 MiB（RGBA8、ミップ込み） |
| `penlight-sprite` | 128 × 512、約 0.33 MiB |
| 近景のテクスチャの合計 | 約 43.0 MiB（試作のアトラス 約 10.7 MiB は使わなくなった） |
| 会場のテクスチャの合計 | 約 85.7 MiB（近景の 43.0 と、パノラマ・夜空の試作の 42.7。近景の制作の時点の値で、今の合計は[遠景のパノラマ・看板・夜空](#遠景のパノラマ看板夜空)の「資源」） |

- 子キー `round-arena` の後は、観客とペンライト（`arena-crowd-v2`）が三角形 76,984・頂点 153,968 で、上の表の合計は三角形 114,616・頂点 220,160 になる（計算値。[アリーナの観客とロープ（round-arena）](#アリーナの観客とロープround-arena)の「資源（round-arena）」）
- 子キー `surfaces` の後は、下段スタンドが `lower-tiers-v2`（三角形 55,880・頂点 99,168・mesh 4・材質 3）になり、`arena-crowd-v2` と合わせた上の表の合計は三角形 132,864・頂点 253,136 になる（計算値。[床と段の質感（surfaces）](#床と段の質感surfaces)の「資源（surfaces）」）
- `resoloop blender export` は `arena-crowd-v1` に目安の警告を 2 つ出す（三角形が 5 万を超える、draw sections が 16 を超える）。区画と組ごとにメッシュを分け、ペンライトを別の材質にしたためで、受け入れた。後の子で負荷を測って多すぎれば、組の数を減らすか、遠い段のカードを減らす

## 遠景のパノラマ・看板・夜空

ステージから見る会場の外（上段スタンドと屋根の縁、木更津湖と街の外景）を全周のパノラマにし、上段スタンドの前に 4 方向の看板を付け、夜空の skybox を本制作の版にした。北の半周の試作、上段スタンドと屋根の縁の灰色の箱、目印の板は消した。担当の分け方は試作と同じで、今回のものは下の「画像とメッシュの担当」の表に書く。

- パノラマ: bundle `content/megastage/bundles/panorama-v1/`（`blender/panorama.py` が作る）
  - 2 層。上段スタンドと屋根の縁の層は r 114.5 m・高さ 0〜44.96 m、外景の層は r 600 m・高さ 0〜471.24 m
  - 層ごとに、北の半周（西 → 北 → 東、u 0〜1）と南の半周（東 → 南 → 西）の 2 つの円筒にした。どれも 180 区間で、面は内向き。北と南の半周は東（90°）と西（270°）で継ぐ
  - 画像は半周ごとに幅 4096 px で、画素は円筒の上で正方形になる（上段スタンドの層は 1 px が約 0.088 m、外景の層は約 0.46 m）
  - 北の半周は承認した試作の画像を使い、北の中央の色の境目だけをなじませた。南の半周は新しく作り、東・西で北の半周に継いだ
  - 外景で高い建物はモスク（北西）だけ。北の遠くに湖（対岸は見せない）、東に低い見本市会場と観覧車、ほかは低い街並みの灯り。南の半周の外景は高さ約 60 m 以下の低い街並みで、ステージからは屋根に隠れて見えない。ステージから見える外景は、屋根の縁より上に出るものだけ
- 看板: 同じ bundle の曲面の板 4 枚（r 113.8 m、高さ 22.4〜30.4 m）。下段スタンドの背の壁（r 113.2 m・高さ 22.4 m）の上にあたる
  - 北・南（`SignN`・`SignS`）は「木更津メガステージ」と「KISARAZU MEGA STAGE」の 2 段（幅 64 m、`sign-megastage.png` 2048 × 256）
  - 東・西（`SignE`・`SignW`）は「N◎VA」（幅 32 m、`sign-nova.png` 1024 × 256）。`◎` はフォントのグリフではなく、同心の 2 つの輪の形で描いた
  - 画像は `blender/signage.py` が Blender で描く。フォント（IPA P ゴシック、Liberation Sans Bold）はコンテナのファイルを参照するだけで、リポジトリに入れていない
  - 板の u は会場の中心から見て左から右へ増えるので、中から見て左右反転せずに読める
- 夜空: `content/megastage/sky/night-sky.png`（4096 × 2048、正距円筒図法、RGB）を `Projection360Material`（`Projection` = `View`、`Sidedness` = `Double`）に貼り、Slot `night-sky` の `Skybox`（`night-sky-skybox`）に付けた。宣言に `IsActive` を書かない（理由は [skybox](#skybox)）。有効にする手順と環境光の記録は [world-setup.md の「夜空の有効化（2026-12-03）」](world-setup.md#夜空の有効化2026-12-03)
- 画像: `content/megastage/images/panorama/`・`content/megastage/images/signage/`・`content/megastage/sky/`（作り方はそれぞれの `README.md`）

### 画像とメッシュの担当

| もの | 担当 | 作り方の記録 |
|---|---|---|
| 上段スタンドの層 `pano-stand-n.png`・`pano-stand-s.png` | Codex | `content/megastage/images/panorama/README.md` |
| 外景の層 `pano-city-n.png`・`pano-city-s.png` | Codex | 同上 |
| 夜空 `night-sky.png` | Codex | `content/megastage/sky/README.md` |
| 円筒と看板の板のメッシュ（bundle `panorama-v1`、`blender/panorama.py`） | Antigravity（Blender） | `blender/panorama.py` の docstring、`panorama-v1/report.json` |
| 看板の画像 `sign-megastage.png`・`sign-nova.png`（`blender/signage.py`） | Antigravity（Blender） | `content/megastage/images/signage/README.md` |
| 断片への変換・材質・配置・反映・撮影 | Claude Code | この節 |

### 材質

- パノラマの 4 枚: `FrooxEngine.UnlitMaterial`（`BlendMode` = `Cutout`、`AlphaCutoff` = 0.5、`Sidedness` = `Double`）。屋根の上とトラスの隙間を切り抜く
- 看板の 2 種: `UnlitMaterial`（`BlendMode` = `Opaque`、`Sidedness` = `Double`）。画像のアルファは全面 255 で、文字の発光のにじみは画像に描いてある
- 夜空: `FrooxEngine.Projection360Material`（`Projection` = `View`、`Sidedness` = `Double`）。既定の `Sidedness` = `Back` では skybox が描かれない（[world-setup.md の「夜空の材質の `Sidedness`」](world-setup.md#夜空の材質の-sidedness)）
- テクスチャ: `FrooxEngine.StaticTexture2D`。パノラマと看板は `WrapModeU/V` = `Clamp`、`MipMaps` = true。夜空は `WrapModeU` = `Repeat`（左右の端が一周してつながる）、`WrapModeV` = `Clamp`
- 光と影は画像の中に描き、照明は受けない（試作と同じ）
- 1 つの Slot に同じ型の Component を 2 つ置かない（`APPLY_COMPONENT_IDENTITY_RISK`。試作の[材質](#材質)）。パノラマは層と半周ごと、看板は画像ごとに Slot を分け、それぞれにテクスチャと材質を 1 つずつ置いた。夜空はテクスチャ・材質・`Skybox` の型が違うので、1 つの Slot `night-sky` にまとめた

### 後の子が使う名前

照明（子キー `show-lighting`）が明るさを変えるときに使う。名前の形は変えない。

| もの | key | 内容 |
|---|---|---|
| パノラマの材質の Slot | `pano-<層>-<半周>-mat` | `<層>` は `stand`・`city`、`<半周>` は `n`・`s`。4 つ。Slot `pano-materials` の下にある |
| パノラマのテクスチャと材質 | `pano-<層>-<半周>-tex`・`pano-<層>-<半周>-unlit` | `StaticTexture2D` と `UnlitMaterial`。同じ層と半周の `-mat` の Slot にある |
| 看板の材質の Slot | `sign-megastage-mat`・`sign-nova-mat` | Slot `signage-materials` の下にある |
| 看板のテクスチャと材質 | `sign-megastage-tex`・`sign-megastage-unlit`、`sign-nova-tex`・`sign-nova-unlit` | 北・南の板が `sign-megastage-unlit` を、東・西の板が `sign-nova-unlit` を共有する |
| 夜空 | Slot `night-sky`、`night-sky-tex`・`night-sky-mat`・`night-sky-skybox` | `StaticTexture2D`・`Projection360Material`・`Skybox` |
| パノラマと看板の実体 | Slot `pano-layers` | prototype `pano` を置いたもの。子の object 8 つの key は `pano-layers-object_<名前>_<8 桁の 16 進数>` |

- 明るさを変えるときは、`UnlitMaterial` の `TintColor`、`Projection360Material` の `Exposure`（既定 1）と `Tint` を使う。どれも今は宣言に書いていない（既定値）
  - 見える夜の空は `night-sky-mat` で変える。`Root/Skybox` の `ProceduralSkyMaterial` は夜空を有効にした後は見えない空で、変えても見た目は変わらない
  - 夜空の材質を変えても、環境光は描き直されない。変えた後は [world-setup.md の「環境光の描き直し」](world-setup.md#環境光の描き直し) の手順で環境光を描き直す
- object の Slot の key は書き出しの名前（`object_<名前>_<8 桁の 16 進数>`）から作るので、書き出し直すと変わることがある。後の子は object の Slot ではなく、材質の Component の key を使う
- Slot `pano-layers` の原点は会場の中心（0, 0, 0）で、回転は無い

### 断片への変換

```bash
uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/panorama-v1 --prefix pano --prototype --material PanoStandN=pano-stand-n-unlit --material PanoStandS=pano-stand-s-unlit --material PanoCityN=pano-city-n-unlit --material PanoCityS=pano-city-s-unlit --material SignMegastage=sign-megastage-unlit --material SignNova=sign-nova-unlit --relative-report
```

- 書き出しの材質 6 つ（定数色の `PBS_Metallic`）をすべて宣言の材質に差し替えたので、`pano-providers` は中身の無い Slot になる（試作の[材質](#材質)の `--material` の説明のとおり、害は無い）
- `venue.json` の `panorama` が prototype `pano` を `pano-layers` として 1 回置く。asset の `source` は `main.json` からの相対パスで書く

### 反映と撮影

- 反映前の diff は、作成 67（asset 15・Slot 19・Component 33）、更新 0、削除 30。apply（`--prune --yes`）の後の diff は 0 件
- `--prune` で消したもの: 上段スタンドの段（`upper-1`〜`upper-4`）と屋根の縁（`roof-edge`）の灰色の箱、目印の板 16 枚（`marker-170-*`・`marker-600-*`）、その材質の Slot 4 つ（`stand-mat-slot`・`roof-mat-slot`・`marker-170-mat-slot`・`marker-600-mat-slot`）、試作の材質の Slot（`pano-stand-materials`・`pano-city-materials`）、夜空の Slot（`sky-proto`）、試作のパノラマの実体（`pano-proto-n`）、試作の断片の `pano-proto-providers`。消した Slot 30 の中に、Slot 52・Component 89（それぞれ 30 の Slot 自身を含む）があった
- state に残った asset の記録は 7 件: 試作のパノラマと夜空の `pano-stand-proto`・`pano-city-proto`・`night-sky-proto`・`pano-proto-mesh_PanoCityProto_663528ba`・`pano-proto-mesh_PanoStandProto_c5d9ca96` と、近景のときから残る `crowd-atlas-proto`・`crowd-proto-mesh_CrowdProtoN_6a6294ac`。`--prune` は asset の記録を消さない（近景の[反映と撮影](#反映と撮影)と同じ）。これを参照していた Component は Slot ごと消え、apply の後の diff は 0 件
- 撮影: `resoloop capture content/main.json --camera <名前> --output artifacts/layers-far-<名前>.jpg`（10 個のカメラ）。ステージの外は、追跡外の撮影用の文書（`artifacts/flyout-cameras-far.json`、カメラだけを書いたもの）で、南の外の上空（`[0, 150, -250]`）と、北のスタンドの層の外側（`[0, 30, 130]`、北の外景を向く）から撮った
- 撮影の時点では夜空の `Skybox` は有効でなく、空はワールドの既定の空（`ProceduralSkyMaterial`。青灰色で、北の地平線に太陽の光がある）だった。夜の会場に対して空だけが明るい。夜空を有効にした後の記録は [world-setup.md の「夜空の有効化（2026-12-03）」](world-setup.md#夜空の有効化2026-12-03)
- 灰色の箱と目印は、どのカメラからも見えない。パノラマは 2 層とも貼られ、屋根の上とトラスの隙間はきれいに切り抜かれる。白・無地・四角い縁・背景の色は見えない
- 看板は 4 枚とも、中から見て左右反転せずに読め、`◎` も欠けない。看板は下段スタンドの背の壁の上に収まり、浮いては見えない。`edge-*` からは、看板の下の端が下段スタンドの最後列の観客の頭にわずかに隠れる
- `center` からは、北の中央に上段スタンドの正面と看板があり、北西の屋根越しにモスクのドームと尖塔が見える。北の半周は試作と同じ見た目
- 北と南の半周の継ぎ目（`edge-e`・`edge-w` の画面の中央）で、屋根のトラスと客席はつながって見える。西の継ぎ目では、屋根の LED の帯の色が南側でシアン、北側でマゼンタに分かれる。帯が区画ごとに描かれているので、区画ごとの照明の違いとして受け入れた
- 上段スタンドの層の下の端は下段スタンドの最後列の向こうに隠れ、継ぎ目に空や隙間は見えない
- `corner-nw` からは、モスクの尖塔の先だけが屋根越しに見え、ドームは屋根に隠れる。`center` より屋根（r 114.5 m）に近い位置から見た視差で、実際の配置どおりの見え方。`corner-*` で遠景が不自然にゆがんで見えることは無い
- ステージの外（飛行で出たとき）: 会場は閉じた輪に見え、欠けや崩れは無い。上段スタンドの円筒は両面表示のため、外側の面に内側の絵が裏から映る。会場と外景の間には地面が無く（地面の板はアリーナの 140 m 四方だけ）、空の地平線より下の暗い色が見える。どちらも受け入れた。北の外景は、左（北西）にモスク、地平線に沿って低い街並みの窓明かり、中央に湖の切れ目、北東に観覧車が見える

### 使われなくなったもの

- `content/main.json` の prototype `board` は、目印の板を消したので使われなくなった（残してある）。`ring` も、`truss-frame`（トラスの仮の箱）を消したので今は使われていない（残してある）

### 資源

| 項目 | 値 |
|---|---|
| パノラマと看板（`panorama-v1`） | 三角形 1,632（円筒 4 つで 1,440、看板 4 枚で 192）、頂点 1,648、mesh 8、draw sections 8、材質 6。警告なし |
| 材質 | `UnlitMaterial` 6（パノラマ 4・看板 2）、`Projection360Material` 1 |
| `pano-stand-n`・`pano-stand-s` | 各 4096 × 512、約 10.7 MiB（RGBA8、ミップ込み） |
| `pano-city-n`・`pano-city-s` | 各 4096 × 1024、約 21.3 MiB |
| `night-sky` | 4096 × 2048、約 42.7 MiB（画像は RGB だが RGBA8 として数えた。ミップ込み） |
| `sign-megastage` | 2048 × 256、約 2.7 MiB |
| `sign-nova` | 1024 × 256、約 1.3 MiB |
| 遠景のテクスチャの合計 | 約 110.7 MiB |
| 会場のテクスチャの合計 | 約 153.7 MiB（近景の 43.0 と遠景の 110.7。パノラマ・夜空の試作の 42.7 は使わなくなった） |

- 推定メモリは、幅 × 高さ × 4 バイト × 4/3（ミップの分）で数えた

## ムービングライトの部品（movinghead-v2）

照明の演出（子キー `show-lighting`）でヨークを左右に、ヘッドを上下に回せるよう、試作の `movinghead-v1`（1 つにつながった mesh）を台座・ヨーク・ヘッドの 3 部品に分け、階層を保った bundle `content/megastage/bundles/movinghead-v2/` にした。`movinghead-v1` は消した。元の形は `movinghead` の attempt 1（`assets/local/meshy/movinghead/a1`）のままで、Meshy では作り直していない。

### 作り方

元の glb は 1 つにつながった mesh なので、スクリプト `blender/meshy_parts.py` で切り分ける。同じ入力と同じ引数で実行すると同じ結果になる（mesh の tangent だけ、Blender の浮動小数点の揺れで 1.8 × 10^-7 違うことがある）。すべて studio worktree の root で実行する。

```bash
# 1. glb とテクスチャを .blend に取り込む（高さ 0.9 m に合わせる）
resoloop blender run blender/meshy_import.py \
    --arg=--glb --arg=assets/local/meshy/movinghead/a1/model.glb \
    --arg=--textures --arg=assets/local/meshy/movinghead/a1 \
    --arg=--size --arg=0.6,0.9,0.6 \
    --arg=--output --arg=blender/local/movinghead-v2-import.blend \
    --arg=--name --arg=MovingHead \
    --json

# 2. 部品に切り分ける
resoloop blender run blender/meshy_parts.py --blend blender/local/movinghead-v2-import.blend \
    --arg=--output --arg=blender/local/movinghead-v2.blend \
    --arg=--pan-cut --arg=0.230 --arg=--tilt-cut --arg=0.212 --arg=--tilt-above --arg=0.47 \
    --arg=--texture-size --arg=1024 --json

# 3. 階層を保って書き出す
resoloop blender export blender/local/movinghead-v2.blend \
    --output content/megastage/bundles/movinghead-v2 \
    --name MovingHead --parent KisarazuMegaStage \
    --preserve-hierarchy --pack-pbr --json

# 4. 断片にする
uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/movinghead-v2 \
    --prefix movinghead --prototype \
    --part-key 'Base|Yoke|Head' \
    --rotation-param Yoke=yoke-rotation --rotation-param Head=head-rotation \
    --unmanaged-rotation Yoke --unmanaged-rotation Head \
    --children-param Head=head-children \
    --relative-report
```

- 手順 1 の `meshy_import.py` の引数は、`blender/meshy_import.py` の docstring の例と同じ。奥行きは目標の 0.6 m より 30% 大きい 0.781 m になり、警告が 1 件出る（そのまま受け入れた）
- 手順 2 の値の求め方: 3 つとも、取り込んだ mesh の断面を測って決めた（Blender の座標、z が上）。`--pan-cut` は首の円筒の中ほどの高さ 0.230 m。台座の上面（0.21 m）より 2 cm 上で、首の断面の高さにあたる。`--tilt-cut` はハブ（ヘッドとヨークの腕の境目）の x 座標 0.212 m で、左右とも ±0.212 m で切る。`--tilt-above` 0.47 は、この z より上の面だけをハブの面として切る下限で、ヨークの横棒（上面の高さ 0.332 m）を切らないための値。別の機材に使うときは、断面を測り直して決める
- 手順 3 の `--preserve-hierarchy` を付けないと、部品の階層と支点（Slot の原点）が失われる。bundle の `report.json` は `preserveHierarchy: true`、`providerLayout: slots`
- 手順 4 の `--part-key` と `--rotation-param` は、`scripts/bundle_fragment.py` に足した引数（既存の引数と、付けないときの出力は変えていない）。`--part-key REGEX` は、名前が REGEX に完全に一致する Slot の key を prototype の中で `${key}-<名前>` にする。`--rotation-param NAME=PARAM` は、その名前の Slot の `rotation` を `${PARAM}` にする。`--name-key` は名前をそのまま key にして `${key}-` を付けないため、prototype を複数回置けず、この bundle には使えない
- 手順 4 の `--unmanaged-rotation` と `--children-param` は、`show-lighting` で `scripts/bundle_fragment.py` に足した引数（既存の引数と、付けないときの出力は変えていない。付けずに実行した出力が、足す前の `fragment.json` と同じになることを確かめた）。`--unmanaged-rotation NAME` は、その名前の Slot に、回転以外の宣言した transform（`position`・`scale`）を `managedFields` として付ける。宣言の回転は断片に残り、作るときの初期値になる。apply は以後その回転を書かないので、native の driver や ProtoFlux が回転を駆動しても diff に出ない。`--children-param NAME=PARAM` は、その名前の Slot の子を `${PARAM}` にし、`$prototype` の行ごとに `$with` の PARAM で子の配列（`$prototype` の行を含めてよい。無ければ空の配列）を渡せるようにする。理由と確かめた結果は[照明の演出（show-lighting）](#照明の演出show-lighting)の「駆動と宣言の管理」

### 切り分けの方法

- 首（台座とヨークの境目）は、z = 0.230 m の水平面で切る。切り口は、半径約 107.6 mm の円筒（上下の形の中を通る管）の断面になる
- ハブ（ヘッドとヨークの腕の境目）は、x = ±0.212 m の垂直面で切る。切り口は、半径約 107.4 mm の円の断面（左右で中心が 2.6 mm ずれる）。ヨークの腕の側の三日月形のつばと、ヘッドの側壁は、円の外に最大 39〜40 mm 張り出す。この張り出しは円に移さず、元の形のまま残す
- 各断面を円に最小二乗で当てはめ（外れた点を除く）、円から 4 mm 以内の切り口の頂点を円の上へ移す（移した量は最大 4 mm 弱）。回したときに両側の切り口が同じ円の上で接し続ける。左右のハブの中心は平均して 1 本の軸にした
- 切った面を、位置で溶接した面のつながり（切り口はまたがない）で部品に分ける。首より下は `Base`、左右のハブの面の間にあるものは `Head`、残りは `Yoke`。分け方が前提に合わないとき（切り口に接する面が両側にまたがる、部品の本体が複数ある、一番大きいつながりが `Head` でない など）は、スクリプトが .blend を書かずに止まる
- 開いた断面は、平らな面でふさぐ。両側のふたは同じ平面に背中合わせで重なり、管の中に隠れて外から見えない。ふたの UV は切り口の輪の中で base color が一番暗い画素の 1 点にした。元の custom normal は切った後に戻し、ふたは面の法線にする
- 回転 0 のときにヘッドがヨークと台座に当たらないこと、ヘッドを 45° 傾けるまでに当たらないこと（傾きの範囲の検査）、ヘッドの長軸が前（−Y）から 45° 以内であること（レンズの向きの前提）も、スクリプトが止まる条件にした。傾きの範囲の走査では、各角度でヘッドの最低点が首の切り口より上にあることも確かめ、下に出れば止まる。首振りは高さを変えないので、`Base` が首の下、`Yoke` が首の上にあり、傾けても `Head` が首の切り口より上にあれば当たらない
- テクスチャは 2048 × 2048 を 1024 × 1024 に縮小して pack し直した。ORM は、試作と同じ R = metallic、G = 1、B = 0、A = smoothness

### 後の子が使う名前

照明（子キー `show-lighting`）と、機材を並べる子（`props-rig` など）が使う。`show-lighting` は駆動用の Slot を挟まず、`Yoke`・`Head` の回転を apply の管理から外して受け口の driver で駆動する形にした。prototype の形は変わらず、`$with` の引数に `head-children` を足した（[照明の演出（show-lighting）](#照明の演出show-lighting)の「駆動と宣言の管理」）。

| もの | 内容 |
|---|---|
| prototype | `movinghead`。root → `Base` → `Yoke` → `Head` の Slot（ヨークは台座の子、ヘッドはヨークの子）。root に `FrooxEngine.ObjectRoot` を付けた |
| 部品の Slot の key | `${key}-Base`・`${key}-Yoke`・`${key}-Head`。`$with` の `key` が `movinghead-0` なら `movinghead-0-Yoke`。書き出し直して hash が変わっても key は変わらない。Component の key は `${key}-mesh_Yoke_10f07a37` のように書き出しの key のまま |
| 引数（Yoke の回転） | `yoke-rotation`: 四元数 [x, y, z, w]。`Yoke` の `rotation` |
| 引数（Head の回転） | `head-rotation`: 四元数 [x, y, z, w]。`Head` の `rotation` |
| 引数（Head の子） | `head-children`: `Head` の子の配列。`rig.json` は光の筋（prototype `beam`）を 1 つ渡す（[照明の演出（show-lighting）](#照明の演出show-lighting)） |
| そのほかの引数 | `key`・`name`・`position`・`rotation`（root。置く位置と向き） |
| asset と材質の key | prefix `movinghead-`。provider は 1 組だけ（`movinghead-providers`）で、3 部品が材質 1 つを共有する |
| レンズの中心 | `Head` の局所座標で (0.0001, 0.1365, −0.3971) m（Resonite の座標。Blender の局所座標では (0.0001, −0.3971, 0.1365)）。ヘッドの長軸の向きで先端から 15 mm 以内にある前面の縁の頂点を、縁の面に投影した範囲の中心。光の筋の根元を置くのに使う。`meshy_parts.py` の summary の `lens_centre_in_head_resonite_m` |
| 首を振ったときに届く半径 | 首振りの軸からの水平の距離の最大。`Head` 0.466 m（φ −58°〜+85° を 1° ごとに調べた最大で、φ = −36° のとき。φ −55°〜+80° でも同じ）、`Yoke` 0.314 m、`Base` 0.347 m（台座は回らない。軸の周りに占める範囲）。トラスとの距離や機材の間隔を決めるのに使う。summary の `pan_reach_radius_m` |

- **`yoke-rotation`・`head-rotation` に既定値は無い。** `$prototype` の行ごとに渡す。渡し忘れると validate が `APPLY_PARAMETER_NOT_FOUND` で止まる。文書の `parameters` に既定値を置くこともできるが、include をまたいで 1 つの名前空間を共有するので使っていない（`$with` の名前の書き間違いが、既定値で通ってしまう）
- 回転の軸と向き（Resonite の座標。ヨークは Y 軸の周り、ヘッドは X 軸の周り）:
  - ヨーク: `yoke-rotation` = [0, sin(β/2), 0, cos(β/2)]。β > 0 でレンズが −Z から −X へ回る（上から見て時計回り）
  - ヘッド: `head-rotation` = [sin(φ/2), 0, 0, cos(φ/2)]。φ > 0 でレンズが上がる
  - Blender で同じ向きに回すと符号が反対になる（Blender の z 軸の周りに +30° → Resonite の `rotation` は [0, −0.2588, 0, 0.9659]）。座標の対応 (x, z, y) が鏡映のため。書き出した `model.apply.json` の値で確かめた
- 支点（Resonite の座標）:
  - `Yoke`: root の下の (0, 0.230, 0)。首の断面の高さで、首振りの軸の上
  - `Head`: 親の `Yoke` からの位置が [−0.0000636, 0.400613, −0.013110]（root から見て (−0.00006, 0.63061, −0.01311)）。左右のハブの中心の中点
  - 傾きの軸は、首振りの軸よりレンズの側（−Z）に 13.1 mm ずれている。Meshy の形に合わせたためで、首を振るとヘッドの中心が半径 13 mm の円を描く。見た目にはほぼ分からない
- 回転 0 のレンズの向き: 前面の縁の面の法線が [−0.00337, 0.23963, −0.97086]（ほぼ −Z で、仰角 13.9°）。レンズは水平より 13.9° 上を向いている。水平にするなら `head-rotation` = [−0.12070, 0, 0, 0.99269]（φ = −13.9°）
- 傾きの範囲: `head-rotation` の φ は **−55°〜+80°**（レンズの仰角では −41.1°〜+93.9°）。部品が当たらない範囲は −58°〜+85° で、端の 3° と 5° を余裕として外した。端での最小のすき間は、−55° で 25.4 mm、+80° で 22.9 mm。首振り（β）は全周で台座に当たらない。ヘッドの最低点は、φ −55°〜+80° で 0.281 m（首の切り口 0.230 m より 5.1 cm 上）、当たらない範囲 −58°〜+85° で 0.268 m（3.8 cm 上。summary の `head_lowest_in_free_range`）。高さは root からの値
- 行の形は、`content/megastage/rig.json` のムービングライト 32 行を見る（試作の 3 行は消した。下の「試作の配置とカメラ」）。含める断片は `bundles/movinghead-v2/fragment.json`。`$prototype` は `movinghead` で、`$with` には `key`・`name`・`position`・`rotation`（root の位置と向き）と `yoke-rotation`・`head-rotation`・`head-children` の 7 つを渡す（`head-children` は `show-lighting` で足した）

### 試作の配置とカメラ

`content/megastage/props.json` に、ステージの北東の角に 3 台置いた（本配置の key `movinghead-<i>` と衝突しない `movinghead-sample-<pose>` にした）。どれも root の位置は y = 1.8 m（床の上面）、z = 34.5 m（壁の内側の面 37.2 m から 2.7 m 内側）、root の回転は 0。

| key | 名前 | 位置 x | ヨーク β | ヘッド φ |
|---|---|---|---|---|
| `movinghead-sample-rest` | `MovingHead (sample, rest)` | 34.5 | 0° | 0° |
| `movinghead-sample-up` | `MovingHead (sample, up)` | 33.0 | +45°（`[0, 0.38268343, 0, 0.92387953]`） | +45°（`[0.38268343, 0, 0, 0.92387953]`） |
| `movinghead-sample-down` | `MovingHead (sample, down)` | 31.5 | −45°（`[0, -0.38268343, 0, 0.92387953]`） | −45°（`[-0.38268343, 0, 0, 0.92387953]`） |

撮影のカメラは `content/main.json` の `cameras` の `closeup-sample-<pose>-<view>` の 9 つ（`pose` は `rest`・`up`・`down`、`view` は `front`・`diag`・`back`）。どれも、試作の中心（x = 試作の位置、y = 2.25 m、z = 34.5 m）を向き、`fieldOfView` 60・1280 × 720。

| view | 位置（試作の位置 x に対して） | 狙い |
|---|---|---|
| `front` | (x, 2.7, 32.5)（試作の 2 m 手前、−Z の側） | レンズの側（回転 0 でレンズは −Z を向く） |
| `diag` | (x + 1.2, 3.0, 33.3)（斜め上） | 斜め上から、ヨークとヘッドの重なり |
| `back` | (x, 2.9, 36.5)（試作の 2 m 後ろ。壁の内側の面 37.2 m の内側） | ヘッドの後ろの開いた部分 |

試作の 3 台とカメラ 9 つは、`props-rig` で消した。本配置は[トラス・ビジョンの枠と機材の配置（props-rig）](#トラスビジョンの枠と機材の配置props-rig)。

### 反映と撮影

- 反映前の diff は、作成 42（asset 6・Slot 12・Component 24）、更新 0、削除 1（`Props/MovingHead`（`movinghead-0`）の Slot 1 つ。管理下の Slot 2 つと Component 4 つを含む）。すべて `KisarazuMegaStage/Props` の下で、`Root`・`Venue`・`Stage`・`Root/Skybox` は出なかった。試作のときの `movinghead-providers` の Slot と材質・テクスチャの provider は、`movinghead-v2` と key が同じなので消えずにそのまま使われた。apply（`--prune --yes`）は Slot 12・Component 24・asset 6 を作り、Slot 1 を消し、Component 3 を更新した（`componentsUpdated: 3`）。`movinghead-v2` のテクスチャ 3 枚の asset の key は試作と同じ（key の hash は元のテクスチャの名前から作られる）で、中身が 1024 × 1024 に替わったため、asset を読み込み直し、provider のテクスチャの Component 3 つを更新した。`movinghead-providers` の Slot が消えずに残ったのも同じ理由である。apply の後の diff は 0 件
- `--prune` は、state にある asset の記録を消さない。試作の mesh の記録 `movinghead-mesh_MovingHead_4c6e4fb7` が state に残る（これを参照していた Component は Slot ごと消えた）。テクスチャの asset の key は `movinghead-v2` と同じなので、取り込み直した
- 撮影: `resoloop capture content/main.json --camera <名前> --output artifacts/props-movinghead-<名前>.jpg`（9 つのカメラと `corner-ne`）。画像は Git に入れない
- 照明付きの撮影: 夜の環境光だけの撮影は全体がほぼ黒だったので、宣言の外に一時的な点光源を置いて 9 つのカメラを撮り直し、`artifacts/props-movinghead-lit-<名前>.jpg` に保存した。光源は `Root` の直下の Slot（位置 (33, 4, 32.5)）に `FrooxEngine.Light`（`LightType` = `Point`、白、`Intensity` = 2、`Range` = 8）を 1 つ付けたもの。撮影の後に Slot ごと消し、apply の後と同じく diff は 0 件のまま
  - 首とハブ: 9 枚のどれでも、切り口の面・すき間・めり込みは見えない。ハブの円板は腕の側とヘッドの側壁が連続して見え、首は台座からヨークまで境目の線だけが見える。ヨークを ±45°、ヘッドを ±45° 回した `up`・`down` でも同じ
  - ヘッドの後ろの開いた部分: `back` で見える。`up` の `back` の左の試作と `down` の `back` の中央の試作では、ヘッドの後ろが空洞になり、中に平らな部品の面が見える。回転 0 の `back` では、暗い凹みが見える程度。切り分けの不具合ではなく Meshy の元の形。作り直すかどうかは下の「後の子に持ち越すこと」に書いた
  - ヨークの細い割れ目: 照明付きでも見えなかった
  - 材質: 本体は暗い灰色の金属で、レンズは同心円の反射面として写る。側面の文字と通風口、台座の表示窓とボタンが読める。白飛びは無く、1024 に縮小した影響によるぼやけも見えない
- 所見（環境光だけの撮影。全体がとても暗い。試作のときと同じ）:
  - 首とハブ: 9 枚のどれでも、切り口の面・すき間・めり込みは見えない。ヨークを ±45°、ヘッドを ±45° 回した試作でも、台座・ヨーク・ヘッドは離れず、境目で面が欠けない
  - ヘッドの後ろの開いた部分とヨークの細い割れ目（Meshy の元の形）: `back` で、ヘッドの後ろに格子状の凹凸と内側の部品が見える。暗いので目立たない。`up`・`down` の `back` でも、回した姿勢で後ろの形が見えるが、暗い影に埋もれる。ヨークの割れ目は、この暗さと距離では見えなかった
  - テクスチャと ORM: 1024 に縮小しても、レンズの同心円・本体の凹凸・側面の文字が読め、ぼやけは見えない。ORM（G = 1、B = 0）の見え方は試作と同じで、金属の反射がほとんど出ず、全体が暗い灰色から黒。一時的な点光源での撮り直し（上の「照明付きの撮影」）で、材質が読め、白飛びが無いことは確かめた。実際の照明（`show-lighting`）を入れた後に、見え方を確かめ直す
  - `corner-ne`: 会場は壊れていない。観客・スタンド・屋根・看板・夜空が揃って写る。試作の 3 台はこのカメラには写っていない
  - 撮影のカメラが隣の試作に視線を遮られる所は無く、`rest` の `front` に `up` の試作（左）、`up` の `front` に左右の試作が写る

### 資源

`report.json` の値。

| 項目 | `movinghead-v2` | 試作 `movinghead-v1` |
|---|---|---|
| 三角形 | 20,751（`Base` 6,319・`Yoke` 3,419・`Head` 11,013） | 19,559 |
| 頂点 | 33,376（`Base` 10,908・`Yoke` 4,863・`Head` 17,605） | 31,523 |
| 材質 | 1（`PBS_Metallic`、3 部品で共有） | 1 |
| draw section | 3 | 1 |
| テクスチャ | base color・ORM・normal の 3 枚、各 1024 × 1024 | 各 2048 × 2048 |
| テクスチャの推定メモリ（RGBA8、ミップ込み） | 1 枚 5,592,406 B、3 枚で 16,777,218 B（約 16.0 MiB） | 67,108,866 B（約 64.0 MiB） |
| ファイル（1 MB = 10^6 B） | mesh は `Head` 6.13 MB・`Base` 3.79 MB・`Yoke` 1.65 MB（JSON）、bundle 全体 14.23 MB | 20.36 MB（mesh 11.02 MB） |
| 警告 | なし | なし |

- 32 台のときの合計: 三角形 約 66 万（20,751 × 32 = 664,032）、draw section 96。テクスチャと mesh の asset は共有なので、32 台でもテクスチャは約 16.0 MiB のまま。1 台ごとに増えるのは、Slot 4 つ（root・`Base`・`Yoke`・`Head`）と Component 8 つ
- 推定メモリは、幅 × 高さ × 4 バイト × 4/3（ミップの分）で数えた

### 後の子に持ち越すこと

- **レンズを真下に向けられない**: 傾きの範囲はレンズの仰角で −41°〜+94°。下向きの演出や、トラスへ逆さに吊る配置では、root の `rotation` で器具ごと逆さにして使う。そのとき φ の上下の意味が入れ替わる。範囲は `props-rig`・`show-lighting` で決める
- **回転は宣言で持つ**（`show-lighting` で、回転を apply の管理から外し、受け口の driver で駆動する形にした。[照明の演出（show-lighting）](#照明の演出show-lighting)の「駆動と宣言の管理」。以下は決める前の記録）: `Yoke`・`Head` の `rotation` は `$with` の値で宣言されるので、apply のたびにその値に戻る。`show-lighting` が実行時に回転を動かす設計では、宣言の値と動かす値の関係（動かす Slot を分ける、宣言から外す など）を決める。同梱スキル `.agents/skills/resonite-blender/SKILL.md` は、`--preserve-hierarchy` の段落で、native driver で駆動する Slot の transform を apply のたびに管理せず、必要なら固定の配置用の Slot を駆動する Slot の上に置くよう勧め、次の段落で、駆動先の参照を `$slot-member:<駆動する Slot の key>.Rotation` で書くとしている。駆動用の Slot を挟むと、prototype の形と `$with` の引数が変わり、`props-rig` が書く `$prototype` の行も直すことになる。`props-rig` は、駆動用の Slot を挟まずに `$with` の形のまま 32 台を置いた（[トラス・ビジョンの枠と機材の配置（props-rig）](#トラスビジョンの枠と機材の配置props-rig)の「後の子が使う名前」）。`show-lighting` も駆動用の Slot を挟まなかったので、`rig.json` の 32 行は、`$with` に `head-children` を足しただけで、位置と向きの値は変えていない
- **32 台の負荷**: 1 台 20,751 三角形・draw section 3。32 台で約 66 万三角形・96 の描画単位になる。`props-rig` で負荷を測る
- **ヘッドの後ろの開いた部分**: `props-rig` の撮影（トラスの上空約 20 m）で目立てば、Meshy で作り直す（`movinghead` の作り直しの残り 2 回）

## ステージの機材（Meshy、`<id>-v1`）

ステージのまわりに置く機材 12 件を Meshy で作り、1 件ずつ bundle `content/megastage/bundles/<id>-v1/` に書き出して断片にした（`<id>` は `assets/meshy/models.json` の `id`）。どれも 1 つにつながった mesh のままで、部品に分けていない。ワールドには子キー `props-rig` で置いた（[トラス・ビジョンの枠と機材の配置（props-rig）](#トラスビジョンの枠と機材の配置props-rig)）。実機（Resonite）では見ておらず、見た目は Blender の描画だけで確かめた。

### 機材の一覧と消費

| id | 用途 | 採った試行 | 試行の数 | 消費（クレジット） |
|---|---|---|---|---|
| `line-array` | ステージの横に吊るラインアレイのスピーカー（[スピーカー（speakers）](#スピーカーspeakers)で `line-array-large` に替え、bundle `line-array-v1` は消した） | a1 | 1 | 30 |
| `subwoofer` | ステージの前に並べるサブウーファー（[スピーカー（speakers）](#スピーカーspeakers)で `subwoofer-large` に替え、bundle `subwoofer-v1` は消した） | a1 | 1 | 30 |
| `stage-monitor` | ステージの床に置く足元のモニタースピーカー | a2 | 2 | 60 |
| `mixing-console` | ステージの角の操作卓。UIX の操作パネルを載せる | a1 | 1 | 30 |
| `mic-stand` | ステージの中央のボーカルのマイクスタンド | a1 | 1 | 30 |
| `co2-jet` | ステージの縁の CO2 ジェット | a1 | 1 | 30 |
| `flame-unit` | ステージの縁の炎の演出機 | a1 | 1 | 30 |
| `spark-machine` | ステージの縁のコールドスパーク | a1 | 1 | 30 |
| `fog-machine` | ステージの床のヘイズマシン | a1 | 1 | 30 |
| `security-drone` | アリーナの上を飛ぶ警備ドローン | a1 | 1 | 30 |
| `holo-projector` | ステージのホログラム投影機の台 | a1 | 1 | 30 |
| `broadcast-camera` | ステージの縁の三脚付きの中継カメラ | a1 | 1 | 30 |
| 合計 | | | 13 | 390 |

- 1 回の試行は preview 20 + refine 10 = 30 クレジット（`meshy-7.1`）。13 試行とも preview と refine が `SUCCEEDED` になり、失敗（`FAILED`・`CANCELED`）と `sync` の案内は一度も出なかった。`fetch` は 13 試行とも 5 つのファイルをそろえた
- `stage-monitor` は、1 回目の前面の網がとげ状の三角形の凹凸で崩れたので、プロンプトの網の指定を「平らな穴あきの黒い金属の網」に直して 2 回目を作った。2 回目も平らにはならなかったが、凹凸が浅く丸いので 2 回目を採った（下の「見た目の所見」）。3 回目は作っていない
- 照合: `balance` は 2,590 から 2,200 に 390 減り、台帳の 13 試行の `consumed_credits` の合計 390 と一致した。生成のたびに `plan` と `balance` を読み、1 試行ごとに累計が 30 増えて `balance` が 30 減ったことも確かめた
- 台帳の累計（`plan`）は、ムービングライトの 30 を含めて 420。目標 1,500・上限 2,000 の内に収まる

### 作り方

すべて studio worktree の root で実行する。`mixing-console` はテクスチャを 2048 × 2048 のまま使い、ほかの 11 件は 1024 × 1024 に縮小する。縮小した PNG は Git の追跡外の `assets/local/meshy/<id>/a<n>/1024/` に書き、`blender/meshy_import.py` の引数と出力の形は変えていない。`mixing-console` のテクスチャには実在のメーカーのロゴと機種名に読める表記があったので、手順 2 でその場所を周りの色で塗り、Git の追跡外の `assets/local/meshy/mixing-console/a1/clean/` に書いてから取り込む（Meshy は使っていない）。

ブロックは全体をサブシェルにして `set -euo pipefail` で動かすので、どれかのコマンドが 0 以外で終わると、そこで止まり、後の validate・断片と次の機材へは進まない（対話の zsh に貼っても端末は閉じない）。`resoloop blender run`・`export`・`validate` は、失敗のとき 0 以外を返す。止めるのは、取り込みが失敗しても `blender/local/<id>-v1.blend` には前の実行の .blend が残り、そのまま書き出すと古い中身の bundle が成功として出るため。

書き出し直すときは、ブロックの前に、書き出し直す機材の bundle を `git rm -r -q content/megastage/bundles/<id>-v1`（`-f` は付けない）で消し、手順 3 の行をその機材の行だけにして実行する。bundle が残っていると、`resoloop blender export` が書き出し先を拒否し、ブロックはそこで止まる（bundle がある状態で `co2-jet` の行だけで実行して確かめた。取り込みの後に `export` が終了コード 6 で止まり、validate と断片は動かず、bundle は変わらなかった）。

```bash
(
set -euo pipefail

# 1. テクスチャを 1024 × 1024 に縮小する（mixing-console を除く 11 件）
uv run --no-project --with pillow==12.3.0 python -I -c '
import sys
from pathlib import Path
from PIL import Image
for d in map(Path, sys.argv[1:]):
    (d / "1024").mkdir(exist_ok=True)
    for n in ("base_color", "metallic", "roughness", "normal"):
        Image.open(d / f"{n}.png").resize((1024, 1024), Image.Resampling.LANCZOS).save(d / "1024" / f"{n}.png")
' assets/local/meshy/{line-array,subwoofer,mic-stand,co2-jet,flame-unit,spark-machine,fog-machine,security-drone,holo-projector,broadcast-camera}/a1 \
  assets/local/meshy/stage-monitor/a2

# 2. mixing-console のテクスチャの表記を塗り、4 枚を clean/ に書く
uv run --no-project --with pillow==12.3.0 python -I - assets/local/meshy/mixing-console/a1 <<'PY'
import sys
from pathlib import Path
from statistics import median_low
from PIL import Image

src = Path(sys.argv[1])
# (x0, y0, x1, y1, sides). Texture pixels, origin top left, x1 and y1 exclusive.
# sides: the sides whose 3 px ring outside the rectangle gives the fill; "<" reuses the previous fill.
RECTS = [
    (548, 816, 564, 824, "r"), (550, 824, 567, 832, "r"), (551, 832, 571, 840, "r"),
    (553, 840, 574, 848, "r"), (555, 848, 579, 856, "r"), (557, 856, 580, 864, "r"),
    (558, 864, 585, 872, "r"), (560, 872, 589, 880, "r"), (562, 880, 590, 888, "r"),
    (564, 888, 595, 896, "r"), (566, 896, 598, 904, "r"), (567, 904, 595, 912, "r"),
    (569, 912, 593, 920, "r"), (571, 920, 591, 926, "rb"),
    (1393, 1148, 1430, 1188, "ltrb"),
    (650, 470, 668, 489, "lb"), (668, 467, 688, 486, "<"), (688, 463, 700, 482, "<"),
    (700, 459, 716, 479, "trb"),
]


def ring(x0, y0, x1, y1, sides, w=3):
    pts = set()
    if "l" in sides: pts |= {(x, y) for x in range(x0 - w, x0) for y in range(y0, y1)}
    if "r" in sides: pts |= {(x, y) for x in range(x1, x1 + w) for y in range(y0, y1)}
    if "t" in sides: pts |= {(x, y) for x in range(x0, x1) for y in range(y0 - w, y0)}
    if "b" in sides: pts |= {(x, y) for x in range(x0, x1) for y in range(y1, y1 + w)}
    return [p for p in pts if not any(r[0] <= p[0] < r[2] and r[1] <= p[1] < r[3] for r in RECTS)]


(src / "clean").mkdir(exist_ok=True)
for name in ("base_color", "metallic", "roughness", "normal"):
    im = Image.open(src / f"{name}.png")
    im.load()
    out, px = im.copy(), im.load()
    for r in RECTS:
        if r[4] != "<":
            vals = [px[p] for p in ring(*r)]
            fill = median_low(vals) if im.mode == "L" else tuple(median_low(c) for c in zip(*vals))
        out.paste(fill, r[:4])
    out.save(src / "clean" / f"{name}.png")
PY

# 3. 取り込み・書き出し・validate・断片（列は id、採った試行、テクスチャのディレクトリ、size_m、名前）
while read -r id att tex size name; do
  resoloop blender run blender/meshy_import.py \
      --arg=--glb --arg=assets/local/meshy/$id/$att/model.glb \
      --arg=--textures --arg=assets/local/meshy/$id/$att/$tex \
      --arg=--size --arg=$size \
      --arg=--output --arg=blender/local/$id-v1.blend \
      --arg=--name --arg=$name --json
  resoloop blender export blender/local/$id-v1.blend \
      --output content/megastage/bundles/$id-v1 \
      --name $name --parent KisarazuMegaStage --pack-pbr --json
  resoloop validate content/megastage/bundles/$id-v1/model.apply.json --json
  uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/$id-v1 \
      --prefix $id --prototype --relative-report
done <<'EOF'
line-array a1 1024 1.3,3.6,0.9 LineArray
subwoofer a1 1024 1.2,0.6,0.8 Subwoofer
stage-monitor a2 1024 0.65,0.4,0.5 StageMonitor
mixing-console a1 clean 1.8,1.1,0.9 MixingConsole
mic-stand a1 1024 0.35,1.6,0.35 MicStand
co2-jet a1 1024 0.35,0.5,0.35 Co2Jet
flame-unit a1 1024 0.5,0.55,0.5 FlameUnit
spark-machine a1 1024 0.4,0.3,0.4 SparkMachine
fog-machine a1 1024 0.6,0.3,0.35 FogMachine
security-drone a1 1024 0.9,0.3,0.9 SecurityDrone
holo-projector a1 1024 1.0,0.8,1.0 HoloProjector
broadcast-camera a1 1024 0.8,1.6,1.0 BroadcastCamera
EOF
)
```

- 手順 3 の `line-array`・`subwoofer` の行は、消した bundle `line-array-v1`・`subwoofer-v1` を作る行（[スピーカー（speakers）](#スピーカーspeakers)で消した）。今のスピーカーの作り直し方は、その節の「作り直し方（speakers）」
- 手順 3 の `mic-stand` の行は、つかむ Component と判定（collider）を足す前の断片を作る（[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)で足した）。この行のまま実行すると、`mic-stand-v1/fragment.json` から `mic-stand-grabbable`（`FrooxEngine.Grabbable`）・`mic-stand-collider`（`FrooxEngine.BoxCollider`）と root の `managedFields` が消え、apply がマイクスタンドを宣言の位置へ戻すようになる見込み。手順 3 の後に、[つかめるマイクスタンド（lighting-presets）](#つかめるマイクスタンドlighting-presets)の「断片の作り直し方」のコマンドで `mic-stand` の断片を作り直す（コマンドと、足した引数の説明はその節にだけ書く）
- 手順 3 の `security-drone` の行は、root の位置と回転を apply の管理から外す前の断片を作る（[警備ドローン（drones）](#警備ドローンdrones)で作り直した）。この行のまま実行すると、`security-drone-v1/fragment.json` から root の `managedFields` が消え、受け口が駆動する位置と回転を宣言が管理する形に戻る見込み。手順 3 の後に、その節の「断片の作り直し方（drones）」のコマンドで `security-drone` の断片を作り直す
- 手順 1 の縮小は Lanczos。base color と normal は RGB、metallic と roughness は 1 チャンネルの灰色の PNG のまま書く。`blender/meshy_import.py` が読んだ画像に色空間を付け直す（base color は sRGB、metallic・roughness・normal は Non-Color）ので、取り込みの summary と、保存した .blend を開き直した確認の両方で、4 枚ともこの色空間になった
- 手順 2 で塗る場所は 3 か所。`RECTS` の値はテクスチャの画素（左上が原点、x1・y1 は含まない）:
  - 画面の上の帯の左端の表記（点の模様を含む）: テクスチャでは斜めに走るので、8 行ずつの矩形 14 個（x 548〜598、y 816〜926）で覆う。左隣は画面の絵なので、色は右の辺の外側からだけ取る
  - 左端の表記の続き（別の UV の島にある印）: x 1393〜1430、y 1148〜1188 の矩形 1 個
  - 画面の上の帯の右端の表記: 右上がりに傾くので、列ごとの矩形 4 個（x 650〜716、y 459〜489）で覆う。すぐ上に黒い部品の絵があるので、色は左と下の辺、右端の列は上・右・下の辺から取り、間の 2 列は左の列と同じ色にする（`<`）
- 塗る色: 矩形の外側 3 px の帯のうち `sides` に書いた辺の画素（ほかの矩形の内側は除く）から、チャンネルごとに中央値（`median_low`）を取り、矩形全体をその色で塗る。色はどれも元の画像から取る。`<` は直前の矩形の色を使うので、`<` の行は、色を取る元の矩形の直後に置く。ほかの矩形は、順番を変えても結果は変わらない。4 枚とも同じ矩形と同じ規則で塗る。normal と roughness にも同じ場所に表記の凹凸と濃淡があった。normal の塗った色は (126〜128, 126〜127, 254)（ほぼ平ら）、metallic は周りも矩形の内側も 0 なので変わらない
- 4 枚とも元の形式のまま書く（8 bit。base color と normal は RGB、metallic と roughness は 1 チャンネルの灰色）。色空間は、手順 1 の縮小と同じく、手順 3 の取り込みで付け直す
- 場所の探し方: 表記を拡大して描いた画像の、表記の範囲の画素から光線を当て、当たった三角形の UV を画素に直して、テクスチャの上の場所を求めた。そのうえで 2048 × 2048 のテクスチャ全体を 512 px ごとに 2 倍に拡大して見て、ほかに会社名・機種名に読める文字や印が無いことを確かめた（つまみ・ボタン・画面の中の小さな記号と、楕円の浅い凹みはあるが、言葉や名称とは読めない）
- 縮小した後の寸法は、書き出しの `report.json` の `textures` で確かめた（`mixing-console` は 3 枚とも 2048 × 2048、ほかの 11 件は 3 枚とも 1024 × 1024）
- 同じ結果をもう一度作れること: 手順 1 をもう一度実行すると、44 枚の PNG がバイト単位で同じになった。手順 2 を 2 回実行すると、4 枚の PNG がバイト単位で同じになった。手順 3 を、bundle を退けてから `co2-jet` の行で実行し直すと、7 つのファイルがすべてバイト単位で同じになった。`mixing-console` は、表記を塗る前のテクスチャで 2 回書き出すと、mesh の tangent だけが最大 1.2 × 10^-7 違い（Blender の浮動小数点の揺れ。[ムービングライトの部品（movinghead-v2）](#ムービングライトの部品movinghead-v2)の作り方と同じ）、ほかの 6 つのファイルは同じだった。塗った後のテクスチャで書き出し直した bundle も、塗る前の bundle と比べて、`fragment.json`・`model.apply.json`・`report.json` は同じで、テクスチャ 3 枚（base color・ORM・normal）は矩形の内側の画素だけが変わり、mesh は tangent（726 頂点、最大 1.2 × 10^-7）だけが違った。prototype の名前・asset の prefix・寸法・原点は変わらない
- `resoloop blender export` の `--output` は新しいディレクトリでなければならない。書き出し直すときは、ブロックの前に古い bundle を消す（上の段落）
- `--preserve-hierarchy` は付けていない（部品に分けないため）。`report.json` は `preserveHierarchy: false`、`providerLayout: slots`
- `blender/meshy_import.py` は、高さ（y）を `size_m` に合わせ、全体を同じ倍率で縮める（Meshy の glb は一番長い辺が約 1.9 に正規化されている）。幅・奥行きは目標から外れることがあり、10% を超えると警告が出る。12 件のうち 9 件で警告が出て、そのまま受け入れた（下の表）

### 後の子が使う名前と値

- prototype の名前と asset の prefix は、どれも id と同じ（`--prefix <id> --prototype`）。含める断片は `bundles/<id>-v1/fragment.json`。`$prototype` に id を書き、`$with` に `key`・`name`・`position`・`rotation` を渡す（ほかの引数は無い）
- prototype の root には `FrooxEngine.ObjectRoot` が付き、その下に mesh の Slot が 1 つある（名前は下の表の「名前」、key は `${key}-object_<名前>_<8 桁の 16 進数>`）。材質とテクスチャの provider は Slot `<id>-providers` に 1 組だけ書かれ、同じ機材を何台置いても mesh・材質・テクスチャを共有する（`mic-stand` だけは、lighting-presets で root に `FrooxEngine.Grabbable`・`FrooxEngine.BoxCollider` を足し、root の位置と回転を apply の管理から外した。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「つかめるマイクスタンド（lighting-presets）」）（変わったこと: `security-drone` も、[警備ドローン（drones）](#警備ドローンdrones)で root の位置と回転を apply の管理から外した。Component は足していない。位置と回転は受け口が駆動する）
- 材質は `FrooxEngine.PBS_Metallic` 1 つ（key は `<id>-mat_material_<名前>_Material_<8 桁の 16 進数>`）。`Metallic` 1.0・`Smoothness` 1.0 にマップを掛け、ORM は R = metallic、G = 1、B = 0、A = smoothness
- 原点はどれも底面の中心: mesh の x・z の範囲の中心が 0 で、一番低い点が y = 0。下の表の実寸は、書き出した mesh の頂点の範囲（Resonite の座標）
- 三角形・頂点・材質・draw section・テクスチャの寸法と推定メモリ・ファイルの大きさは、下の「資源」の表
- 正面の向きは、root の `rotation` が 0 のときに、使う面が向く方向（Resonite の座標。北 = +Z、東 = +X）。向きを変えるときは root の `rotation` で Y 軸のまわりに回す。[ムービングライトの部品（movinghead-v2）](#ムービングライトの部品movinghead-v2)の「β > 0 でレンズが −Z から −X へ回る」から、[0, sin(β/2), 0, cos(β/2)] で −X を向く面を −Z に向けるには β = −90°（[0, −0.70711, 0, 0.70711]）になる。この値は実機では確かめていない

| id | 名前 | 実寸 x × y × z（m） | `size_m` | 寸法の警告（10% を超える差） | 正面の向き |
|---|---|---|---|---|---|
| `line-array` | `LineArray` | 1.386 × 3.600 × 0.930 | 1.3 × 3.6 × 0.9 | なし（x +6.6%、z +3.4%） | スピーカーの前面（網）は −X。8 箱の列は J の字に曲がり、下端が +X（後ろ）へ反る。吊り具は上端（y = 3.6 m）の枠にある（bundle は [スピーカー（speakers）](#スピーカーspeakers)で消した。今の `line-array-large` は網が +X、高さ 7.0 m） |
| `subwoofer` | `Subwoofer` | 0.955 × 0.600 × 0.599 | 1.2 × 0.6 × 0.8 | x −20.5%、z −25.2% | ウーファー 2 つの面は −Z。+X の側面に取っ手の凹みが 2 つ（bundle は [スピーカー（speakers）](#スピーカーspeakers)で消した。今の `subwoofer-large` もウーファーの面は −Z） |
| `stage-monitor` | `StageMonitor` | 0.645 × 0.400 × 0.546 | 0.65 × 0.4 × 0.5 | なし（x −0.7%、z +9.1%） | 網の斜面は −Z の側の上を向き、水平から約 42° 傾く（演者は −Z の側に立つ） |
| `mixing-console` | `MixingConsole` | 1.494 × 1.100 × 0.893 | 1.8 × 1.1 × 0.9 | x −17.0% | 操作面と画面は −Z の側を向く（操作する人は −Z の側に立つ）。下の「操作卓の操作面」 |
| `mic-stand` | `MicStand` | 0.429 × 1.600 × 0.413 | 0.35 × 1.6 × 0.35 | x +22.5%、z +17.9% | マイクは水平で、頭（網の球）は −X を向く（歌う人は −X の側に立つ） |
| `co2-jet` | `Co2Jet` | 0.257 × 0.500 × 0.368 | 0.35 × 0.5 × 0.35 | x −26.6% | 噴出口は上（+Y）。接続端子の面は −Z、「CO2 CRYO JET」の文字は ±X の面 |
| `flame-unit` | `FlameUnit` | 0.306 × 0.550 × 0.275 | 0.5 × 0.55 × 0.5 | x −38.7%、z −45.0% | 噴出口は上（+Y）。取っ手と通気口は −Z、「STAGE FLAME PROJECTOR」の文字と警告の印は ±X の面 |
| `spark-machine` | `SparkMachine` | 0.190 × 0.300 × 0.196 | 0.4 × 0.3 × 0.4 | x −52.5%、z −51.0% | 噴出口（上面の網）は上（+Y）。表示・ボタン・文字の面は −Z |
| `fog-machine` | `FogMachine` | 0.467 × 0.300 × 0.301 | 0.6 × 0.3 × 0.35 | x −22.1%、z −14.0% | 噴出口（丸い口）は −X。長い辺は x。上に取っ手と液のタンク、±Z の側面に吊り金具 |
| `security-drone` | `SecurityDrone` | 0.869 × 0.300 × 0.823 | 0.9 × 0.3 × 0.9 | なし（x −3.4%、z −8.5%） | カメラ（前の下のジンバル）は −Z。一番低い点はジンバルの下端 |
| `holo-projector` | `HoloProjector` | 2.087 × 0.800 × 2.147 | 1.0 × 0.8 × 1.0 | x +108.7%、z +114.7% | 投影のレンズの輪は上（+Y）。円形で、側面に 3 か所の張り出しがある。決まった正面は無い |
| `broadcast-camera` | `BroadcastCamera` | 0.828 × 1.600 × 1.351 | 0.8 × 1.6 × 1.0 | z +35.1% | レンズは −Z、パン棒は +Z。脚は 3 本 |

### 操作卓の操作面

UIX のパネルを付ける子キー `show-panel` が使う。取り込んだ mesh に真上から光線を当てて測った（root の `rotation` が 0 のときの Resonite の座標、m）。

| 面 | x の範囲 | z の範囲 | 高さ y | 傾き |
|---|---|---|---|---|
| 操作面（フェーダーとつまみの面） | −0.69〜+0.69 | −0.366（手前）〜+0.044（奥） | 0.801（手前の縁）〜0.873（奥の縁） | 奥へ上がる約 10°。法線は真上から −Z の側へ約 10° 傾く |
| 画面の面（画面 3 つとメーター） | −0.69〜+0.69 | +0.054〜+0.224 | 0.876〜1.087 | 水平から約 49°。法線はおよそ (0, 0.655, −0.755) で、−Z の側の上を向く |

- 操作面はほぼ y = 0.867 + 0.177 × z の平面に乗り、中心はおよそ (0, 0.84, −0.16)。フェーダーの溝とつまみで、面から −2.2〜+0.9 cm 出入りする
- 画面の面の中心はおよそ (0, 0.97, 0.14)
- 手前の縁（ひじ掛け）は z −0.44〜−0.38、高さ 0.79〜0.81。上端の稜線は z +0.24〜+0.30、高さ 1.09〜1.10。左右の端（x が ±0.70 より外）は、操作面より 1.3〜1.4 cm 高い縁
- 測り方: x −0.45〜+0.43 の帯で 2 cm ごと、z で 1 cm ごとに光線を当て、z の行ごとに当たった高さと面の法線の中央値を取った。傾きは、中央値の高さの変化と法線から求めた。x の範囲は、5 つの z（−0.30・−0.15・0・+0.10・+0.18）で x を 2 cm ごとに調べて決めた。画像は `blender/local/equipment-v1-renders/mixing-console-profile.png`（+X の側から見た形）と `mixing-console-surface.png`（真上から）

### 見た目の所見

取り込んだ .blend（縮小した後のテクスチャ。`mixing-console` は表記を塗った後のテクスチャ）を Blender の EEVEE で描いた。材質は裏面を描かない設定にした（裏返った面は穴として見える）。床は y = 0 の市松模様（1 マス 0.1 m）で、桃色の十字が原点。画像は `blender/local/equipment-v1-renders/`（Git の追跡外）にある。

- `<id>-front.png`（−Z の側から）・`<id>-diag.png`（+X・−Z の側の斜め上から）・`<id>-back.png`（+Z の側から）・`<id>-side.png`（+X の側から、正投影）
- `<id>-orient-front.png`・`<id>-orient-back.png`: 表の面を青、裏の面を赤で描いた（裏面も描く）
- 拡大と追加の向き: `<id>-<部位>.png`（文字・網・形など）。12 件の斜め上の画像を並べた一覧は `overview.png`（機材ごとに画面に合わせたので、縮尺はそろっていない）
- 描画のスクリプトは `blender/local/equipment-v1-render.py`・`equipment-v1-closeup.py`、並べる処理は `equipment-v1-sheet.py`（どれも追跡外で、bundle の作り方には使わない）

12 件に共通の所見:

- 面の裏返り: mesh を位置で溶接して数えると、隣の面と巻き方向が逆の辺は `subwoofer` 67 本、`fog-machine` 18 本、ほかは 0〜7 本。符号付きの体積は 12 件とも正で、面は全体として外を向く。`orient-*` では、`subwoofer` のウーファーの縁に赤い小さな面が散らばり、ほかは細い欠片が数か所見える程度。裏面を描かない画像では、その場所から背景が透ける穴は見えなかった
- normal: 頂点の normal が面の向きと逆を向く角は 12 件とも 0。光の当たる側が暗くなる所（normal の反転）は、どの画像にも見えなかった
- UV の継ぎ目: base color の色のずれや線は見えなかった
- 底面: 12 件とも、書き出した mesh の一番低い点が y = 0 で、x・z の範囲の中心が原点にある
- テクスチャの縮小: 1024 × 1024 にした 11 件でも、大きな文字は読める。副題や注意書きの小さな文字はぼやけて読めない

機材ごとの所見:

- `line-array`: 8 箱の列と上の吊り枠。−X の面に網と小さな四角の印、+X の面に取っ手の凹みが並ぶ。崩れは見えない。床に触れるのは J の字の下端の角（+X の側）だけ
- `subwoofer`: ウーファーの縁の形が粗く、細い三角形が光って見える（上の巻き方向が逆の面がある場所）。前面の網と側面の取っ手は崩れていない
- `stage-monitor`: 前面の網の斜面全体が、不規則な多角形の凹凸で覆われている（`stage-monitor-grille.png`）。網の穴の模様はテクスチャで薄く見えるが、形は平らな網に見えない。側面の通気口とくさびの形は保たれている。底は +X の側が床に触れ、−X の側が 5〜6 mm 浮く
- `mixing-console`: フェーダー・つまみ・画面 3 つ・メーターの形と絵に崩れは見えない。Meshy のテクスチャ（2048 × 2048）には、画面の上の帯の左端に点の模様と実在のメーカーのロゴに読める表記、右端に機種名に読める表記があった（塗る前のテクスチャで描いた `mixing-console-logo-left.png`・`mixing-console-logo-right.png`）。上の「作り方」の手順 2 で 3 か所を塗った後は、同じ向きの拡大（`mixing-console-clean-logo-left.png`・`mixing-console-clean-logo-right.png`）、真上と画面の面（`mixing-console-clean-surface.png`・`mixing-console-clean-screens.png`）、正面と斜め上（`mixing-console-clean-front.png`・`mixing-console-clean-diag.png`）のどれでも、文字も印も読めない。塗った所は帯のほかの所と同じ灰色に見え、四角い跡や継ぎ目は見えない。画面の中の小さな記号とボタンの印は崩れた模様で、言葉や名称とは読めない
- `mic-stand`: 丸い台座（直径約 0.41 m）・伸縮する柱・ホルダー・マイク。崩れは見えない。文字は無い
- `co2-jet`: ±X の面の「CO2 CRYO JET」「STAGE EFFECTS MACHINE」と、−Z の面の「DMX IN」「DMX OUT」「POWER IN」が読める。+Z の面には「CCO'OYPO sOT」のような崩れた文字がある（`co2-jet-back-text.png`）。どれも機材の説明か崩れた文字で、実在の名称とは読めない
- `flame-unit`: ±X の面の「STAGE FLAME PROJECTOR」と炎の警告の印が読める。副題と、印の下の小さな文字はぼやけて読めない。実在の名称とは読めない。−X の面に、対角の線で明るさが変わる所がある（面の法線の折れ目で、裏返りではない）。上面の噴出口の根元に、小さな三角形の突起（1〜2 cm）が 1 つある
- `spark-machine`: −Z の面の「COLD SPARK FOUNTAIN」「STAGE EFFECTS MACHINE」、数字の表示「8.8.8.8」と、「MENU」「UP」「DOWN」「ENTER」「POWER IN」に見える文字が読める。実在の名称とは読めない。上面に通気口の網。崩れは見えない
- `fog-machine`: −X の端に丸い噴出口、+X の端に小さな穴。−Z の面の −X 寄りに、形として浮き出た文字があるが、崩れて読めない（`fog-machine-front-text.png`）
- `security-drone`: 4 つのローター・白い胴体・ジンバルのカメラ・青い灯。胴体の上に盾の形の印があり、文字は無い
- `holo-projector`: 丸い台と、上面の同心円の光る模様。直径が約 2.1 m で、`size_m` の 1.0 m の約 2 倍（高さを 0.8 m に合わせたため）。形の崩れは無い
- `broadcast-camera`: 三脚・雲台・パン棒・ズームレンズ・ビューファインダー。側面に「1」の札と「HD」の文字があり、メーカー名は見えない

### 資源

`report.json` の値。ファイルの大きさは 1 MB = 10^6 B。

| id | 三角形 | 頂点 | 材質 | draw section | テクスチャ | 推定メモリ | mesh のファイル | bundle 全体 |
|---|---|---|---|---|---|---|---|---|
| `line-array` | 19,522 | 39,212 | 1 | 1 | 3 枚、各 1024 × 1024 | 16.0 MiB | 13.59 MB | 16.97 MB |
| `subwoofer` | 2,902 | 5,952 | 1 | 1 | 3 枚、各 1024 × 1024 | 16.0 MiB | 2.07 MB | 5.48 MB |
| `stage-monitor` | 5,973 | 8,038 | 1 | 1 | 3 枚、各 1024 × 1024 | 16.0 MiB | 2.81 MB | 5.23 MB |
| `mixing-console` | 26,909 | 42,755 | 1 | 1 | 3 枚、各 2048 × 2048 | 64.0 MiB | 14.94 MB | 26.73 MB |
| `mic-stand` | 6,027 | 7,372 | 1 | 1 | 3 枚、各 1024 × 1024 | 16.0 MiB | 2.59 MB | 6.00 MB |
| `co2-jet` | 5,820 | 9,743 | 1 | 1 | 3 枚、各 1024 × 1024 | 16.0 MiB | 3.41 MB | 6.10 MB |
| `flame-unit` | 5,693 | 11,801 | 1 | 1 | 3 枚、各 1024 × 1024 | 16.0 MiB | 4.12 MB | 7.69 MB |
| `spark-machine` | 4,299 | 8,718 | 1 | 1 | 3 枚、各 1024 × 1024 | 16.0 MiB | 3.05 MB | 5.94 MB |
| `fog-machine` | 4,656 | 9,106 | 1 | 1 | 3 枚、各 1024 × 1024 | 16.0 MiB | 3.17 MB | 5.71 MB |
| `security-drone` | 14,817 | 20,531 | 1 | 1 | 3 枚、各 1024 × 1024 | 16.0 MiB | 7.20 MB | 10.91 MB |
| `holo-projector` | 11,209 | 16,263 | 1 | 1 | 3 枚、各 1024 × 1024 | 16.0 MiB | 5.67 MB | 10.21 MB |
| `broadcast-camera` | 15,030 | 28,770 | 1 | 1 | 3 枚、各 1024 × 1024 | 16.0 MiB | 9.98 MB | 13.38 MB |
| 合計 | 122,857 | 208,261 | 12 | 12 | 36 枚 | 240.0 MiB | 72.59 MB | 120.36 MB |

- テクスチャは base color・ORM（R = metallic、G = 1、B = 0、A = smoothness）・normal の 3 枚。推定メモリ（RGBA8、ミップ込み）は、1024 × 1024 が 1 枚 5,592,406 B・3 枚で 16,777,218 B、2048 × 2048 が 1 枚 22,369,622 B・3 枚で 67,108,866 B
- 全部の機材のテクスチャの合計は 251,658,264 B（約 240.0 MiB）。同じ機材を何台置いても増えない
- `line-array`・`subwoofer` の行は、[スピーカー（speakers）](#スピーカーspeakers)で消した `line-array-v1`・`subwoofer-v1` の値。替えた `line-array-large-v1` は三角形 9,828・頂点 14,794、`subwoofer-large-v1` は三角形 6,000・頂点 8,664 で、材質 1・draw section 1・テクスチャ 3 枚（各 1024 × 1024、16.0 MiB）は同じ（`report.json`。その節の「資源（speakers）」）
- 書き出しの警告は 12 件とも無い。一番大きいファイルは `mixing-console` の mesh（14.94 MB）で、どのファイルも 50 MB 未満
- 同じ機材を増やすと、1 台ごとに Slot 2 つ（root と mesh）・Component 3 つ（`ObjectRoot`・`StaticMesh`・`MeshRenderer`）と、描画する三角形が増える（`mic-stand` は lighting-presets で `Grabbable`・`BoxCollider` を足したので、1 台ごとに Component 5 つ。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)）
- 推定メモリは、幅 × 高さ × 4 バイト × 4/3（ミップの分）で数えた（`report.json` の `rgba8MipBytesEstimate`）

### 後の子に持ち越すこと

- **配置（`props-rig`）**: 12 件とも置いた（61 台。[トラス・ビジョンの枠と機材の配置（props-rig）](#トラスビジョンの枠と機材の配置props-rig)）。含める断片と `$prototype` の行の形は上の「後の子が使う名前と値」。正面が −Z でない `line-array`・`mic-stand`・`fog-machine`（どれも −X）は、root の `rotation` で回す。`line-array` は吊る機材で、原点が底面の中心にあるので、吊る高さは上端（原点から 3.6 m 上）から決める（`line-array`・`subwoofer` は [スピーカー（speakers）](#スピーカーspeakers)で `line-array-large`（網は +X、上端は原点から 7.0 m 上）・`subwoofer-large` に替えた）
- **寸法の警告**: 9 件で幅・奥行きが `size_m` から 10% を超えて外れ、そのまま受け入れた（上の表）。大きく外れるのは `holo-projector`（直径約 2.1 m、目標の約 2 倍）、`spark-machine`（約 0.19 m 四方、目標の約半分）、`flame-unit`（目標の 0.55〜0.61 倍）。高さは `size_m` のとおりで、形の崩れではなく縦横の比の違い。置いてみて大きさが合わなければ、`--size` の高さを変えて取り込み直す（`blender/meshy_import.py` は高さから全体の倍率を決める）
- **操作卓（`show-panel`）**: UIX のパネルは、上の「操作卓の操作面」の操作面か画面の面に合わせて置く。実寸の幅は 1.49 m で、目標の 1.8 m より 17% 狭い
- **テクスチャの文字・表記**: `mixing-console` の実在のメーカーのロゴと機種名に読める表記は、上の「作り方」の手順 2 で塗って消した（Meshy は使っていない）。`mixing-console` のテクスチャのほかの場所と、ほかの 11 件には、実在の名称と読める文字は見つからなかった。これから実在の名称と読めるもの（実機の照明の下で見えてくるものを含む）が見つかれば、テクスチャを描き直す（Meshy は使わない）（変わったこと: `finish`（#18）の利用者の確認 6 で、スピーカーや機材を近くで見て、実在の会社名・商品名と読める文字は描かれていないとの答えだったので、描き直していない。[仕上げの確認（finish）](#仕上げの確認finish)）。塗った所（画面の上の帯の左右の端）は、base color だけでなく normal と roughness も単色なので、照明の下で四角い跡が見えれば、周りの模様を写して描き直す
- **生成で合わなかった機材**: 3 回とも合わなかった機材は無い。`stage-monitor` は 2 回目でも前面の網が凹凸の形のまま。`props-rig` の撮影で目立てば、Blender で作るか、置かない
- **細かい形の乱れ**: `flame-unit` の小さな突起と法線の折れ目、`subwoofer` のウーファーの縁、`stage-monitor` の底の 5〜6 mm の浮き。`props-rig` の撮影で目立つかを確かめる（`subwoofer` は [スピーカー（speakers）](#スピーカーspeakers)で `subwoofer-large` に替え、ワールドから消えた）
- **負荷**: 12 件を 1 台ずつ置くと、三角形 122,857・draw section 12・テクスチャ約 240 MiB。台数を増やすと三角形が増える（テクスチャは増えない）。`props-rig` で台数を決めて負荷を測る
- **材質の見え方**: 12 件とも `Metallic` 1.0・`Smoothness` 1.0 にマップを掛けた材質で、ムービングライトと同じ形。実機の照明（子キー `show-lighting`）の下での見え方はまだ見ていない

## トラス・ビジョンの枠と機材の配置（props-rig）

ステージの外周の上空にトラスを組み、32 台のムービングライトを吊り、中央の上空にビジョンの枠を置き、機材 61 台を並べた。トラスとビジョンの枠は Blender で作り（`blender/truss.py`・`blender/vision_frame.py`）、bundle `truss-v1`・`vision-frame-v1` に書き出した（トラスは [円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)で、円形のリングの bundle `truss-v2` に替え、`truss-v1` は消した。ビジョンの枠は [円形のスクリーン（round-screens）](#円形のスクリーンround-screens)で、曲面のスクリーン 4 枚の bundle `vision-frame-v2` に替え、`vision-frame-v1` は消した）。どちらも頂点が世界座標で、原点が会場の中心なので、`position` は [0, 0, 0]、`rotation` は [0, 0, 0, 1] を渡す。宣言は `content/megastage/rig.json`（トラスとムービングライト）・`screens.json`（ビジョンの枠）・`props.json`（機材）に置いた。`venue.json` の仮の箱（`truss`・`vision` と材質 2 つ）は取り除いた。方角は北 = +Z、東 = +X、ステージの床の上面は y = 1.8 m（Resonite の座標。Blender では y と z が入れ替わる）。

### トラスの寸法

この節は `truss-v1`（正方形）の寸法。今のトラス（`truss-v2`、半径 23.5 m のリングと支柱 4 本）の寸法は、[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「リングと支柱」にある。

- 中心線は x・z = ±35.0 m（辺 70 m）の四角、中心線の高さ y = 21.8 m（床の上 20 m）。断面は 0.76 m 角で、辺ごとに 69 パネル（1 パネル 1.0023 m、クリアスパン ±34.58 m）。弦は 8 角、筋交いと横材は 6 角の管
- 下の水平の弦の下面は、4 辺とも y = **21.42** m。ムービングライトの root の高さに使う
- 四隅のタワーの中心は (±35.0, ±35.0)。床（台座板の底 y = 1.80、上面 1.84）から角ブロックの下面（y = 21.42）まで、1 本あたり 20 パネル（1 パネル 0.979 m）。台座板は 1.0 × 1.0 × 0.04 m（[円形のステージ（round-stage）](#円形のステージround-stage)の後は、タワーは円形の床（半径 25 m）の外にあり、台座板の底（y = 1.80）はアリーナの床（y = 0）より 1.8 m 上にある。子キー `round-rig` で直す）
- 角ブロックは、タワーと 2 方向の辺が交わる所を覆う 0.84 × 0.84 m の箱で、高さは y = 21.42〜22.18。トラスの全体の範囲は x・z が ±35.5 m、y が 1.8〜22.18 m
- 台座板と角ブロックはタワーの外側に張り出すが、壁の内側の面（±37.2 m）の内側に収まる。ブロックアウトの 40 m 四方の仮の箱は使わなかった（ステージの外周に合わせた）

### ビジョンの枠の寸法

この節は `vision-frame-v1`（正方形の箱）の寸法。今のビジョン（`vision-frame-v2`、曲面のスクリーン 4 枚の円）の寸法は、[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「後の子が使う値（round-screens）」と「画像の面と枠（round-screens）」にある。下の表の画面の板は、子キー `round-screens` で取り除いた。

- 中心 (0, 26.8, 0)。外形は平面 12.0 × 12.0 m、高さ 7.2 m（y = 23.2〜30.4）。上面に吊り金具が 4 つあり（(±4.5, ±4.5)、y = 30.4〜30.7）、吊りのケーブルは付けていない（宙に浮く）。トラス（y = 21.8）より高いので、トラスから吊れない
- 4 面に 16:9 の開口 11.2 × 6.3 m（高さ y = 23.65〜29.95、横は中心から ±5.6 m）。ふちは上下 0.45 m・左右 0.4 m、開口の奥行きは 0.30 m。上下の面はふさいである
- 開口の奥に暗い裏板（材質 `VisionBack`）。裏板は各面で ±5.70 m の位置にある
- 画面の板の場所（`show-screens` が使う）。裏板より 0.10 m 手前の ±5.80 m に、11.2 × 6.3 m の板を置く。枠の頂点はこの面の手前に何も無い（障害の頂点は 0）。座標は Resonite の座標

| 面 | 画面の板の中心 | 法線（板が向く方向） | 外から見て右の向き |
|---|---|---|---|
| 北 | (0, 26.8, +5.80) | (0, 0, +1) | −x |
| 東 | (+5.80, 26.8, 0) | (+1, 0, 0) | +z |
| 南 | (0, 26.8, −5.80) | (0, 0, −1) | +x |
| 西 | (−5.80, 26.8, 0) | (−1, 0, 0) | −z |

- 右の向きの符号を取り違えると、映像が左右反転する。板は ±5.70（裏板）と ±6.00（ふちの面）の間のどこに置いてもよい（開口の中に頂点は無い）。ふちの面に近づけるほど、ステージの上から見たときに、開口の下の縁に隠れる下の帯が減る。±5.80 に置くと、目の高さ 3.4 m で、面から水平に 4 m の所では下の約 1.0 m、10 m で約 0.4 m、30 m で約 0.14 m が隠れる（計算値）

### 作り直し方（トラスとビジョンの枠の bundle）

（トラスは `round-rig` で `truss-v2` に替えた。今のトラスの作り直し方は、[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「作り直し方（truss-v2）」。下の手順の `truss-v1` は、替える前の名前）

（ビジョンの枠は `round-screens` で `vision-frame-v2` に替えた。今の作り直し方は、[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「作り直し方（round-screens）」で、断片にするときに `--material VisionScreen=vision-material` が要る。下の手順の `vision-frame-v1` は、替える前の名前）

どちらも `blender/<名前>.py` が `.blend` を作り、書き出して断片にする。studio worktree の root で、次の順に実行する（`blender/local/` は Git の追跡外）。prefix で、後の子が見る key（`truss-providers`・`vision-frame-providers`・材質の key）が決まる。

1. `resoloop blender run blender/truss.py --arg=--output --arg=blender/local/truss.blend --json`
2. `resoloop blender export blender/local/truss.blend --output content/megastage/bundles/truss-v1 --name Truss --parent KisarazuMegaStage --collection Truss --json`
3. `resoloop blender run blender/vision_frame.py --arg=--output --arg=blender/local/vision_frame.blend --json`
4. `resoloop blender export blender/local/vision_frame.blend --output content/megastage/bundles/vision-frame-v1 --name VisionFrame --parent KisarazuMegaStage --collection VisionFrame --json`
5. 断片にして、`report.json` の絶対パスを相対パスに直す（commit の前に必ず）:
   - `uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/truss-v1 --prefix truss --prototype --relative-report`
   - `uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/vision-frame-v1 --prefix vision-frame --prototype --relative-report`
6. `resoloop validate content/megastage/bundles/<bundle>/model.apply.json --json` が `ok: true`。絶対パスの grep（上の「`report.json` の絶対パス」）と、50 MB を超えるファイルが無いことの確認

書き出し先は新しいディレクトリでなければならない。書き出し直すときは、古い bundle を `gomi` で消してから行う。

### 後の子が使う名前

`rig.json`・`screens.json`・`props.json` の key。`show-lighting`・`show-screens`・`show-panel` が使う。

| もの | key | 備考 |
|---|---|---|
| 全体の Slot | `rig`（名前 `Rig`）・`screens`（`Screens`）・`props`（`Props`） | それぞれ `FrooxEngine.ObjectRoot` を付けた（Component の key は `rig-root`・`screens-root`・`props-root`） |
| トラス | `truss`（名前 `Truss`） | prototype `truss`。prototype の root にも ObjectRoot（`truss-root`）。材質は `truss-providers` に 1 組 |
| ビジョンの枠 | `vision`（名前 `Center hung vision`） | prototype `vision-frame`。root の ObjectRoot は `vision-root`。材質は `vision-frame-providers` |
| ムービングライト | `movinghead-<i>`（`i` は 0〜31。名前 `MovingHead <i>`） | 部品の Slot は `movinghead-<i>-Base`・`-Yoke`・`-Head`。`yoke-rotation`・`head-rotation` は 32 台とも `rig.json` の行で渡している |
| 機材 | 下の「配置の表」の key | 各機材の root に ObjectRoot（`<key>-root`）があり、その下に mesh の Slot が 1 つ |
| 操作卓 | `console` | prototype `mixing-console` |

- 番号の付け方: 北の辺の西端が 0 で、上から見て時計回り（北 → 東 → 南 → 西）。各辺 8 台で、辺の中心から ±4.375・±13.125・±21.875・±30.625 m（間隔 8.75 m。角のタワーから 4.4 m 離す）（`round-rig` の後は、リングの円周に 11.25° 間隔で並ぶ。今の位置と番号の付け方は、[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「ムービングライトの吊り方」）
  - 北（`movinghead-0`〜`-7`）: z = +35.0、x は −30.625 から +30.625 へ
  - 東（`-8`〜`-15`）: x = +35.0、z は +30.625 から −30.625 へ
  - 南（`-16`〜`-23`）: z = −35.0、x は +30.625 から −30.625 へ
  - 西（`-24`〜`-31`）: x = −35.0、z は −30.625 から +30.625 へ
- 逆さに吊る回転: root の高さは y = 21.42（下の弦の下面）。root の回転は、辺ごとの yaw に Z 軸まわり 180° を掛けた値。内側（ステージの中心）へ向くように、辺ごとに次の値にした（`round-rig` の後は、台ごとの yaw の式 [sin(ψ/2), 0, cos(ψ/2), 0] に替えた。下の表は正方形のときの値で、今の式は「ムービングライトの吊り方」（[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)）にある）

  | 辺 | root の `rotation` |
  |---|---|
  | 北 | [0, 0, 1, 0] |
  | 東 | [0.70710678, 0, 0.70710678, 0] |
  | 南 | [1, 0, 0, 0] |
  | 西 | [−0.70710678, 0, 0.70710678, 0] |

- `yoke-rotation` は [0, 0, 0, 1]（β = 0）、`head-rotation` は φ = +31°（[0.26723838, 0, 0, 0.96363045]）。ヘッドの局所の座標ではレンズが 44.9° 上がり、逆さにすると水平から 44.9° 下を向く。32 台のレンズの向きを四元数で計算し、すべて辺に垂直に内側で、水平から 44.9° 下になることを確かめた。`movinghead-3` 1 台は、司令塔が一時的なカメラ 2 つ（宣言には残していない）で近くから撮り、逆さに吊られ、台座が下の弦の下に付き、レンズが内側の下を向くことを画像でも確かめた（下の「撮影の所見」）
- 逆さにしたことで、`show-lighting` が使う回転の意味が変わる。`yoke-rotation` の β は、上から見て反時計回りになる（逆さにする前は時計回り）。`head-rotation` の φ > 0 はレンズを下げる（φ の範囲は −55°〜+80° のまま。上の「ムービングライトの部品（movinghead-v2）」）。駆動用の Slot は挟んでいない（`$with` の値で渡す形のまま）

### 操作卓

- key `console`。位置 (−14.8492, 1.8, −14.8492)（南西、φ = 225°、中心から 21 m）、yaw 45°（[0, 0.38268343, 0, 0.92387953]）。操作する人は南西の縁の側に立ち、ステージの中心（北東）を向く。props-rig の時点では (−31.0, 1.8, −31.0)（正方形のステージの南西の角）で、[円形のステージ（round-stage）](#円形のステージround-stage)で今の位置へ動かした（yaw は同じ）
- 局所の座標（上の「ステージの機材（Meshy、`<id>-v1`）」の「操作卓の操作面」）から世界の座標へは、(x, y, z) を (−14.8492 + 0.70711 x + 0.70711 z, 1.8 + y, −14.8492 − 0.70711 x + 0.70711 z) に直す。法線などの向きは、同じ式の位置の分を除く。次の値は、この式で直した計算値で、実機では測っていない（`show-panel` が使う）

| 面 | 中心 | 法線 | 補足 |
|---|---|---|---|
| 操作面 | (−14.962, 2.640, −14.962) | (−0.123, 0.985, −0.123) | 手前の縁の中心 (−15.108, 2.601, −15.108)、奥の縁の中心 (−14.818, 2.673, −14.818)。幅は ±0.69 m で、横の向きは (0.70711, 0, −0.70711) |
| 画面の面 | (−14.750, 2.770, −14.750) | (−0.534, 0.655, −0.534) | 面は水平から約 49° 傾き、法線は水平から約 41° 上を向く。横の幅は ±0.69 m、横の向きは操作面と同じ |

### 配置の表

機材ごとの台数・位置の決め方・向き。位置は Resonite の座標。向きは root の yaw で、機材の正面（「後の子が使う名前と値」の表）が指す方向を決めた。値は `content/megastage/props.json` の行にある。

この表は props-rig の時点（正方形のステージ）の配置。`subwoofer`・`flame-unit`・`co2-jet`・`spark-machine`・`fog-machine`・`broadcast-camera`・`mixing-console` は、[円形のステージ（round-stage）](#円形のステージround-stage)の「機材の置き直し」で円周に置き直したので、下の表のこれらの行の位置は今の値ではない（正面をどちらへ向けるかは変えていない）。`line-array`・`security-drone`・`mic-stand`・`stage-monitor`・`holo-projector` は動かしていない。`line-array` は、その後の[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)でリングの下へ吊り直したので、下の表の `line-array` の行の位置も今の値ではない（今の値は同じ節の「ラインアレイ（round-rig）」）。`line-array`・`subwoofer` は、さらにその後の[スピーカー（speakers）](#スピーカーspeakers)で `line-array-large` の 8 台・`subwoofer-large` の 24 台に替えたので、下の表の 2 行は台数と key も今の値ではなく、合計は 61 台から 73 台になった（今の値はその節の「配置（speakers）」）。（変わったこと: `security-drone` は、さらにその後の[警備ドローン（drones）](#警備ドローンdrones)で 16 台（key `security-drone-<0〜15>`）にし、ProtoFlux で飛ばすようにしたので、下の表の `security-drone` の行は台数・位置・key・向きも今の値ではない。合計は 73 台から 85 台になった。今の値はその節の「後の子が使う値（drones）」）

| 機材（prototype） | 台数 | 位置の決め方 | 向き |
|---|---|---|---|
| `line-array` | 4 | 各辺の中点、トラスの下（root の y = 17.82。上端が 21.42）。上端の吊り具が外側の下の弦の真下に来るよう、会場の中心から辺に垂直に 34.91 m（辺の中心線 35.0 m の 0.09 m 内側）に置く。key `line-array-<n・e・s・w>` | 網の面（−X）が外向き |
| `subwoofer` | 16 | 各辺 4 台。アリーナの床（y = 0）で、ステージの台の外（会場の中心から辺に垂直に 37.9 m で、ステージの縁の 0.4 m 外。辺に沿って ±5・±15 m）。key `subwoofer-<辺>-<0〜3>` | 前面が外向き |
| `flame-unit` | 8 | 各辺 2 台。縁から 0.7 m 内側（会場の中心から辺に垂直に 36.8 m。辺に沿って ±24 m）。key `flame-unit-<辺>-<0・1>` | 操作面（−Z の面）が内側 |
| `co2-jet` | 8 | 同上（辺に沿って ±16 m）。key `co2-jet-<辺>-<0・1>` | 操作面が内側 |
| `spark-machine` | 8 | 同上（辺に沿って ±8 m）。key `spark-machine-<辺>-<0・1>` | 操作面が内側 |
| `fog-machine` | 4 | 四隅 (±33, 1.8, ±33)。ただし `fog-machine-sw` は、操作卓（南西の角）の後ろに並んで噴出口が操作する人の側を向くのを避け、西の辺の (−33.0, 1.8, −27.0) に置く。key `fog-machine-<ne・se・sw・nw>` | 噴出口（−X）が中心へ。`fog-machine-sw` は (33, 27) の向きへ、yaw 140.71°（[0, 0.94179544, 0, 0.33618648]） |
| `security-drone` | 4 | (±40, 14, ±40)。スポーンの円（中心、半径 4 m）と角のカメラを避ける。key `security-drone-<ne・se・sw・nw>`（変わったこと: [警備ドローン（drones）](#警備ドローンdrones)でこの 4 台を消し、16 台 `security-drone-<0〜15>` にした。中心から 38〜58 m・y 11.5〜23.5 の経路を ProtoFlux で飛ぶ）（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)で、スポーンの円を中心 (0, 1.81, −17)・半径 2.5 m へ動かした） | カメラ（−Z）が中心へ（変わったこと: drones の後は、カメラ（−Z）を水平の速度の向きへ向ける） |
| `broadcast-camera` | 4 | ステージの縁から 4.5 m 内側（会場の中心から辺に垂直に 33.0 m。演出機の列から 3.8 m 内側）、辺に沿って 5 m ずらす。key `broadcast-camera-<n・e・s・w>` | レンズ（−Z）が中心へ |
| `mixing-console` | 1 | (−31.0, 1.8, −31.0)。key `console` | 操作面が南西、yaw 45° |
| `mic-stand` | 1 | (0, 1.8, 6.0)。key `mic-stand`（lighting-presets でつかんで動かせるようにし、位置と回転を apply の管理から外した。この値は新しく作るときの値になる見込み。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)） | 頭（−X）が南を向く。歌う人が北を向く |
| `stage-monitor` | 2 | マイクの北 (±0.9, 1.8, 7.3)。key `stage-monitor-<w・e>` | 網の斜面が南（演者の側） |
| `holo-projector` | 1 | (0, 1.8, −12.0)。key `holo-projector` | 決まった正面は無い（円形） |
| 合計 | 61 | | |

- 台数は負荷（三角形）を見て抑えた。位置と向きは、機材の正面の向きを計算で確かめた値を、そのまま `props.json` に写した

### カメラ

- 消した 9 つ: `closeup-sample-<pose>-<view>`（`pose` は `rest`・`up`・`down`、`view` は `front`・`diag`・`back`）。試作の 3 台（`movinghead-sample-*`）も `props.json` から消した
- 足した 4 つ（`fieldOfView` 75、1280 × 720。位置、狙い）:
  - `rig-view-arena-s`: (0, 1.6, −62)、(0, 16, 0)。南のアリーナの目の高さから、南の辺のトラス・ムービングライト・ラインアレイ・ビジョン
  - `rig-view-stage`: (0, 3.4, −20)、(0, 21, 20)。ステージの上から、北の辺のトラスとビジョンの下面
  - `rig-view-console`: (−33.2, 3.3, −33.2)、(−31.0, 2.5, −31.0)。操作する人の側から操作卓（[円形のステージ（round-stage）](#円形のステージround-stage)で、操作卓に合わせて同じ相対の位置の (−17.0492, 3.3, −17.0492)、(−14.8492, 2.5, −14.8492) へ動かした）
  - `rig-view-corner-sw`: (−20, 3.4, −20)、(−35, 12, −35)。ステージの上から南西の角のタワーとトラス（[円形のステージ（round-stage）](#円形のステージround-stage)で (−15.5, 3.4, −15.5) へ動かした。狙いは同じ。[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)で、(−4.9497, 3.4, −4.9497)・狙い (−11.75, 12, −20.3516)（南西の支柱）へ動かした）
- 撮影の `center`・`edge-*`・`corner-*`・`overhead` は変えていない。`edge-*`・`corner-*` は外向きで、トラスは写らない（ステージの縁の目の高さから外を向く）。[円形のステージ（round-stage）](#円形のステージround-stage)で `edge-*`・`corner-*` を半径 24 m へ動かした後は、`corner-*` の正面に四隅のタワーが写る（四隅のタワーは [円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)で取り除いた。round-rig では `corner-*` を撮っていない）

### 反映と撮影

- 反映前の diff（`studio_worktree.py run` の `--mode diff`）は、変更 957 件: 作成 948（asset 50・Slot 333・Component 565）、移動 2、削除 7。変更がない（no-op）ものは 319。すべて `KisarazuMegaStage` の下と asset で、`Root`・ユーザー・システムの Slot、`Root/Skybox`、`Stage` の下、`Venue` のほかの下は出なかった
  - 移動 2: 仮の箱の Slot の key `truss`・`vision` が、同じ key の本物（`Rig/Truss`・`Screens/Center hung vision`）として `Venue` の下から移った
  - 削除 7: `Venue` の下の仮の箱 2 つの中身（`Truss (blockout)/Frame`・`Center hung vision (blockout)/Vision`）、材質 2 つ（`Venue/Palette/Truss`・`Venue/Palette/Vision`）、試作の 3 台（`Props/MovingHead (sample, rest・up・down)`）
- apply（`--prune --yes`）は、Slot 333・Component 565 を作り、2 つを移動し、Slot 7 を消し、asset 50 を取り込んだ（asset 59 は変更なし）。apply の後の diff は 0 件
- 一時的な照明を **使った**。夜の環境光だけでは、機材・トラス・ビジョンの枠がほぼ黒で、形を判断できなかった（照明を使う前の 14 枚で確かめた）。宣言の中（`rig` の下）に Slot `rig-capture-light`（名前 `Capture light (temporary)`）と `FrooxEngine.Light`（`LightType` = `Directional`、`ShadowType` = `None`、`Intensity` = 1、白）を置き、Slot の回転は X 軸まわり 70° の下向き（[0.5735764, 0, 0, 0.81915204]）にした。型とメンバーは Reflection（`type query`）で確かめた。照明を置いた後に diff は作成 2（Slot と Component）で、apply の後は 0 件。14 のカメラすべてをこの照明で撮り直し、環境光だけの画像を上書きした。撮影の後に宣言から取り除き、`--prune` で Slot を 1 つ消して、diff が 0 件に戻ったことを確かめた。照明は `show-lighting` の担当なので、残していない
- 画像は `artifacts/props-rig-<カメラ>.jpg`（14 枚。Git の追跡外）。以下の所見は照明付きの画像による

撮影の所見:

- `overhead`: トラスの四角が、ステージの縁に沿って細い線として写る。中央に 12 m 四方のビジョンの枠（上面と吊り金具）。観客・看板・ステージは壊れていない
- `rig-view-arena-s`: 南の辺のトラスと両端のタワーが写り、トラスの下にムービングライトが等間隔で並ぶ。中央の下の弦の下にラインアレイ。ビジョンの枠（黒い箱）はラインアレイより奥（ステージの中心）にあり、画面の上では下に写る。ムービングライトは、下の弦の下にぶら下がって見える
- `rig-view-stage`: 北の辺のトラスにムービングライトが 8 台並ぶ。ビジョンの枠は下面が黒く、上に開口の銀色のふちと灰色の裏板が見える。足元にホログラム投影機が写り、床に埋まらない。スポーンの円のすぐ北（z 6〜7.3 m）に、マイクスタンドとモニターが小さく写る。右の観客席の上にドローンが写る（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)で、スポーンの円は南の (0, 1.81, −17) へ動き、中心にはドラムライザーとバンドの楽器と機材を置いた。backband の `rig-view-stage` の撮影では、ホログラム投影機の先に、ライザー・ドラムセット・アンプ・キーボード・譜面台・マイクが横に並んで写る）
- `center`: マイクスタンド（頭は水平）とその北に網の板が 2 枚（`stage-monitor`）。北の辺のトラスに 8 台のムービングライトと、中央にラインアレイ。両端のタワーは壊れず、看板も写る。モニターの網は粗い凹凸で、平らな網には見えない（既知の問題で、持ち越しに書いた）
- `rig-view-console`: 操作卓が南西の角のステージ上に写り、画面とフェーダーの面がカメラ（南西の側）を向く。ほかの物と重ならない。左右の端に中継カメラの三脚が写る
- `rig-view-corner-sw`: 南西のタワーが縦に立ち、角から 2 本の辺のトラスが伸びる。ムービングライトの小さな影が辺に並ぶ。床には、中央に後ろから見た操作卓、その右に小さくフォグマシン、左右に中継カメラの三脚が写る
- `edge-*`・`corner-*`: カメラが外向きなので、観客・パノラマ・看板だけが写る。壊れていない。トラス・機材・操作卓は写らない（`corner-*` が操作卓やトラスを写すことを求めた Issue の観察できる結果は、`rig-view-*` で満たした）
- ムービングライトの向き（逆さに吊られ、内側の下を向くか）: 14 のカメラの画像では、1 台が数十 px で読み取れない。司令塔が、宣言に残さない一時的なカメラ 2 つ（正面と横、`artifacts/props-rig-tmp-mh-front.jpg`・`-side.jpg`。Git の追跡外）で `movinghead-3` を近くから撮った。台座が上で下の弦の下に付き、ヘッドがぶら下がってレンズが内側の下を向く。ほかの 31 台は計算だけ（上の「逆さに吊る回転」）
- 最終レビューの後の更新: `fog-machine-sw` を (−33.0, 1.8, −27.0) へ動かし、ラインアレイ 4 台を辺に垂直に 0.09 m 内側（34.91 m）へ寄せた。反映前の diff は更新 5（Slot 5 つ）だけで、apply の後は 0 件。同じ一時的な照明で `rig-view-console`・`rig-view-corner-sw`・`rig-view-arena-s` を撮り直した（`artifacts/props-rig-fix-<カメラ>.jpg`）。フォグマシンは操作卓の後ろから外れて左（西）の床に独立して写り、ほかの物と重ならない。ラインアレイは下の弦の下に吊られて見える。照明は撮影の後に取り除き、diff は 0 件に戻した
- 機材の位置の誤りは見つからなかった。浮く・埋まる物は、写った範囲では見えなかった（数 cm の差は見えない）

### 資源

三角形・頂点などは `report.json` の値。

| 種類 | 台数 | 1 台の三角形 | 合計の三角形 | 1 台の頂点 | 合計の頂点 | draw section（1 台） | テクスチャ |
|---|---|---|---|---|---|---|---|
| `truss` | 1 | 36,960 | 36,960 | 42,096 | 42,096 | 1 | なし。材質 1（`PBS_Metallic`、Metallic 1.0・Smoothness 0.6） |
| `vision-frame` | 1 | 116 | 116 | 232 | 232 | 2 | なし。材質 2（`VisionFrame`・`VisionBack`） |
| `movinghead` | 32 | 20,751 | 664,032 | 33,376 | 1,068,032 | 3 | 3 枚（1024 × 1024）を共有。約 16.0 MiB |
| `line-array` | 4 | 19,522 | 78,088 | 39,212 | 156,848 | 1 | 約 16.0 MiB（共有） |
| `subwoofer` | 16 | 2,902 | 46,432 | 5,952 | 95,232 | 1 | 約 16.0 MiB（共有） |
| `flame-unit` | 8 | 5,693 | 45,544 | 11,801 | 94,408 | 1 | 約 16.0 MiB（共有） |
| `co2-jet` | 8 | 5,820 | 46,560 | 9,743 | 77,944 | 1 | 約 16.0 MiB（共有） |
| `spark-machine` | 8 | 4,299 | 34,392 | 8,718 | 69,744 | 1 | 約 16.0 MiB（共有） |
| `fog-machine` | 4 | 4,656 | 18,624 | 9,106 | 36,424 | 1 | 約 16.0 MiB（共有） |
| `security-drone` | 4 | 14,817 | 59,268 | 20,531 | 82,124 | 1 | 約 16.0 MiB（共有） |
| `broadcast-camera` | 4 | 15,030 | 60,120 | 28,770 | 115,080 | 1 | 約 16.0 MiB（共有） |
| `mixing-console` | 1 | 26,909 | 26,909 | 42,755 | 42,755 | 1 | 約 64.0 MiB（2048 × 2048） |
| `mic-stand` | 1 | 6,027 | 6,027 | 7,372 | 7,372 | 1 | 約 16.0 MiB（共有） |
| `stage-monitor` | 2 | 5,973 | 11,946 | 8,038 | 16,076 | 1 | 約 16.0 MiB（共有） |
| `holo-projector` | 1 | 11,209 | 11,209 | 16,263 | 16,263 | 1 | 約 16.0 MiB（共有） |
| 合計 | 95 | | 1,146,227 | | 1,920,630 | 160 | 約 256.0 MiB |

- 材質は 16 種類（トラス 1・ビジョンの枠 2・ムービングライト 1・機材 12。種類ごとに共有するので台数では増えない）
- 合計の内訳: ムービングライト 664,032、機材 61 台 445,119、トラス 36,960、ビジョンの枠 116。頂点は、ムービングライト 1,068,032、機材 61 台 810,270、トラス 42,096、ビジョンの枠 232。draw section は、ムービングライト 96・機材 61・トラス 1・ビジョンの枠 2
- テクスチャのメモリは、種類ごとに共有するので台数で増えない。ムービングライト 16.0 MiB と機材 12 種類 240.0 MiB（1024 × 1024 は 1 種類 16.0 MiB が 11 種類、`mixing-console` の 2048 × 2048 は 64.0 MiB）の合計で、約 256.0 MiB（RGBA8、ミップ込み。幅 × 高さ × 4 バイト × 4/3 で数えた）
- 上の三角形はこの節で置いたものの合計。観客・パノラマ・スタンドなど、ほかの物は含まない
- `truss` の行は `truss-v1` の値。[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)で替えた `truss-v2` は、三角形 32,160・頂点 31,748・材質 1・draw section 1（`report.json`）
- `vision-frame` の行は `vision-frame-v1` の値。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)で替えた `vision-frame-v2` は、三角形 8,928・頂点 12,006・材質 2（断片では `VisionFrame` の材質 1 つと `vision-material`）・draw section 2（`report.json`）
- `line-array`・`subwoofer` の行は `line-array-v1`（4 台）・`subwoofer-v1`（16 台）の値。[スピーカー（speakers）](#スピーカーspeakers)で替えた `line-array-large`（8 台 × 9,828 = 78,624）と `subwoofer-large`（24 台 × 6,000 = 144,000）で、2 種類の三角形の合計は 124,520 から 222,624 になった（その節の「資源（speakers）」）
- `security-drone` の行は、drones の前の 4 台の値（変わったこと: [警備ドローン（drones）](#警備ドローンdrones)で 16 台にし、三角形は 14,817 × 16 = 237,072（+177,804）、頂点は 20,531 × 16 = 328,496 になった。その節の「資源（drones）」）
- 宣言の上限（`limits`）は変えていない。`resoloop validate` は上限を上げずに通った

### 後の子に持ち越すこと

- **`beam-<i>`（`show-lighting`）**: 光の筋とライトの回転の駆動。`movinghead-<i>` の下の `Head` に付ける（`show-lighting` で対応済み。`yoke-rotation`・`head-rotation` は作るときの初期値になり、apply は回転を書かない形にした。[照明の演出（show-lighting）](#照明の演出show-lighting)の「駆動と宣言の管理」。以下は決める前の記録）。`yoke-rotation`・`head-rotation` は宣言で持つ値なので、apply のたびに戻る。駆動する回転との関係は、上の「ムービングライトの部品（movinghead-v2）」の「回転は宣言で持つ」
- **画面の板（`show-screens`）**: 上の「ビジョンの枠の寸法」の表の中心と法線に、11.2 × 6.3 m の板を置く。枠だけを置いたので、画面は無い
- **操作パネル（`show-panel`）**: key `console` の上の操作面か画面の面（上の「操作卓」の表）
- **機材の見た目**: `stage-monitor` の網は、撮影でも粗い凹凸のまま（平らに見えない）。`holo-projector` は直径約 2.1 m で、`size_m` の約 2 倍。`rig-view-stage` では足元に大きく写るが、形は崩れていない。ムービングライトのヘッドの後ろの開いた部分は、画像の大きさでは見えなかった
- **ムービングライトの向き**: 1 台（`movinghead-3`）は近くから撮って確かめ済み。`show-lighting` で光の筋を付けたときに、光が内側の下へ向くかを見る
- **負荷**: 三角形 約 115 万・draw section 160・テクスチャ約 256 MiB（この節の物だけ）。実機の人数と環境での負荷はまだ測っていない。ムービングライトが三角形の約 58%（664,032）を占め、いつも 15 m 以上離れて見えるので、負荷を測るときの候補として、1 台 5,000 三角形程度に減らす案がある（`show-lighting` か `finish`）

## 演出の設定値と操作パネル（show-panel）

演出の設定値 8 個を置き、操作卓（key `console`）の上に UIX のパネルを作った。宣言は `content/megastage/show.json` で、`content/main.json` の `include` に足した。照明・スクリーン・観客の動き（子キー `show-lighting`・`show-screens`・`show-crowd`）が、この設定値を読む。ProtoFlux は使っていない。

### 設定値

Slot `show`（名前 `Show`、`KisarazuMegaStage` の直下、位置 [0, 0, 0]・回転 [0, 0, 0, 1]）の下に、設定値ごとの子 Slot を 8 つ作り、それぞれに Component を 1 個置いた（子 Slot の key は下の箇条書きの表）。型は Reflection（`type query`）で確かめた。値はどれも `Value` のメンバーに入る（後の子は `$member:<key>.Value` で読む）。

| key | Component の型 | 既定値 | 値の範囲と意味 |
|---|---|---|---|
| `show-preset` | `[FrooxEngine]FrooxEngine.ValueField<int>` | 0 | 0〜5。照明のプリセット。0 客電・1 暖色・2 寒色・3 虹色の追いかけ・4 ゆっくりした明滅・5 暗転（lighting-presets で 0〜7 に広げ、6 全体照明・7 マイクスポットを足した。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)） |
| `show-brightness` | `[FrooxEngine]FrooxEngine.ValueField<float>` | 1.0 | 0〜1。照明の明るさ |
| `show-screen-source` | `[FrooxEngine]FrooxEngine.ValueField<int>` | 0 | 0〜3。スクリーンに映すもの。0 ライブ映像・1 動画・2 画像・3 照明と連動する模様 |
| `show-camera` | `[FrooxEngine]FrooxEngine.ValueField<int>` | 0 | 0〜4。ライブ映像のカメラ。0 北（`cam-north`）・1 東（`cam-east`）・2 南（`cam-south`）・3 西（`cam-west`）・4 真上（`cam-top`） |
| `show-url` | `[FrooxEngine]FrooxEngine.ValueField<string>` | 空の文字列 | 動画・画像の URL |
| `show-mute` | `[FrooxEngine]FrooxEngine.ValueField<bool>` | true | 動画の消音 |
| `show-crowd-motion` | `[FrooxEngine]FrooxEngine.ValueField<bool>` | true | 観客の揺れの有無 |
| `show-bpm` | `[FrooxEngine]FrooxEngine.ValueField<float>` | 120 | 60〜180。観客の揺れの速さ |

（変わったこと: [動画の音量のバー（screen-volume）](#動画の音量のバーscreen-volume)で、9 個目の設定値 `show-volume`（`[FrooxEngine]FrooxEngine.ValueField<float>`、既定値 1.0、0〜1、動画の音量。子 Slot `show-volume-field`・名前 `Volume` で、`show` の子の並びの末尾）を足し、設定値は 9 個になった。上の「8 個」「8 つ」は、この子で作った数）

- 既定値は `initialFields` に書いた（recipe `value-state` と同じ書き方）。Component を作るときだけ値を入れ、apply し直しても今の値を既定値へ戻さない書き方にした（resoloop の文書にある挙動。パネルで値を変えた後の再 apply では確かめていない。下の「確かめていないこと」）。value-state の recipe 自体は key に `-state` が付くので使わず、key は上の名前のまま
- 値の範囲は、パネルの選択肢の値とスライダーの `Min`・`Max` で決まる範囲で、Component 自体は範囲外の値も持てる。`show-bpm` は小数になる（recipe のスライダーは `Integers` を設定しない）。パネルの数字は整数に丸めて表示する
- プロジェクトの規則（同じ型の Component を 1 つの Slot に 2 つ以上置かない。[材質](#材質)の節）に従い、設定値は 1 つの Slot に 1 個にした。最初の版は `show` に 8 個を直接並べ、`APPLY_COMPONENT_IDENTITY_RISK` の警告が 3 件（int 3 個・float 2 個・bool 2 個）出ていた。子 Slot へ移した後の validate・diff では、この警告は出ない。後の子が読むのは Component の key（`$member:<key>.Value`）で、子 Slot の key は使わなくてよい。後の子が設定値を足すときも、1 つの Slot に 1 個にする

  | 設定値の key | 子 Slot の key | 子 Slot の名前 |
  |---|---|---|
  | `show-preset` | `show-preset-field` | `Preset` |
  | `show-brightness` | `show-brightness-field` | `Brightness` |
  | `show-screen-source` | `show-screen-source-field` | `Screen source` |
  | `show-camera` | `show-camera-field` | `Camera` |
  | `show-url` | `show-url-field` | `URL` |
  | `show-mute` | `show-mute-field` | `Mute` |
  | `show-crowd-motion` | `show-crowd-motion-field` | `Crowd motion` |
  | `show-bpm` | `show-bpm-field` | `BPM` |

- 宣言の JSON のノード数が既定の上限（10000）を超えたので（`show.json` を足して 11992。設定値を子 Slot へ移した後は 12039）、`content/main.json` に `limits.expandedNodes` 20000 を置いた。`limits` は include をまとめた後の文書全体に 1 つだけ効く設定なので、入口の `main.json` に置く。include したファイルに書いたときの扱い（複数のファイルに書いたときにどの値が効くか）は確かめていない。このため、この子の `main.json` の変更は `include` の 1 行のほかに `limits` の 1 項目になった。上げるときは `main.json` のこの値を変え、include するファイルには `limits` を書かない（変わったこと: [持ち運べる演出パネル（portable-panel）](#持ち運べる演出パネルportable-panel)で、展開後のノード数が 21634 になって 20000 を超えたので、`limits.expandedNodes` を 24000 に上げた）

### パネル

宣言の形は `content/megastage/show.json` にある。Slot の木の要点（key と名前）:

- `show`（`Show`）: Component は持たない。子は設定値の Slot 8 つ（上の「設定値」の表）と `panel`（変わったこと: [持ち運べる演出パネル（portable-panel）](#持ち運べる演出パネルportable-panel)で、`panel` の後ろに子 `panel-portable` を足した）
- `panel`（名前 `Panel`）: `show` の子で、パネルの root。RectTransform `panel-rect`・Canvas `panel-canvas`（`Size` 1200 × 800、`UnitScale` 1、`PixelScale` 1）・ObjectRoot `panel-root`。Slot の scale は 0.001 で、1 単位が 1 mm、大きさは 1.2 × 0.8 m。resoloop が `AI_GeneratedContent` を付けた
- `panel-assets`（`Assets`）: 背景の材質 2 つ。`panel-front-material`（`[FrooxEngine]FrooxEngine.UI_UnlitMaterial`、`Sidedness` Front）と `panel-rear-material`（`Sidedness` Back）。どちらも `ZWrite` On・`ZTest` LessOrEqual・`OffsetFactor` 1・`OffsetUnits` 100
- `panel-backdrop`（`Backdrop`）: 背景の Image（材質は front）。子の `panel-backdrop-rear`（`Backdrop rear`）が、裏から見たときの背面（材質は rear）。どちらも `InteractionTarget` false
- `panel-content`（`Content`）: VerticalLayout（間隔 10、余白は左右 32・上下 24）。上から、見出し「演出パネル」、照明 → スクリーン → 観客の 3 つのまとまり（見出しと行）。行（`row-<名前>`）は HorizontalLayout で、左に項目の名前（幅 150）、右に操作
- `panel-logic`（`Logic`）: 設定値とつなぐ Component と表示の driver。操作ごとに子の Slot を分けた（`panel-logic-preset`・`-brightness`・`-source`・`-camera`・`-url`・`-mute`・`-crowd-motion`・`-bpm`）。同じ型の Component を 1 つの Slot に並べないため

8 項目と recipe・設定値の対応。表の recipe の key は `$with` の key。生成される Slot の key は `uix-<recipe>--<key>`（例: `uix-choice--preset-0`）、Component の key は `uix-<recipe>--<key>-<役割>`（例: `uix-choice--preset-0-choice`・`uix-slider--brightness-slider`）。

| まとまり | 項目の名前 | recipe（`$with` の key） | 設定値とのつなぎ方 | 選択肢・表示 |
|---|---|---|---|---|
| 照明 | プリセット | `choice` × 6（`preset-0`〜`preset-5`） | `state` に `$member:show-preset.Value` | 客電 0・暖色 1・寒色 2・虹色の追いかけ 3・ゆっくりした明滅 4・暗転 5（lighting-presets で `choice` × 8（`preset-0`〜`preset-7`）を 1 行に並べ、全体照明 6・マイクスポット 7 を足した。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「パネル（lighting-presets）」） |
| 照明 | 明るさ | `slider`（`brightness`、0〜1、Horizontal） | `ValueCopy<float>`（`brightness-copy`）が `show-brightness.Value` をスライダーの `Value` へ写す。WriteBack true | 数字は `ValueTextFormatDriver<float>`（`brightness-format`、書式 `{0:0%}`）。既定値で「100%」 |
| スクリーン | 映すもの | `choice` × 4（`source-0`〜`source-3`） | `state` に `$member:show-screen-source.Value` | ライブ映像 0・動画 1・画像 2・照明と連動する模様 3 |
| スクリーン | カメラ | `choice` × 5（`camera-0`〜`camera-4`） | `state` に `$member:show-camera.Value` | 北 0・東 1・南 2・西 3・真上 4 |
| スクリーン | URL | `text-input`（`url`） | `ValueCopy<string>`（`url-copy`）が `show-url.Value` を入力欄の Text（`url-text`）の `Content` へ写す。WriteBack true | 入力欄 |
| スクリーン | 消音 | `toggle`（`mute`） | `state` に `$member:show-mute.Value` | 「オン」「オフ」 |
| 観客 | 揺れ | `toggle`（`crowd-motion`） | `state` に `$member:show-crowd-motion.Value` | 「オン」「オフ」 |
| 観客 | BPM | `slider`（`bpm`、60〜180、Horizontal） | `ValueCopy<float>`（`bpm-copy`）。WriteBack true | 数字は `bpm-format`（書式 `{0:0}`）。既定値で「120」 |

（変わったこと: [動画の音量のバー（screen-volume）](#動画の音量のバーscreen-volume)で、消音の行（`row-mute`）の子の末尾に、項目の名前「音量」・スライダー（`slider`（`volume`、0〜1、Horizontal）、`volume-copy` が `show-volume.Value` を写す。WriteBack true）・数字（`volume-format`、書式 `{0:0%}`）を足した。行の数と高さは変えていない。つなぐ Component は `panel-logic-volume`（名前 `Volume binding`、`panel-logic` の子の末尾）に置いた。上の `show` の子は、設定値の Slot 9 つ（`show-volume-field` は `panel-portable` の後の末尾）と `panel`・`panel-portable` になった）

- slider と text-input の recipe には `state` の引数が無い（スライダーは自分の `Value`、入力欄は Text の `Content` に値を持つ）。設定値の側を正とするため、`ValueCopy<T>` に WriteBack を付け、設定値からスライダー・Text へ写し、操作で変わった値を設定値へ書き戻す形にした（`resonite-uix` の、WriteBack が要るときは `ValueCopy<T>` を使う、による）。書き戻しが実際の操作で働くかは確かめていない（下の「確かめていないこと」）
- 選ばれている選択肢の表示: choice の `<key>-selected.Value`（ValueRadio の `CheckVisual` が駆動する）を、recipe `boolean-state`（`panel-logic-preset` などの下。key は選択肢と同じ）で、選択肢の面の Image（`<key>-face`）の `Tint` に写す。選ばれていると青 (0.10, 0.45, 0.85)、ほかは灰色 (0.16, 0.18, 0.24)
- 消音・揺れの表示: 設定値を `ValueCopy<bool>` で `ValueMultiDriver<bool>` に写し、`BooleanValueDriver<colorX>`（面の色、オンで青）と `BooleanValueDriver<string>`（「オン」「オフ」）へ配る
- スライダーのつまみは黄色の 28 × 40 の矩形で、細い線（高さ 8）の上を動く。スライダーの面は透明の Image で、操作を受ける
- URL の入力欄の値が、長い URL・日本語を含む URL でも欠けないことを、Reflection のメンバーで確かめた。`TextEditor` のメンバーは、共通の 3 つ（`persistent`・`UpdateOrder`・`Enabled`）のほかは `Text`・`Undo`・`UndoDescription`・`FinishHandling` と、キャレットと選択の色の 3 つ（`AutoCaretColorField`・`CaretColorField`・`SelectionColorField`）で、文字数の上限は無い。`FinishHandling` は実機で `LeaveAsIs`（入力を終えたときに、空や空白だけの文字列を null に変えない）。`UIX.Text` にも文字数の上限や切り捨てのメンバーは無く（`Content` は string）、`MaskPattern` は未設定（null）、`ParseRichText` は false（URL の `<` などを書式として読まない）。`ValueCopy<string>` と `ValueField<string>` も string をそのまま持つ。表示は入力欄の `Mask` で枠の中に切る。Text を下に寄せたのは、長い URL が複数行に折り返したときに、最後の行（入力の終わり）が見えるようにするため（意図。空白の無い URL が折り返すかは確かめていない）。表示が切れても値は切れない
- 文字: フォントは指定していない（Resonite の既定のフォント）。日本語は撮影で欠けずに描けたので、英語には切り替えていない
- 文字の大きさ（Canvas の単位 = mm）: 見出し「演出パネル」40、まとまりの見出し 26（水色）、項目の名前 26、選択肢 22、オン・オフ 24、数字 26（黄色）、URL 20。選択肢の「虹色の追いかけ」「ゆっくりした明滅」は、`Content` に改行を入れて 2 行にした（「虹色の／追いかけ」「ゆっくりした／明滅」）（lighting-presets で選択肢を 8 つにして面の幅が狭まり、「ゆっくりした明滅」は「ゆっくり／した／明滅」の 3 行に折り返す。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「パネル（lighting-presets）」）
- ボタンの押した・触れたときの色の変化は付けていない（recipe の Button は `ColorDrivers` が空）。選ばれた選択肢とトグルの状態だけが色で分かる

### パネルの位置

`show` は原点・回転 0 なので、`panel` の局所の値がそのまま世界の座標になる。

| | 値 |
|---|---|
| 中心（世界） | (−14.56386, 3.30637, −14.56386) |
| 回転 | [0.12059048, 0.37940952, −0.04995021, 0.91597562] |
| 大きさ | 1.2 × 0.8 m（Canvas 1200 × 800、scale 0.001） |
| 操作卓の局所の座標 | 下の縁の中心 (0, 1.12, 0.30)、中心 (0, 1.50637, 0.40353)、上の縁の中心 (0, 1.89274, 0.50706)。上を奥（+Z）へ 15° 倒す |

- 決め方: [操作卓](#操作卓)の画面の面（局所の z +0.054〜+0.224、高さ 0.876〜1.087）と上端の稜線（z +0.24〜+0.30、高さ 1.09〜1.10）より上に下の縁を置き、画面を隠さないようにした。局所から世界へは、リンク先の節の式 (−14.8492 + 0.70711 x + 0.70711 z, 1.8 + y, −14.8492 − 0.70711 x + 0.70711 z) で直した
- [円形のステージ（round-stage）](#円形のステージround-stage)で操作卓を (−31.0, 1.8, −31.0) から (−14.8492, 1.8, −14.8492) へ動かしたので、中心を同じ式で直した（前は (−30.71466, 3.30637, −30.71466)）。操作卓の yaw は 45° のままなので、回転と局所の座標は変えていない
- 回転は、操作卓の yaw 45°（[0, 0.38268343, 0, 0.92387953]）に、X 軸まわり +15°（上が +Z の側へ倒れる）を掛けた値（yaw × pitch の順）。表の法線（Canvas の −Z）は世界の (−0.683, 0.259, −0.683) で、操作する人の側（南西）の少し上を向く
- 実機の Canvas の範囲（`capture --frame` の framing。動かした後に測り直した）は、四隅が (−15.061, 2.920, −14.213)・(−14.213, 2.920, −15.061)・(−14.066, 3.693, −14.915)・(−14.915, 3.693, −14.066) で、計算と合った。`--view front` のカメラは (−15.084, 3.504, −15.084)（南西の側）に置かれ、表が写った。動かす前の四隅は、x・z とも 16.1508 m 小さい値だった

### 反映と確認

- 1 回目の diff（`studio_worktree.py run` の `--mode diff`）は、作成 384（Slot 96・Component 288。resoloop が足す `AI_GeneratedContent` 1 を含む）、更新 0、削除 0、変更なし 1269。すべて `KisarazuMegaStage/Show` の下で、asset は無い。`Root`・ユーザー・システムの Slot、ほかの Slot は出なかった。apply は Slot 96・Component 288 を作り、apply の後の diff は 0 件
- 作り直しは 1 回: 消音・揺れの行が中央に寄っていたので、行の HorizontalLayout の `HorizontalAlign` を Left にし、`Content` の間隔を 8 から 10 にした。diff は更新 9（Component 9）だけで、削除 0。apply の後は 0 件
- 一時的な照明を使った: パネルは UI_Unlit の材質で照明が無くても読めるが、夜の環境光では操作卓がほぼ黒く、画面を隠していないかを判断しにくかった。`show` の下に Slot `show-capture-light`（`FrooxEngine.Light`、`LightType` Directional、`ShadowType` None、`Intensity` 1、白。回転は yaw 45° と下向き 55°）を一時的に置き（diff は作成 2、apply の後 0 件）、撮った後に取り除いた（diff は削除 1 = Slot 1 つ、apply の後 0 件）。型とメンバーは Reflection で確かめた。宣言には残していない
- 設定値を子 Slot へ移した（最後のレビューの指摘による）: diff は作成 8（子 Slot）、移動 8（Component `show-*` が子 Slot へ移る。resoloop は Component の移動を、移動先での作成と元の Component の削除として行う）、更新 24（パネルの参照の張り替え。ValueRadio 15・ButtonToggle 2・`ValueCopy<T>` 5・`ValueTextFormatDriver<float>` 2）、削除 0。すべて `KisarazuMegaStage/Show` の下で、`APPLY_COMPONENT_IDENTITY_RISK` の警告は出なくなった。apply は Slot 8・Component 8 を作り、元の置き場所の Component 8 を消し、Component 24 を更新した。作り直した 8 個には `initialFields` の既定値が入るが、移す前の値も既定値だったので変わらない。apply の後の diff は 0 件。移した後に observe・uix audit・撮影をやり直し、結果は下の項目と変わらなかった（observe では 8 個が既定値で、パネルの参照 24 か所がすべて移した後の Component を指す。uix audit の報告は `artifacts/show-panel-audit-fix.json`。撮影の `artifacts/show-panel-panel-fix.jpg` には、8 項目と選ばれた選択肢の青が前と同じに写る）
- uix audit: `resoloop uix audit '$slot:panel' --state .resoloop/state/world-kisarazu-megastage.json --strict --depth 6 --max-slots 256` が成功した（指摘 0、観測した Slot 95、`truncated` false）。結果は `structuralOnly` true・`verification` partial（操作は確かめていない）。報告は `artifacts/show-panel-audit.json`
- observe（apply の後）: 8 個の値は既定値どおり（`show-preset` 0・`show-brightness` 1・`show-screen-source` 0・`show-camera` 0・`show-url` 空の文字列・`show-mute` true・`show-crowd-motion` true・`show-bpm` 120）。スライダーの `Value` は 1 と 120、数字の表示は「100%」と「120」、消音・揺れの表示は「オン」、選ばれている選択肢は客電・ライブ映像・北。参照は、ValueRadio 15 個と ButtonToggle 2 個の `TargetValue` が対応する設定値の `Value`（ValueRadio の `OptionValue` は上の表の値）、`ValueCopy<T>` と `ValueTextFormatDriver<float>` の `Source` が設定値の `Value`、TextField の `Editor`・`__text` と TextEditor の `Text` が入力欄の Editor と Text、背景の 2 つの Image の `Material` がそれぞれ front と rear の材質を指す。rear の材質は `Sidedness` Back・`ZWrite` On・`ZTest` LessOrEqual・`OffsetFactor` 1・`OffsetUnits` 100

撮影の所見（画像は `artifacts/`。Git の追跡外）:

- `show-panel-panel.jpg`（`--frame '$slot:panel' --view front`）: 見出し「演出パネル」、照明・スクリーン・観客の見出し、8 項目が写る。選ばれている客電・ライブ映像・北が青く、明るさの数字は 100%、BPM は 120。日本語は欠けずに読める。背景の後ろの物は透けない
- `show-panel-panel-rear.jpg`（`--view rear`）: 背面が暗い色で描かれ、裏返った文字や操作は見えない
- `show-panel-rig-view-console.jpg`（カメラ `rig-view-console`、一時的な照明あり）: 操作卓の上にパネルが立ち、表が操作する人の側（カメラの側）を向く。操作卓の画面 3 つとメーターはパネルの下に見え、隠れていない。照明なしの画像は `show-panel-rig-view-console-unlit.jpg`（パネルは読めるが、操作卓はほぼ黒い）
- 一時的なカメラ 2 つでも撮った（`content/main.json` は変えず、それを include する作業用の宣言で撮った。宣言には残していない）。`show-panel-tmp-operator.jpg`（操作する人の目の高さ、局所の (0, 1.65, −0.75) から）では、パネルの全体と操作卓の画面の面が重ならずに写る。`show-panel-tmp-side.jpg`（局所の +X の側から）では、パネルが上端の稜線のすぐ上に立ち、上が奥へ倒れる

### 確かめていないこと

- ボタン・スライダー・入力欄の実際の操作（押す・ドラッグする・文字を打つ）。ResoniteLink では確かめず、`component set` などで実機の値を直接変えて試してもいない。スライダーと入力欄から設定値への書き戻し（WriteBack）も、実際の操作では確かめていない
- 複数の人が同時に操作したとき（後に書いた方が残る挙動のはず）。確かめたのは 1 人での構造だけ
- 長い URL・日本語を含む URL の実際の入力。値が欠けない設定であることは、上の Reflection で確かめた範囲。入力中の表示（Mask と下寄せ）も撮影していない。空白の無い長い URL で、入力の終わりが見えるか（折り返さなければ、左寄せの 1 行のまま、入力の終わりが右へはみ出して隠れる）も確かめていない
- パネルで値を変えた後に apply し直して、diff が 0 件になり、値が残ること（実機で見たのは、既定値のままの再 apply だけで、これでは値が戻ったかを見分けられない）
- 保存して開き直したときに値が残ること
- VR で操作卓の前に立ったときの読みやすさ（撮影の画像で判断した）
- レーザーで操作できること。操作する人の目の位置（局所の (0, 1.65, −0.75) あたり）から、パネルの下の縁までは水平に約 1.05 m、中心までは約 1.15 m あり、手は届かない。レーザーで操作する前提になる。操作卓を動かした後に、利用者が実機でパネルをレーザーで操作できることを確かめた（2026-12-03、[円形のステージ（round-stage）](#円形のステージround-stage)の「確かめたこと（利用者の確認）」）。各操作（選択肢・スライダー・入力欄・トグル）の確かめは、下の `show-sync` に残る（利用者の確認を待つ: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「利用者に確かめてほしいこと（show-sync）」）
- 操作しながらステージを見通せるか。パネルの上の縁（局所の高さ 1.89）は目の高さ（1.65）より上にあり、幅 1.2 m のパネルが、操作卓からステージの中心（北東）を見る正面の視線をふさぐ（`show-panel-tmp-operator.jpg`）。照明・スクリーンは上の方にあるので見える見込みだが、正面のステージの床と向こうの観客の一部はパネルの陰になる（同じ画像）

### 後の子に持ち越すこと

- **`show-lighting`**: `show-preset`（プリセット 0〜5 の中身）と `show-brightness`（明るさ）を読んで照明を動かす。`show-brightness` はスライダーをドラッグしている間、連続して変わる見込み（未確認）。`Init.pg` での欠けの補い（値が無いとき・範囲外のとき）
- **`show-screens`**: `show-screen-source`（表示の 4 つ）、`show-camera`（カメラ 5 つ、`cam-*`）、`show-url`、`show-mute`。パネルからは空の文字列になるが、ほかの手段で書かれると null もありうる。長い URL・日本語の URL の実際の入力と読み込み。WriteBack の形なので、`show-url` は入力中に 1 文字ごとに書き戻る見込みが高い（TextEditor は打つたびに Text の `Content` を書き換えると考えられる。未確認）。そのまま provider の URL に渡すと途中までの URL を読み込もうとするので、確定の操作か、変化が落ち着くのを待つ処理を考える
- **`show-crowd`**: `show-crowd-motion`（揺れの有無）と `show-bpm`（小数のまま来る）。`show-bpm` はスライダーをドラッグしている間、連続して変わる見込み（未確認）。BPM と時刻の積で位相を出すと、BPM を変えるたびに揺れが跳ぶので、変化が落ち着くのを待つか、位相をつなぐ処理を考える
- **`show-sync`**: パネルの実機の操作と、2 人での同期。確かめる項目: レーザーでの各操作（選択肢・スライダー・入力欄・トグル）、WriteBack で設定値へ書き戻ること、パネルで値を変えた後の再 apply の diff が 0 件で値が残ること、保存して開き直した後の diff が 0 件で `STABLE_COMPONENT_AMBIGUOUS` が出ないこと（変わったこと: [持ち運べる演出パネル（portable-panel）](#持ち運べる演出パネルportable-panel)で、操作卓の `panel` のほかに持ち運べる `panel-portable` を足した。2 つのパネルの同期と、`panel-portable` の位置が開き直した後に残るかも、この子で確かめる）（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)で、WriteBack を含む設定値を書く経路を、グラフと宣言から洗い出した（読んだ結論）。レーザーでの各操作、パネルで値を変えた後の再 apply、2 つのパネルの同期、保存して開き直した後の diff と `panel-portable` の位置は、利用者の確認を待つ）
- **宣言のノード数**: `content/main.json` の `limits.expandedNodes`（20000）。後の子の宣言で超えたら、`main.json` のこの値を上げる（自分のファイルに `limits` を書かない）（変わったこと: [持ち運べる演出パネル（portable-panel）](#持ち運べる演出パネルportable-panel)で 24000 に上げた）
- **`show` の ObjectRoot**: `show` には ObjectRoot を付けていない（設定値を持つ Slot で、アイテムの境界ではない。パネルの root `panel` には `panel-root` がある）。`rig`・`screens`・`props` と揃えて付けるかは、後の子で判断する
- **`console` を動かすとき**: `panel` は世界の座標で置いたので、`console` を動かしても付いてこない。動かすときは、上の「パネルの位置」の式で `panel` の位置と回転を直す（変わったこと: [持ち運べる演出パネル（portable-panel）](#持ち運べる演出パネルportable-panel)で足した `panel-portable` も世界の座標で置いてあり、位置と回転は管理の外なので、`console` を動かしても付いてこない。人がつかんで動かせる）
- **resoloop を上げるとき**: パネルは、入っている CLI（resoloop 0.2.0）の recipe から作られる（`$recipe` を直接使い、書き出した写しを持たない）。CLI を上げたら、パネルの diff に作り直し（`recreate`）が出ないかを確かめる（変わったこと: [持ち運べる演出パネル（portable-panel）](#持ち運べる演出パネルportable-panel)の `panel-portable` も同じ recipe から作られるので、同じ確かめが要る）

## 照明の演出（show-lighting）

ムービングライト 32 台に光の筋を付け、ステージの床を照らす実際のライトを 6 灯置き、ProtoFlux（`Lighting.pg`）が駆動する受け口を宣言に作った。宣言は `content/megastage/rig.json`（光の筋の prototype `beam`、受け口、光の筋の材質、実際のライト）。ムービングライトの回転とペンライトの色は、駆動できるように apply の管理から外した（ペンライトの色は、後で観客の動きの子 `show-crowd` の `Crowd` が駆動するように移した。`scripts/bundle_fragment.py` の引数 2 つ、`bundles/movinghead-v2/fragment.json` の作り直し、`venue.json` の 4 行）。LED の床は作っていない。（変わったこと: [円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)で、トラスを半径 23.5 m のリングにし、ムービングライト 32 台と実際のライト 6 灯をリングに合わせて吊り直した。この節の「4 辺」「辺ごと」の記述と撮影の所見は、正方形のトラスのときのもの。実際のライトは、[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)で 14 灯になった）

ProtoFlux は 2 つのモジュール（`flux/Init.pg`・`flux/Lighting.pg`。manifest は `flux/resoloop.flux.json`）。`Lighting.pg` が `show-preset`・`show-brightness` を読み、6 つのプリセットで受け口 25 個（ステージ照明だけ）を駆動する（lighting-presets で 8 つのプリセット・受け口 27 個にした。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)）。ペンライトは照明から切り離し、[観客の動き（show-crowd）](#観客の動きshow-crowd)の `Crowd` が駆動する（2026-12-03 の利用者の判断）。`Init.pg` は、ワールドを開いたときにホストだけが範囲から外れた設定値を既定値に直す（開き直したときの動作は未確認。下の「確かめていないこと」）。下の「プリセット」「ProtoFlux」「反映と撮影（ProtoFlux）」。

### 駆動と宣言の管理

resoloop 0.2.0 で、宣言が管理する値を native の driver が駆動しているときの扱いを、実機で確かめた（`movinghead-3-Yoke` の回転と `penlight-material-0` の `TintColor` に、一時的な `ValueCopy<T>` を付けて試し、元に戻した）。

- 駆動された管理下の値は、diff に毎回「更新」として出る（Slot は `one or more managed transforms differ`、材質は `TintColor` の `value differs`）
- apply は、その値を書いたと報告し（`slotsUpdated`・`componentsUpdated` に数え、警告もエラーも出ない）、実機の値は駆動の値のまま変わらない。次の diff にも同じ更新が出るので、反映後の diff 0 件が成り立たない
- 駆動を外すとき: apply は Slot と Component の書き込みを prune より先に行う。駆動する Slot を `--prune` で消した apply の時点では、まだ駆動されていて値が戻らず、もう 1 回の apply で宣言の値に戻った

決めた形:

- ムービングライトの `Yoke`・`Head` の回転: 手順 4 の `--unmanaged-rotation Yoke --unmanaged-rotation Head` で、2 つの Slot に `managedFields`（`position`・`scale`）を付けた。宣言の回転（`$with` の `yoke-rotation`・`head-rotation`）は残り、`rig.json` の値は変えていない
- ペンライトの材質 `penlight-material-0`〜`3`: `TintColor` だけを `fields` から `initialFields` に移した（値は同じ (1.0, 0.35, 0.8, 1)）
- 受け口・光の筋の材質・実際のライトでも、駆動される値（`ValueMultiDriver<T>` の `Value`、材質の `TintColor`、ライトの `Color`）は `initialFields` に置いた
- 確かめた結果（実機）: 上の形で、`ValueMultiDriver<floatQ>`（`Drives` が `$slot-member:movinghead-3-Yoke.Rotation`・`-Head.Rotation`）と `ValueCopy<colorX>`（ペンライトの材質へ）で駆動したまま apply した後の diff は 0 件。`ValueMultiDriver<T>` の `Value` を `initialFields` にすると、diff が比べる管理のメンバーは `Drives` だけになる
- 初めて作る Slot（新しいワールド）: `managedFields` から回転を外した Slot でも、作るときは宣言の回転が入った（yaw 30° を宣言した新しい Slot で確かめた）。今のワールドは受け口が駆動するので、回転は受け口の値になる
- 既存の Slot（今の実機）: 管理を外した直後の diff は 0 件で、回転と色は今の値のまま。以後の apply は回転と `TintColor` を書かない
- 駆動を外したときに残る値: 管理から外した値は、駆動を外すと最後の駆動の値が残り、apply しても宣言の値に戻らない。受け口の `ValueMultiDriver<floatQ>` は常に回転を駆動するので、Flux を外したときに残るのは、受け口の `Value`・光の筋とペンライトの材質の `TintColor`・`stage-light-color` の `Value` の最後の値になる。戻し方は下の「確かめていないこと」

光の筋は `Head` の子にする必要があった（ヘッドと一緒に動く）。`rig.json` の入れ子の Slot に `parent`（key や `$slot:` の形）を書くと、validate は通るが、diff では無視されて `Rig` の直下に置かれる（警告も出ない）。このため、手順 4 の `--children-param Head=head-children` で、prototype の `Head` の子を `$with` の引数 `head-children` で受け取る形にし、`rig.json` の 32 行がそれぞれ光の筋を 1 本渡す。

### 光の筋と実際のライト

光の筋（`rig.json` の prototype `beam`。`movinghead-<i>` の行の `head-children` が、prototype `beam` の行を 1 つ渡す）:

| もの | key | 内容 |
|---|---|---|
| 光の筋の Slot | `beam-<i>`（`i` は 0〜31。名前 `Beam`） | `movinghead-<i>-Head` の子。位置はレンズの中心 (0.0001, 0.1365, −0.3971)、回転は局所の +Y をレンズの向き [−0.00337, 0.23963, −0.97086] に向ける [−0.61658787, 0, 0.00214027, 0.78728319]。Slot の +Y が光の筋の軸 |
| 円錐の Slot | `beam-<i>-cone`（名前 `Cone`） | `beam-<i>` の子で、位置 (0, 13.25, 0)。MeshRenderer `beam-<i>-renderer`（`ShadowCastMode` Off、mesh は `beam-mesh`、材質は下の位相の材質） |
| 円錐の mesh | `beam-mesh`（Slot `beam-assets`、名前 `Beam assets`） | `FrooxEngine.ConeMesh`。`Height` 26.5、`RadiusBase` 0.09、`RadiusTop` 1.2、`Sides` 24、`Caps` false。32 本で共有 |
| 光の筋の材質 | 位相 `p` = 0 は `beam-material`、1〜7 は `beam-material-<p>`（Slot は `<key>-slot`、名前 `Beam phase <p>`） | `FrooxEngine.UnlitMaterial`。`BlendMode` Additive、`Sidedness` Double、`ZWrite` Off（`fields`）。`TintColor` は `initialFields` で (0.22, 0.2, 0.17, 1) |

- 位相 `p` は `i mod 8`（辺の中の位置）。`beam-<i>` は位相 `i mod 8` の材質を使う。同じ位相の 4 本は、4 つの辺で同じ位置にある（北 `p`、東 `p+8`、南 `p+16`、西 `p+24`）（`round-rig` の後は辺が無く、同じ位相の 4 本は円周の 90° おきに並ぶ。[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「ムービングライトの吊り方」）
- 円錐の向き: ConeMesh は Slot の原点を中心に、局所の Y 軸に沿って作られ、`RadiusBase` の端が −Y の側にある。撮影で、細い端（半径 0.09 m）がレンズに付き、太い端が床の側にあることを確かめた（下の撮影）。このため円錐の Slot を、長さの半分（13.25 m）だけ +Y にずらした
- 長さの決め方: 既定の向き（β = 0、φ = +31°。`rig.json` の `head-rotation`）のとき、レンズの中心は y = 20.468 m（下の弦の下面 21.42 m から 0.95 m 下）、向きは水平から 44.86° 下で、床（y = 1.8 m）まで 26.46 m（計算値。32 台とも同じ）。長さを 26.5 m にした（`round-rig` のリングの配置でも、レンズの中心 y 20.4679、水平から 44.8644° 下、床まで 26.463 m で、長さは変えていない。[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「光の筋の長さとプリセットの当たる点」）。太さは、レンズの側の半径 0.09 m、床の側の半径 1.2 m（広がりの半角は約 2.4°）
- 床までの距離が 26.5 m より短い向き（ヘッドを下げたとき）では、光の筋の床より下の部分は床に隠れる見込みで、ステージの上と南のアリーナの目の高さからの撮影では、床の上で切れて写った（下の「反映と撮影（ProtoFlux）」のプリセット 4。床の下から見た様子は確かめていない）。ヘッドを上げると、光の筋は 26.5 m の長さのまま空中で終わる（同じくプリセット 2）

実際のライト（`stage-lights`、名前 `Stage lights` の子）:

（下の表と、その下の `SpotAngle` 70・位置の説明は、`round-rig` の前の値。`round-rig` で、6 灯をリングの内側の r 22.8 m に 60° 間隔で置き直し、`SpotAngle` を 80 にした。今の値は [円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「実際のライト（round-rig）」）

| key | 位置 | 狙う床の点 |
|---|---|---|
| `stage-light-0` | (−12.0, 21.2, 34.2) | (−12, 1.8, 8) |
| `stage-light-1` | (12.0, 21.2, 34.2) | (12, 1.8, 8) |
| `stage-light-2` | (34.2, 21.2, 0) | (10, 1.8, 0) |
| `stage-light-3` | (12.0, 21.2, −34.2) | (12, 1.8, −8) |
| `stage-light-4` | (−12.0, 21.2, −34.2) | (−12, 1.8, −8) |
| `stage-light-5` | (−34.2, 21.2, 0) | (−10, 1.8, 0) |

- 各 Slot に `FrooxEngine.Light`（Component の key `stage-light-<n>-light`）。`LightType` Spot、`ShadowType` None（影なし）、`Intensity` 3、`Range` 55、`SpotAngle` 70（`fields`）。`Color` は `initialFields` で (1, 0.92, 0.8, 1)。型とメンバーは Reflection で確かめた
- 位置は、トラスの下の弦の内側の面（±34.62 m）より内側で、高さ 21.2 m（弦の下面 21.42 m の少し下）。北と南に 2 灯ずつ、東と西に 1 灯ずつ。番号は北の西から時計回り
- 向きは Slot の +Z（Light の照らす向き）を狙う点へ向けた回転（上の向きは +Y）。値は `rig.json` にある
- 撮影のための一時的な照明は置いていない。撮影はこのライトで照らした

反映と撮影:

- 反映前の diff（`studio_worktree.py run` の `--mode diff`）は、作成 161（Slot 97・Component 64）、更新 0、削除 0、変更なし 1661。すべて `KisarazuMegaStage/Rig` の下で、asset は無い。Slot 97 の内訳は、まとめの Slot 3（`light-drives`・`beam-assets`・`stage-lights`）、受け口 16、材質 8、ライト 6、光の筋 64（`beam-<i>` と `beam-<i>-cone`）。apply は Slot 97・Component 64 を作り、apply の後の diff は 0 件
- 撮影（`resoloop capture content/main.json --camera <カメラ> --output artifacts/show-lighting-<カメラ>.jpg`。画像は Git の追跡外）:
  - `rig-view-stage`: 4 辺のトラスから、光の筋がステージの内側の下へ伸び、床に届く。床はライトで照らされ、手前のホログラム投影機も照らされて写る
  - `rig-view-arena-s`: 南のアリーナから、トラスに並ぶムービングライトの光の筋が内側の下へ伸びる。手前の観客のペンライトはピンクのまま
  - `overhead`: 32 本の光の筋が 4 辺から内側へ向き、床の中央に、ライトの照らす範囲が重なって明るく写る。四隅は暗い
  - 近くから見る一時的なカメラ 2 つ（`content/main.json` に足して撮り、撮った後に戻した。宣言には残していない）: `movinghead-3` のレンズのすぐ横（`artifacts/show-lighting-tmp-lens-close.jpg`）では、光の筋の細い端がレンズの面に付き、内側の下へ伸びる。東の側から北の辺の光の筋を横から見た画像（`artifacts/show-lighting-tmp-beam-side.jpg`）では、光の筋がレンズから床まで届く
- 宣言の上限（`content/main.json` の `limits.expandedNodes` 20000）は変えていない。`resoloop validate content/main.json` は上限を上げずに通った

### 駆動の受け口

`Lighting.pg`（`show-lighting` の Flux）と後の子が使う。Flux は manifest の `bindings` で、下の「駆動先」の member を `mode: drive` で駆動する（drive の binding は Component の member だけを対象にできる。Slot の回転は、受け口の `ValueMultiDriver<floatQ>` が native の driver として駆動する）。すべて `initialFields` に置いた値で、宣言はこれらを管理しない。駆動された値は各ユーザーの手元で計算され、同期する値には書き込まない。

| 受け口（駆動先） | 型 | 既定値（`initialFields`） | 動かすもの | つなぎ方 |
|---|---|---|---|---|
| `$member:light-yoke-<p>.Value`（`p` は 0〜7。Slot `light-yoke-<p>-slot`） | `[FrooxEngine]FrooxEngine.ValueMultiDriver<floatQ>` | [0, 0, 0, 1]（β = 0） | `movinghead-<i>-Yoke` の回転（`i` は `p`・`p+8`・`p+16`・`p+24`） | `Drives` に 4 台の `$slot-member:movinghead-<i>-Yoke.Rotation` |
| `$member:light-head-<p>.Value`（Slot `light-head-<p>-slot`） | `[FrooxEngine]FrooxEngine.ValueMultiDriver<floatQ>` | [0.26723838, 0, 0, 0.96363045]（φ = +31°） | `movinghead-<i>-Head` の回転（同じ 4 台）。`beam-<i>` が一緒に動く | `Drives` に 4 台の `$slot-member:movinghead-<i>-Head.Rotation` |
| `$member:beam-material.TintColor`（位相 0）・`$member:beam-material-<p>.TintColor`（位相 1〜7） | `FrooxEngine.UnlitMaterial` の `TintColor`（colorX） | (0.22, 0.2, 0.17, 1) | 位相 `p` の光の筋 4 本（`beam-<i>`、`i mod 8 = p`）の色と明るさ | Flux が材質の `TintColor` を直接駆動する |
| `$member:stage-light-color.Value`（Slot `stage-lights`） | `[FrooxEngine]FrooxEngine.ValueMultiDriver<colorX>` | (1, 0.92, 0.8, 1) | 実際のライト 6 灯の色（`stage-light-<n>-light.Color`） | `Drives` に 6 灯の `$member:stage-light-<n>-light.Color` |

- ペンライト: ペンライトの材質 `penlight-material-<g>.TintColor` は、この表から外した。`Lighting` は駆動も読み取りもせず、[観客の動き（show-crowd）](#観客の動きshow-crowd)の `Crowd` だけが駆動する。ペンライトの明るさの受け口 `penlight-level-<g>`（`light-drives` の下の `ValueField<float>` 4 つ。`Crowd` が駆動し、`Lighting` が読んでいた）は、切り離したときに宣言から消した
- 回転の値: ヨークは [0, sin(β/2), 0, cos(β/2)]、ヘッドは [sin(φ/2), 0, 0, cos(φ/2)]。逆さに吊ってあるので、β > 0 は上から見て反時計回り、φ > 0 はレンズを下げる（[トラス・ビジョンの枠と機材の配置（props-rig）](#トラスビジョンの枠と機材の配置props-rig)の「逆さに吊る回転」）。φ の範囲は −55°〜+80°（部品が当たらない範囲から余裕を外した値）。φ = +31° で水平から 44.9° 下を向く
- 位相: 同じ `p` の 4 台は 4 つの辺の同じ位置にあり、同じ値で動くと上から見て 4 回対称の動きになる。`p` を辺に沿った順（北は西から東、東は北から南、南は東から西、西は南から北。どの辺も上から見て時計回り）に位相をずらすと、追いかけになる（`round-rig` の後は辺が無い。同じ `p` の 4 台は円周の 90° おきにあり、`p` は 90° の区画の中を上から見て時計回りに進む順になる）
- 明るさ: 光の筋の材質は加算なので、`TintColor` の RGB に明るさを掛けて渡す。実際のライトは `Intensity`（3）を宣言が管理するので、明るさは `stage-light-color` の色に掛けて渡す。`Intensity`・`Range` など、宣言が `fields` で管理する member を Flux が駆動すると、上の「駆動と宣言の管理」の衝突が戻る
- 受け口を確かめた方法: `resoloop component set` で `light-yoke-3` の `Value` を yaw 30°、`light-head-3` を φ = +10° にした。`movinghead-3`・`-11`・`-19`・`-27` の `Yoke`・`Head` の回転が同じ値になり（inspect）、ほかの台（`movinghead-2`）は変わらなかった。`overhead` の撮影（`artifacts/show-lighting-overhead-set.jpg`）では、4 辺の 4 本の光の筋だけが向きを変えて長く写る。確かめた後に元の値に戻し、observe で既定値を確かめた（受け口は宣言が管理しないので、diff は変わらない）
- 受け口の数: `Lighting` が駆動するのは、回転 16（位相 8 × ヨーク・ヘッド）、光の筋の色 8、実際のライトの色 1 の計 25（ペンライトの色 4 を外す前は 29。lighting-presets で床のライトの色 1・マイクスポットの色 1 を足して計 27。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「足したライトと受け口（lighting-presets）」）。32 台を 1 台ずつ動かさず、位相の組で動かす。光の筋の明るさの追いかけは材質の色で行えるので、`beam-<i>` の `Scale`・`Active` は駆動しない（光の筋の Slot の transform は宣言が管理する）

### プリセット

`show-preset`（0〜5）の 6 つ（6・7 は lighting-presets で足した。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「プリセット 6・7（lighting-presets）」）。値は `flux/Lighting.pg` の `ValueMultiplex` の表にある。位相 `p`（0〜7）は辺の中の位置で、同じ `p` の 4 台（各辺 1 台）は同じ値で動く（`round-rig` の後は、90° の区画の中の位置で、同じ `p` の 4 台は 90° おき）（上の「駆動の受け口」）。角度は度で、β・φ の向きは上の「駆動の受け口」の「回転の値」（逆さに吊ってあるので、β > 0 は上から見て反時計回り、φ > 0 はレンズを下げる）。レンズの俯角は 13.9° + φ（水平から下向きの角度。負なら上向き）。

| 番号 | 名前 | ムービングライトの向きと動き | 光の筋の色と明るさ | 実際のライトの色 |
|---|---|---|---|---|
| 0 | 客電 | β = 180°（外向き、観客の側）、φ = +40°（俯角 53.9°）。止まっている | (1.0, 0.95, 0.85)、明るさ 0.3 で控えめ | (1.0, 0.95, 0.85) |
| 1 | 暖色 | β = +25°（`p` が偶数）・−25°（奇数）で、隣どうしが交差する扇形。φ = +31°（俯角 44.9°、床へ）。止まっている | (1.0, 0.45, 0.08)（琥珀）、明るさ 1 | (1.0, 0.55, 0.2) |
| 2 | 寒色 | φ = −30°（水平から 16.1° 上、内側の空へ）。β = 20° × sin(2π t / 12 + p π/4)（12 秒で 1 往復、位相をずらした波） | (0.1, 0.4, 1.0)（青）、明るさ 1 | (0.2, 0.45, 1.0) |
| 3 | 虹色の追いかけ | β = 30° × sin(m)、φ = 45° + 15° × cos(m)（φ は 30°〜60°、俯角 43.9°〜73.9°）、m = 2π t / 8 + p π/4（8 秒で 1 周の円を描く動き。円形のトラスにしたときに 6 秒から遅くした。理由は [円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「目を横切る回数（round-rig）」） | 色相が 8 秒で 1 周し、`p` ごとに 1/8 周ずれる虹色。明るさは 0.15〜1.0 の波で、4 秒ごとに 1 回上がって下がり、山が `p` の順（上から見て時計回り）に 0.5 秒ずつ進む | (0.7, 0.35, 1.0) |
| 4 | ゆっくりした明滅 | β = 0°、φ = +70°（俯角 83.9°、ほぼ真下の幕）。止まっている（変わったこと: `finish`（#18）で φ = +76°（俯角 89.9°、リングの真下へほぼ垂直に下りる幕）にした。操作卓に立つと幕の中に入って操作しづらいとの利用者の答えを受けた。直した後に利用者が操作卓に立って確かめ直し、回答は「OK」（問題なし）。[仕上げの確認（finish）](#仕上げの確認finish)の「プリセット 4 の向き（finish）」） | (0.75, 0.15, 1.0)（紫）。明るさは 0.1〜1.0 の波で、32 本そろって 4 秒ごとに 1 回上がって下がる | (0.45, 0.1, 0.7) |
| 5 | 暗転 | β = 0°、φ = +31°（既定の向き）。止まっている | 0（光の筋は見えない） | 0（消灯） |

- ペンライトの色: この表には無い。プリセットごとのペンライトの色は、[観客の動き（show-crowd）](#観客の動きshow-crowd)の `Crowd` の表にある（ペンライトを照明から切り離したときに移した。元の色は、`show-lighting` がこの表の列に書いた色）
- `t` は各ユーザーの手元で読むワールドの時刻（`WorldTimeFloat`、秒）。φ はどのプリセットでも −55°〜+80° の中にある
- 点滅・追いかけの周期（明るさや色が切り替わること全般）: 時間で変わる値はどれもなめらかな波で、急に切り替わる値は無い。光の筋 1 本で見ると、明るさの波はプリセット 3 の追いかけとプリセット 4 の明滅がどちらも 4 秒に 1 回（毎秒 0.25 回）、プリセット 3 の色相は 8 秒で 1 周、首振りはプリセット 3 が 8 秒（色相と同じ。円形のトラスにする前は 6 秒）・プリセット 2 が 12 秒で 1 周期。プリセットの切り替えは、操作した時に 1 回だけ変わる。床や視点を動かす演出はしない
- 目を横切る回数（明滅の回数の根拠）: ステージに立つ人の目の位置では、動く光の筋（両面・加算）が目を横切るたびに明るさが変わる。このため、目で見る明滅の回数は、光の筋 1 本の周期より多くなる。いちばん多いのは、首振りと追いかけが重なるプリセット 3 で、その回数を数値で模擬した（下の条件と結果。模擬のスクリプトはリポジトリに入れていない）（下の条件と結果は正方形のトラスのとき。円形のトラスでの模擬は、[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「目を横切る回数（round-rig）」）
  - 条件: `rig.json` の 32 台とプリセット 3 の式から、各時刻の光の筋の円錐（長さ 26.5 m、半径 0.09 m から 1.2 m）を計算した。目の位置は、ステージの x・z を ±36 m の範囲で 0.5 m 間隔に区切り、床からの高さ 1.2・1.6・1.8 m の 3 通り（計 63,075 点）。60 fps で全周期の 24 秒を計算した。目の位置の明るさは「目を含む光の筋の色の相対輝度 × 明るさの波 × 0.55 × 層の数」（`show-brightness` は 1）とし、0.1 以上の反対向きの変化の組を明滅 1 回として、1 秒の窓で数えた。層の数は、円錐の内側から見える壁を 1 層とする見方と、2 層とする保守的な見方の 2 通り
  - 結果（正方形のトラス、首振り 6 秒・追いかけ 4 秒）: 最大で毎秒 2.0 回（1 層）・2.5 回（2 層、52 点。例 (−27.5, 3.0, −18.0)）。追いかけが 2 秒だった前の版は、2 層で最大毎秒 3.0 回（12 点、同じ例の点）で、上限（1 秒に 3 回以下）に余裕が無かった。このため、追いかけを 4 秒にした（`_levelSpeed` のプリセット 3 を π/2 rad/s）。前の版の 1 層の値は計算していない
  - 円形のトラスでは、同じ値（首振り 6 秒・追いかけ 4 秒）で 2 層が最大毎秒 3.0 回になった。この決まり（2 層の 3.0 回は余裕が無い）に揃えて、首振りを 8 秒にした（`_moveSpeed` のプリセット 3 を π/4 rad/s）。今の値では 1 層・2 層とも最大毎秒 2.0 回（[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「目を横切る回数（round-rig）」）
  - 明るさの変化の大きさを考えずに、目が光の筋に入る回数だけを数えると、1 秒に最大 3 回（正方形のトラス・首振り 6 秒のとき。首振りだけで決まり、追いかけの周期には依らない。同じ条件で 6 秒を計算した）
  - 決まり: プリセット 3 の首振り（`_moveSpeed`）と追いかけ（`_levelSpeed`）を速くしない。光の筋を足すとき、速さや明るさを変えるときは、光の筋 1 本の周期ではなく、この目を横切る回数で確かめる。遅くするときも確かめる（円形のトラスでは、試した値（首振り 6.5・7・7.5・9・10・12 秒、追いかけ 4.5・5 秒）は、遅くしても 2 層で 3.0 回のままだった）
- 明るさの掛け方: 光の筋の `TintColor` は、色 × 明るさ（上の表の波）× `show-brightness` × 0.55。0.55 は加算の光の筋が白く飛ばないように抑える係数。実際のライトは `stage-light-color` の色に `show-brightness` を掛ける（`Intensity` 3 は宣言が管理するので駆動しない）。ペンライトには掛けない（観客の持ち物で、照明から切り離した）。`show-brightness` は 0〜1 に丸めてから掛ける
- 色の値は Linear の colorX（`Pack_ColorX` の既定。observe で `profile` が `Linear`）
- 範囲外の `show-preset`（0〜5 の外）は、プリセット 0 として表示する（`Init.pg` が直す既定値と同じ）。これは `Lighting.pg` を読んだ結論で、実機では範囲外の値を書いて試していない。`ValueClamp<int>` では、グラフを読んだ結論と実機の結果が違った（下の「ProtoFlux」）ので、`show-sync` で範囲外の値を試すときに、この表示も一緒に確かめる（lighting-presets で範囲を 0〜7 にし、`show-preset` に 8 と −1 を書いて、プリセット 0 として表示することを実機で確かめた。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「範囲と範囲外（lighting-presets）」）（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)で、`show-preset` に 9 を書き、光の筋の色・ヨークの回転・実際のライトの色がプリセット 0 のときと同じになることを実機で確かめた）

番号ごとの代表の色（スクリーンの「照明と連動する模様」、子キー `show-screens` が使う。Linear の RGB）:

| 番号 | 代表の色 | 決め方 |
|---|---|---|
| 0 | (1.0, 0.95, 0.85) | 光の筋の色（白に近い暖かい色） |
| 1 | (1.0, 0.45, 0.08) | 光の筋の色（琥珀） |
| 2 | (0.1, 0.4, 1.0) | 光の筋の色（青） |
| 3 | (0.2, 1.0, 0.3) | 光の筋は色相が回り 1 色に決まらないので、ほかの 5 つと重ならない緑にした。模様の色相を回すなら、`Lighting.pg` と同じ式（色相の角 h = t × π/4、R・G・B = Clamp01(0.5 + 0.75 × cos(h − k × 2π/3))、k は 0・1・2）を使える |
| 4 | (0.75, 0.15, 1.0) | 光の筋の色（紫） |
| 5 | (0, 0, 0) | 暗転 |

（lighting-presets で 6 (1.0, 1.0, 1.0)・7 (1.0, 0.85, 0.55) を足した。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「スクリーンの代表の色（lighting-presets）」）

### ProtoFlux

manifest `flux/resoloop.flux.json` のモジュールは、この子で足した 2 つ（`init`・`lighting`）と、`show-screens` が足した `screens`（module `ScreenDrive`、[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「ProtoFlux（show-screens）」）、`show-crowd` が足した `crowd`（module `Crowd`、[観客の動き（show-crowd）](#観客の動きshow-crowd)の「ProtoFlux（show-crowd）」）の 4 つ。どれも `parent` の `$slot:root`（`KisarazuMegaStage`）の直下に、module と同じ名前の Slot（`Init`・`Lighting`・`ScreenDrive`・`Crowd`）として置かれる（変わったこと: [警備ドローン（drones）](#警備ドローンdrones)で `drones`（module `Drones`）を足し、5 つになった。直下の Slot は `Drones`。その節の「ProtoFlux（drones）」）（変わったこと: [上空のスクリーンの回転（screens-spin）](#上空のスクリーンの回転screens-spin)で `screen-spin`（module `ScreenSpin`）を足し、6 つになった。直下の Slot は `ScreenSpin`。その節の「ProtoFlux（screens-spin）」）。宣言には無い Slot なので、宣言の diff には出ない（下の「反映と撮影（ProtoFlux）」）。試し書きの `Main.pg` は消した（deploy したことは無かった）。

| name | source | 入口 | 処理するユーザー | 値の種類 |
|---|---|---|---|---|
| `init` | `Init.pg`（module `Init`） | `OnStart`（`OnlyHost` = true） | ホストだけ。グラフが始まるとき 1 回 | 入力 5 つは `mutable`（同期される設定値の `Value`）。範囲外のときだけ書く。Local・Store は無い |
| `lighting` | `Lighting.pg`（module `Lighting`） | 無い（データフローだけ。出力の Drive が消費者） | 各ユーザーが手元で評価する | 入力 2 つ（設定値）は読むだけ。出力 25 個は Drive（lighting-presets の後は 27 個）。Local・Store は無く、同期する値には書かない（ペンライトを切り離す前は、入力 6 つ・出力 29 個） |

`Init.pg` が直す値（`content/megastage/show.json` の範囲と既定値。範囲内の値は書かない）:

| 設定値 | 範囲から外れたとみなす値 | 書く値 |
|---|---|---|
| `show-preset` | 0 未満・5 より大きい（lighting-presets で「7 より大きい」にした。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「範囲と範囲外（lighting-presets）」） | 0 |
| `show-brightness` | 0〜1 の外。NaN も外とする | 1.0 |
| `show-screen-source` | 0 未満・3 より大きい | 0 |
| `show-camera` | 0 未満・4 より大きい | 0 |
| `show-bpm` | 60〜180 の外。NaN も外とする | 120.0 |

（変わったこと: [動画の音量のバー（screen-volume）](#動画の音量のバーscreen-volume)で、`show-volume` の確かめ（0〜1 の外。NaN も外とする。書く値は 1.0）と入力 `Volume`（`mutable`）を足し、`Init` の入力と binding は 6 つになった。上の表の「入力 5 つ」と、下の「5 つの確かめ」「`If` と `ValueWrite` が 5 組」「`Init.pg` は 50」は当時の数で、今は確かめが 6 つ、`flux build` で 60 ノード（実機のグラフの `If`・`ValueWrite` の数は数えていない）。足した確かめも、ほかの 5 つと互いに依存しないので、同じ `Sequence` の最後で試す。`Init` が範囲外の値を直すことは、この子で `show-volume` に 1.5 を書いてから deploy し、1.0 に戻ったことで確かめた（根拠は screen-volume の節の「反映の記録（screen-volume）」。下の「確かめていないこと」の `Init.pg` の項目の 5 つの設定値では、今も試していない））

- `show-url`・`show-mute`・`show-crowd-motion` は範囲が無いので対象にしない（`show-url` の null は `show-screens` が扱う）
- 5 つの確かめは互いに依存しない（前の値を書いたかどうか、書けたかどうかに関係なく、次の値を確かめる）。このため、同梱スキル `resonite-flux` の「Success-dependent flow」の区別に従い、依存する書き込みを `OnWritten` でつなぐ形ではなく、`Sequence` で順に試す形にした（実機のグラフで `_fillMissing` が `Sequence`、その後に `If` と `ValueWrite` が 5 組）。どの書き込みにも、後に続く処理は無い。根拠にしたのは、`.agents/skills/resonite-flux/SKILL.md` の「Success-dependent flow and dedicated nodes」節の最初の段落で、依存する書き込みは `bind _x = (T <- v).OnWritten;` を既定にし、前の結果に関係なく実行する条件付きの書き込みの順序付けには `Sequence` を使う、という区別。既定の `bind … OnWritten` の形は、5 つが互いに依存しないので採らなかった
- `OnStart` は、deploy でホストがグラフを作る・置き換えるときにも走る。これは意図した境界で、範囲内の値は書かないので、今の値は変わらない
- `Lighting.pg` は時刻（`WorldTimeFloat`）とプリセットの表から値を計算し、出力の Drive で受け口を駆動する。`LocalUpdate` などの更新の node は使っていない（データフローの Drive だけで、時刻に合わせて値が変わることを observe で確かめた。プリセット 3・4 で、続けて 2 回読んだ光の筋の `TintColor` と、プリセット 3 の `light-yoke-3` の `Value` が違った）。ノードは `flux build` で 755（ペンライトを切り離す前は 819、ペンライトの明るさの入力を足す前は 787）、`Init.pg` は 50。位相 0〜7 の 8 つのブロックは、同じ形を手で書き写したもので、変えるときは全部を同じように直す（`Lighting.pg` のコメント）。ブロックの数は受け口の位相の数（8）から増やさない
- `ValueClamp<int>(Preset, 0, 5)` で番号を丸めた最初の版は、実機で `show-preset` = 5 のときにプリセット 4 の値を出した（Flux-SDK 1.9.0、Resonite 2026.11.30.1384）。丸めを外すとプリセット 5 の値になったので、`if Preset < 0 or Preset > 5 then 0 else Preset` で範囲を確かめる形にした（lighting-presets で `Preset > 7` にした）。原因は調べていない

`bindings` の書き方:

- key はモジュールの `in`・`out` の名前。`in` は `mode` が `source` で、`target` は設定値の `$member:<key>.Value`（ペンライトを切り離す前は、`show-crowd` が駆動する受け口 `penlight-level-<g>` も読んでいた）。`out` は `mode` が `drive` で、`target` は受け口の `$member:<key>.<member>`（上の「駆動の受け口」の表）
- 1 つの binding を 1 行に書く。セッションの ID は書かない
- `dependsOn` は書いていない。`lighting` は `init` の出力を使わず、どちらも設定値を直接読む

後の子（`show-screens`・`show-crowd`）が manifest に自分のモジュールを足すときの決まり:

- `modules` に自分の行（`name`・`source`・`module`・`bindings`）だけを足す。`parent`・`worldState`・`deployState`・ほかのモジュールの行は変えない
- モジュールの名前（`module`）を、`parent`（`KisarazuMegaStage`）の子の Slot の名前と重ねない。`deploy-manifest`（resoloop 0.2.0）は、deploy の記録が無いモジュールのとき、`parent` の下の同じ名前の子を、Flux のモジュールかどうか確かめずに置き換えて消す。`validate-manifest` はこの重なりを確かめない。`show-screens` で、module `Screens` が宣言の Slot `screens`（名前 `Screens`）を消した（[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「ProtoFlux の事故と復旧」）。Flux-SDK は module の名前とファイル名が同じことを求めるので、ファイル名も同じ名前にする。足す前に、studio worktree の root で `resoloop hierarchy --under '$slot:root' --state .resoloop/state/world-kisarazu-megastage.json --depth 1 --url ws://localhost:<ポート>` を実行して子の名前を確かめる（`$slot:root` を state から `KisarazuMegaStage` の ID に解決する。`--url` が無いと `RESONITE_LINK_URL_MISSING` で止まる）。逆向きの重なり（後の子が宣言で `KisarazuMegaStage` の直下に、既存のモジュールの Slot `Init`・`Lighting`・`ScreenDrive` と同じ名前の Slot を足す）も重なりになる（この向きは試していない）。今回の事故の後の diff と同じく、宣言の diff が state に ID の無い直下の Slot を同じ path の既存のモジュールの Slot に解決し直し、apply がその中に宣言の中身を作り、次の deploy の置き換えで一緒に消える見込み。宣言に直下の Slot を足す子も、apply の前に同じ hierarchy で名前を見る。diff に、足す直下の Slot の `create` が無く、その path の下の作成だけが出たら、同じ名前の既存の Slot に解決されている（今回の事故の後の diff と同じ形）ので、apply しない。`show-crowd` のモジュール `Crowd` も、この決まりで名前を選び、deploy の前に直下に `Crowd` が無いことを確かめた（deploy は `create` で、`moduleSlotIdBefore` は無く、直下の子は 1 つ増えただけ）（変わったこと: drones のモジュール `Drones` も、この決まりで名前を選び、deploy の前に直下に `Drones` が無いことを確かめた。deploy は `create` で、直下の子は 29 個から 30 個になった。今のモジュールの Slot は `Init`・`Lighting`・`ScreenDrive`・`Crowd`・`Drones`。[警備ドローン（drones）](#警備ドローンdrones)の「ProtoFlux（drones）」）
- 設定値は `mode: source` で読む。設定値に書くのは操作したユーザーか、`Init.pg` のようにホストに絞った入口だけにする
- 1 つの member を駆動するモジュールは 1 つだけにする。ほかのモジュールが駆動する member（上の 25 個（lighting-presets の後は 27 個）と、[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「駆動の受け口」のうち `ScreenDrive` が駆動する 10 個。`vision-video.Playback` には `ScreenDrive` がホストで書く。[観客の動き（show-crowd）](#観客の動きshow-crowd)の `Crowd` が駆動する 12 個（`crowd-bob-<g>`・`crowd-sway-<g>` の `Value` と `penlight-material-<g>` の `TintColor`、`g` は 0〜3））と、宣言が `fields` で管理する member は駆動しない（上の「駆動と宣言の管理」の衝突が戻る）（変わったこと: drones の後は、`Drones` が駆動する 32 個（`drone-pos-<n>`・`drone-rot-<n>` の `Value`、`n` は 0〜15。[警備ドローン（drones）](#警備ドローンdrones)の「後の子が使う値（drones）」）も加わる）
- ペンライトの材質 `penlight-material-<g>.TintColor` は、`show-crowd` の `Crowd` だけが駆動する（色・明るさ・波）。`Lighting` はペンライトを駆動も読み取りもしない。ステージ照明の子はペンライトに触れず、ペンライトを変える子は `Crowd` を変える。切り離す前は、`Lighting` が材質を駆動し、`Crowd` が明るさの受け口 `penlight-level-<g>` を駆動していたが、`Lighting` が 0〜1 に丸めるので、ペンライトを光って見える明るさにできず、プリセットの切り替えと `show-crowd-motion` の切り替えの待ちを 1 つにまとめられなかった（[観客の動き（show-crowd）](#観客の動きshow-crowd)の「ペンライトの切り離し」）
- `dependsOn` は、別のモジュールの出力を使うときだけ書く
- `deployState` は `../.resoloop/flux-state/world-kisarazu-megastage.json`（最初の `main.json` から名前を変えた）。この manifest のすべてのモジュール（`Init`・`Lighting` と後の子のモジュール）の deploy の記録を 1 つのファイルに持つので、消した `Main` の名前ではなく、world の state と同じ所有キーの名前にした。前の名前で deploy したことは無く、移す記録は無かった。手で書き換えない
- 反映の手順は、studio worktree の root で次の 3 つ。`deploy-manifest` は、ソースと binding が変わったモジュールだけを置き換え、変わっていないモジュールは `no-op` にする（2 回目の deploy で `init` が `no-op` になった）

```bash
resoloop flux validate-manifest flux/resoloop.flux.json --json
resoloop flux check flux/<Module>.pg --project flux --json
resoloop flux deploy-manifest flux/resoloop.flux.json --url <URL> --json
```

### 反映と撮影（ProtoFlux）

- `flux validate-manifest` は ok（`init` の port 5・binding 5、`lighting` の port 31・binding 31）。`flux check` は 2 つとも診断 0
- `flux deploy-manifest`（1 回目）: 2 つとも `create`。`parentSlotId` は `KisarazuMegaStage` の Slot。binding 36 個は、すべて宣言の key の member（`show-*`・受け口・材質）に解決された。`ValueClamp<int>` を外した版（上の「ProtoFlux」）を deploy し直したときは、`init` が `no-op`、`lighting` が `update`。`KisarazuMegaStage` の直下のモジュールの Slot は `Init`・`Lighting` の 1 つずつで、置き換えた古い `Lighting` は残っていない
- deploy の後の inspect: モジュールの子（`moduleSlotIdAfter`）を調べ、入力 7 個の参照先（`GlobalReference` の `Reference`）がそれぞれの設定値の `Value`、出力 29 個の Drive の先（`ValueFieldDrive` の proxy の `Drive`）がそれぞれの受け口の member で、deploy の結果の binding と全部一致した。`Init` の `OnStart` の `OnlyHost` は true の定数につながる
- 駆動の確かめ（observe・inspect）: プリセット 0 で `light-yoke-0` の `Value` が [0, 1, 0, 0]（β = 180°）、`movinghead-0-Yoke` の回転も同じ値になった（受け口の `ValueMultiDriver<floatQ>` が従う）。プリセット 4 では光の筋の `TintColor` が、プリセット 3 では `TintColor` と `light-yoke-3` の `Value` が observe のたびに変わった（時刻による明滅・色相・首振り）。`show-brightness` を 0.3 にすると、光の筋の `TintColor` と `stage-light-color` が 0.3 倍になり、ペンライトの色は変わらなかった（撮った後に 1 に戻した）
- 宣言の diff（`studio_worktree.py run` の `--mode diff`）は、deploy の後も、撮影の後も、作成・更新・削除 0（変更なし 1822）。モジュールの Slot と、駆動された受け口・材質の値は diff に出ない
- 撮影は、台帳の裁定のとおり `show-preset` の `Value` を `resoloop component set` で 0〜5 に書き換えて撮った（パネルの操作の代わり）。撮った後に `show-preset` を 0、`show-brightness` を 1 に戻し、observe で 8 個の設定値が既定値であることを確かめた。画像は `artifacts/show-lighting-preset-<n>-<カメラ>.jpg`（Git の追跡外）

撮影の所見（カメラ `rig-view-stage`・`rig-view-arena-s`・`overhead`）（正方形のトラスのときの撮影。円形のトラスでの撮影は、[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「プリセットの撮影（round-rig）」）:

| 番号 | `rig-view-stage`（北の辺） | `rig-view-arena-s`（南のアリーナから、ペンライト） | `overhead` |
|---|---|---|---|
| 0 | 白く控えめな光の筋が、トラスから外側（観客の側）の下へ伸びる。床は白く照らされる | 光の筋がカメラの側（外）へ向かって伸びる。ペンライトは白 | 32 本が 4 辺から外向きに短く写る |
| 1 | 琥珀の光の筋が隣どうしで交差し、X の形が並ぶ。床は橙色 | 同じ交差が南の辺に見える。ペンライトは赤・橙・黄 | 4 辺の内側に、交差した X の形が並ぶ |
| 2 | 青い光の筋が、トラスから内側の上（空）へ伸び、空中で終わる。波のずれで向きが少しずつ違う | 青い光の筋が空へ向かって交差する。ペンライトは青・水色・紫がかった藍 | 内向きに長く写る（カメラの側の上へ伸びるため） |
| 3 | 光の筋が 1 本ずつ違う色（赤・黄・緑・水色・青・紫・桃）で、明るさと向きも 1 本ずつ違う | 虹色の光の筋が内側の下へ伸びる。ペンライトは赤・緑・青・黄 | 色の並びが辺に沿って回る |
| 4 | 紫の光の筋が、ほぼ真下へ幕のように並び、床の上で切れる。床は紫 | 紫の光の筋が縦に並ぶ。ペンライトは紫・桃 | 辺の真下に短く写る |
| 5 | 光の筋もライトも消え、ステージは暗い | 光の筋は見えない。ペンライトだけが暗い桃色で残る | 光の筋は写らない |

- 6 つは、ムービングライトの向き（外向き・交差・上向き・円の動き・真下）、光の筋の色、ペンライトの色が互いに違って写った（画像を見て確かめた）
- `TintColor` を 0 にした光の筋（プリセット 5）は見えなくなった
- 光の筋が床より長い向き（プリセット 4）でも、ステージの上と南のアリーナからの撮影では、床の下の部分は写らなかった
- ムービングライトを近くから撮り直した: 一時的なカメラ 3 つ（`tmp-mh-front`・`tmp-mh-side`・`tmp-mh-below`。`movinghead-3` の手前・横・下から。作業ツリーの `content/main.json` に足して撮り、撮った後に `git restore` で戻した。宣言には残していない）で、プリセット 1 と 0 を撮った（`artifacts/show-lighting-preset-<n>-tmp-mh-<向き>.jpg`）。逆さに吊られ、台座が上でトラスの下の弦の下に付き、光の筋の細い端がレンズに付いて伸びる。プリセット 1 ではレンズが内側の下、プリセット 0 では外側を向く。器具は照明を入れた後もほとんど黒く、ORM の金属の見え方（反射・凹凸・側面の文字）は読み取れない。実際のライトは床を照らす向きで、トラスの高さの器具には当たらず、光の筋は周りを照らさない（加算の材質）ため。器具を見せる照明は持ち越しにした（下の「後の子に持ち越すこと」）

ペンライトの明るさの受け口を足し、追いかけを 4 秒にした後（2026-12-03。この受け口は、後で `show-crowd` がペンライトを照明から切り離したときに消した。下は足した時点の記録）:

- 宣言: `rig.json` の `light-drives` の下に `penlight-level-0`〜`3` を足した。diff（`--summary`・`--deletes-only`・`--changes-only`）は、作成 8（Slot 4・Component 4。すべて `Root/KisarazuMegaStage/Rig/Light drives` の下）、更新 0、削除 0、変更なし 1822。apply は Slot 4・Component 4 を作り、apply の後の diff は 0 件（変更なし 1830）
- Flux: `flux validate-manifest` は ok（`init` の port 5・binding 5、`lighting` の port 35・binding 35）。`flux check` は 2 つとも診断 0。`flux deploy-manifest` は `init` が `no-op`、`lighting` が `update`。inspect で、新しいモジュールの入力・出力 35 個の参照先と Drive の先が deploy の結果の binding と全部一致し、入力 `PenlightLevel0`〜`3` の参照先は observe で読んだ `penlight-level-<g>` の `Value` の member の ID と一致した。deploy の後の宣言の diff は 0 件
- 既定値 1.0 では、ペンライトの材質の `TintColor` は前と同じ値になった（observe。プリセット 0 で 4 組とも (0.85, 0.85, 0.8)、プリセット 3 で (1.0, 0.1, 0.1)・(0.1, 1.0, 0.2)・(0.1, 0.3, 1.0)・(1.0, 0.9, 0.1)。どれも Linear）
- `penlight-level-0` を `component set` で一時的に 0.2 にすると、`penlight-material-0` の `TintColor` だけが 0.2 倍になり（プリセット 3 で (0.2, 0.02, 0.02)、プリセット 0 で (0.17, 0.17, 0.16)）、組 1〜3 は変わらなかった（observe）。撮った後に 1.0 に戻した
- 撮影（`artifacts/show-lighting-fix-*.jpg`。Git の追跡外）: プリセット 3 の `rig-view-stage` と `rig-view-arena-s` で、虹色の光の筋が前の撮影と同じように出て、`rig-view-arena-s` の手前のペンライト（青・緑の組）は前の撮影と同じ色で写った（画像を見て確かめた。光の筋は時刻で動くので、向きと色の並びは前の画像と違う）
- 組 0 だけが暗くなることの確かめ: `rig-view-arena-s` には組 0 のペンライトがほとんど写らない。光の筋が止まっているプリセット 0 で、`penlight-level-0` が 1.0 と 0.2 のときを撮り比べると、変わった画素（差が 12 より大きいもの）は 322 だけで、遠いスタンドの点だった。手前のペンライトは変わらなかった。`overhead` で同じように撮り比べると、変わった画素 3,857 が、画像の中心から見て 22.5° 幅の扇形 4 つ（90° おき）に集まり、ほかの向きは少なかった。組 `g` は区画ごとの 22.5° の扇形なので（[近景の観客と下段スタンド](#近景の観客と下段スタンド)の「後の子が使う名前」）、組 0 だけが暗くなったことと合う
- 撮った後に `show-preset` を 0 に戻し、observe で 8 個の設定値が既定値、`penlight-level-0`〜`3` が 1.0 であることを確かめた。撮影の後の宣言の diff は 0 件（変更なし 1830）

### 確かめていないこと

- 2 人以上での見え方。駆動された値が同期されず、各ユーザーの手元の駆動でだけ変わること、途中で入ったユーザーにも同じプリセットが写ることは、`show-sync` で 2 人で確かめる。確かめたのは 1 人（このセッションのホスト）での構造と値だけ（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)で、入ってきただけで設定値を初期値に戻す経路は見つからなかったこと（読んだ結論。入室時の WriteBack は決まっていない）と、プリセットごとの時刻による食い違いの大きさ（計算値）を書いた。2 人での見え方は、利用者の確認を待つ）
- 保存して開き直したとき: `Init.pg` が範囲内の保存した値を書かないこと、モジュールが残って駆動が続くこと、開き直した後の宣言の diff が 0 件か（`managedFields`・`initialFields` の扱いを含む）。`show-sync` で確かめる（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「保存して開き直すとき（show-sync）」に、`Init.pg` が範囲内の値を書かないことと `initialFields`・`managedFields` の扱いを、読んだ結論として書いた。開き直した後の駆動と diff は、利用者の確認を待つ）
- `Init.pg` が範囲外の値を直すこと。deploy の時には、対象の 5 つの設定値はどれも範囲内だった。deploy の時に `OnStart` が走ったか、走って範囲内のため書かなかったかは、値からは見分けられない（どちらでも値は既定値のまま）。範囲外の値を書いて試すことは、台帳の裁定（撮影のための `show-preset`・`show-brightness` の切り替え）の外なので、していない
- パネルで操作したとき（スライダーのドラッグで `show-brightness` が連続して変わるとき）の見え方。撮影は `component set` で値を書いて行った
- 負荷: 光の筋は透過の大きな円錐が 32 本（両面）で、近くから見ると重なって描く量が増える。三角形は少ない（`Sides` 24、ふたなし）が、描く量の負荷は測っていない。`Lighting` のグラフは 755 ノード（ペンライトを切り離す前は 819）で、各ユーザーが毎フレーム 25 個の Drive を評価する。この負荷も測っていない（lighting-presets の後は 823 ノード・27 個の Drive。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「資源（lighting-presets）」）
- 駆動を外したときの戻し方: `Lighting` のモジュールを消したとき（または deploy が途中で失敗したとき）は、受け口の `Value`、光の筋の材質の `TintColor`、`stage-light-color` の `Value` に最後の値が残り、apply しても戻らない。作り直し（deploy し直し）の後は、新しいグラフがすぐに駆動を戻す（`ValueClamp<int>` を外した deploy の後に、observe で値が新しいグラフに従った）。モジュールが残っている間に `component set` で書いても Drive が上書きする見込みなので（試していない）、`component set` で戻すのはモジュールを消した後に限る。既定値に戻すには、`resoloop component inspect '$component:<key>' --state .resoloop/state/world-kisarazu-megastage.json` で Component の ID を調べ、`resoloop component set <ID> <member> <既定値>` で上の「駆動の受け口」の表の既定値を書く（受け口の `Value` では確かめた。材質の `TintColor` では試していない）。受け口の `ValueMultiDriver<floatQ>` を消すと、ムービングライトの回転も最後の値のまま残る。`show-crowd` のモジュールを消したときの戻し方は、[観客の動き（show-crowd）](#観客の動きshow-crowd)の「駆動を外したときに残る値」

### 後の子に持ち越すこと

- **`show-screens`**: 番号ごとの代表の色は上の「プリセット」の表。manifest に自分のモジュールを足す決まりは上の「ProtoFlux」
- **`show-crowd`**: 同じく manifest の決まり。ペンライトは、`show-crowd` が照明から切り離して受け持った（`Crowd` がペンライトの材質を駆動する。[観客の動き（show-crowd）](#観客の動きshow-crowd)）。ここに書いていた受け口 `penlight-level-<g>` を使う形は、ペンライトを光って見える明るさにできなかったので採らず、受け口は消した
- **`show-sync`**: 上の「確かめていないこと」の 2 人での見え方と、保存して開き直したとき。`Init.pg` が範囲外の値を直すことも、そこで確かめる。たとえば、`show-preset` を 9、`show-bpm` を 0 にして、範囲外の `show-preset` が光の筋にプリセット 0 として写ることを見てから保存し、開き直して 0・120 に戻ることを確かめる。範囲内の値（`show-preset` 3、`show-brightness` 0.5）が開き直した後も残ることも確かめる。今は `Init.pg` の書き込みの経路を一度も通していないので、壊れていてもエラーに出ない（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)で、`show-preset` 9 が光の筋にプリセット 0 として写ること（受け口の値）を実機で確かめた。保存はしていない。`Init.pg` の書き戻し、範囲内の値が開き直した後に残ること、2 人での見え方は、利用者の確認を待つ）
- **器具を見せる照明（`finish` など）**: ムービングライトの器具は、実際のライトが当たらず黒く写る。器具の金属の見え方を見せるなら、トラスの高さの器具を照らす弱いライトを足すか、材質を調整する

## スクリーンの演出（show-screens）

ビジョンの枠（[トラス・ビジョンの枠と機材の配置（props-rig）](#トラスビジョンの枠と機材の配置props-rig)の「ビジョンの枠の寸法」）の 4 面に画面の板を置き、ライブ映像のカメラ 5 台・RenderTexture・動画と画像の provider・模様のテクスチャ・動画の音の出口を宣言した。宣言は `content/megastage/screens.json` の `screens` の下（Slot `vision-display`、名前 `Vision display`）。4 面は 1 つの材質 `vision-material` を使い、同じ映像が 4 面に出る。表示（ライブ映像・動画・画像・模様）とカメラの切り替えは、ProtoFlux（`flux/ScreenDrive.pg`、module `ScreenDrive`）が下の「駆動の受け口」を駆動して行う（下の「ProtoFlux（show-screens）」）。型とメンバーは Reflection（`type search`・`type describe`・`type query`）で確かめた。

（子キー `round-screens` で、画面の板 4 枚を取り除き、ビジョンを曲面のスクリーン 4 枚（画像の面は内向き 4・外向き 4 の 8 面）に作り直した。この節の「4 面」は板 4 枚のときの記述で、今は同じ映像が 8 面に出る。材質・映すもの・駆動の受け口・`ScreenDrive` は変えていない。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)）

### 宣言の構成

この表は子キー `round-screens` の前の構成。`round-screens` で、`vision-assets` の `vision-screen-mesh` と、`vision-screen-n`・`-e`・`-s`・`-w`（と prototype `vision-screen`）を取り除き、画像の面を `vision` の下の bundle の object `VisionScreen` にした。今の構成とカメラの値は、[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「宣言の構成（round-screens）」「カメラ（round-screens）」にある。

| Slot の key（名前） | 位置 | Component（key と型） |
|---|---|---|
| `vision-display`（`Vision display`） | 原点 | なし。下の Slot をまとめる |
| `vision-assets`（`Vision assets`） | 原点 | `vision-screen-mesh`（`FrooxEngine.QuadMesh`）・`vision-material`（`FrooxEngine.UnlitMaterial`）・`vision-texture-select`（`[FrooxEngine]FrooxEngine.AssetMultiplexer<[FrooxEngine]FrooxEngine.ITexture2D>`） |
| `vision-sources`（`Vision sources`） | 原点 | `vision-live-texture`（`FrooxEngine.RenderTextureProvider`）・`vision-image`（`FrooxEngine.StaticTexture2D`）・`vision-pattern-texture`（`FrooxEngine.NoiseTexture`） |
| `vision-video-slot`（`Vision video`） | (0, 26.8, 0)（ビジョンの中心） | `vision-video`（`FrooxEngine.VideoTextureProvider`）・`vision-audio`（`FrooxEngine.AudioOutput`） |
| `vision-screen-n`・`-e`・`-s`・`-w`（`Screen N`・`E`・`S`・`W`） | 下の「画面の板」 | `vision-screen-<面>-renderer`（`FrooxEngine.MeshRenderer`） |
| `vision-cameras`（`Live cameras`） | 原点 | なし。子にカメラ 5 台 |
| `cam-north`・`cam-east`・`cam-south`・`cam-west`・`cam-top`（`Camera N`・`E`・`S`・`W`・`Camera top`） | 下の「カメラ」 | `cam-<向き>-camera`（`FrooxEngine.Camera`） |

- 同じ型の Component を 1 つの Slot に 2 つ以上置いていない（[材質](#材質)の節の決まり）。画面の板とカメラは、`screens.json` の prototype `vision-screen`・`live-camera` から作る
- `vision-display` の位置は原点・回転 0 なので、子の局所の値がそのまま世界の座標になる
- 宣言の JSON のノード数は上限（`content/main.json` の `limits.expandedNodes` 20000）を超えなかった（`resoloop validate content/main.json` が上限を上げずに通った）

### 画面の板

この節は子キー `round-screens` の前の平面の板 4 枚で、`round-screens` で取り除いた。今の画像の面（曲面の 8 面）の位置・右の向き・UV は、[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「画像の面と枠（round-screens）」「右の向きと UV（round-screens）」にある。

| 面 | Slot の key | 中心 | 回転 | 外から見て右（Slot の +X） |
|---|---|---|---|---|
| 北 | `vision-screen-n` | (0, 26.8, 5.8) | [0, 1, 0, 0] | −x |
| 東 | `vision-screen-e` | (5.8, 26.8, 0) | [0, −0.70710678, 0, 0.70710678] | +z |
| 南 | `vision-screen-s` | (0, 26.8, −5.8) | [0, 0, 0, 1] | +x |
| 西 | `vision-screen-w` | (−5.8, 26.8, 0) | [0, 0.70710678, 0, 0.70710678] | −z |

- mesh は 4 面で共有する `vision-screen-mesh`（`QuadMesh`、`Size` 11.2 × 6.3）。MeshRenderer は `ShadowCastMode` Off、材質は `vision-material`
- 回転は、Slot の −Z を「ビジョンの枠の寸法」の表の法線に、+X を「外から見て右の向き」に合わせた値。QuadMesh の表（`Sidedness` Front で描かれる面）が Slot の −Z の側にあり、テクスチャの横が +X の向きに並ぶことは、文字の入った画像を映した撮影で 4 面とも確かめた（下の「反映と撮影」）
- 板は裏板（±5.70 m）とふちの面（±6.00 m）の間の ±5.80 m に置いた。開口の下の縁に隠れる帯は「ビジョンの枠の寸法」の計算のとおり

### 材質と映すもの

- `vision-material`: `UnlitMaterial`。`BlendMode` Opaque、`Sidedness` Front（`fields`）。`TintColor` は `initialFields` で (1, 1, 1, 1)。`Texture` は宣言に書かず、`vision-texture-select` が駆動する（宣言が管理する値を駆動すると、[照明の演出（show-lighting）](#照明の演出show-lighting)の「駆動と宣言の管理」の衝突になるため）
- `vision-texture-select`: `AssetMultiplexer<ITexture2D>`。`Target` は `$member:vision-material.Texture`、`Assets` は下の順の 4 つ（`fields`）。`Index` は `initialFields` で 0。候補の順は `show-screen-source` の値の順にした

  | `Index` | 候補 | 内容 |
  |---|---|---|
  | 0 | `vision-live-texture` | `RenderTextureProvider`。`Size` 1920 × 1080、`Depth` 24、`FilterMode` Bilinear、`WrapModeU/V` Clamp。カメラ 5 台がここに描く |
  | 1 | `vision-video` | `VideoTextureProvider`。`Enabled` true、`FilterMode` Bilinear、`WrapModeU/V` Clamp（`fields`）。`URL` は `initialFields` で空（null） |
  | 2 | `vision-image` | `StaticTexture2D`。`MipMaps` true、`WrapModeU/V` Clamp。`URL` は `initialFields` で空（null） |
  | 3 | `vision-pattern-texture` | `NoiseTexture`。`Size` 16 × 9、`Seed` 15、`Monochrome` true、`MonochromeMin` (0.6, 0.6, 0.6, 1)・`MonochromeMax` (1, 1, 1, 1)、`FilterMode` Bilinear、`Mipmaps` false、`WrapModeU/V` Clamp |

- 模様のテクスチャは、明るさ 0.6〜1.0 の低いコントラストで、16 × 9 の画素を Bilinear で引き伸ばした、ぼやけた斑の模様（撮影で確かめた）。テクスチャ自体は動かない。色と時間の変化は、`vision-material` の `TintColor` を駆動して付ける（下の「駆動の受け口」）
- 動画の再生の状態（`Playback`、`SyncPlayback`）は宣言に書けなかった。`initialFields` に書くと、diff の前の検証が `MEMBER_TYPE_UNSUPPORTED`（Setting SyncPlaybackDefinition members is not supported）で止まる。作った直後の実機の値は、observe で play false・loop false・position 0・speed 1。再生とループは ProtoFlux がホストだけで書く（下の「ProtoFlux（show-screens）」）
- `vision-video` の `Enabled`: 宣言に書かずに作ると、作った直後から false だった（最初の apply の直後の inspect と、事故の後に作り直した Component の inspect。出力は、ワークスペースの作業ディレクトリの台帳の `A22-inspect-video.json`・`C02-inspect-video.json` で、Git の追跡外。inspect で確かめたほかの Component（`StaticTexture2D`・`AudioOutput`・`AssetMultiplexer`）は true）。false の間は、URL を渡しても読み込まず、`Playback` の position も 0 のまま進まなかった。利用者の確認（パネルに動画の URL を入れて表示を動画にした）で再生されず、見つかった。宣言の `fields` に `Enabled` true を足した（駆動しない member なので宣言が管理する）。diff は `vision-video` の `Enabled` の更新 1 件だけで、apply の後に true になり、動画が再生された（下の「反映と撮影（show-screens の ProtoFlux）」）。作った直後に false になる原因（resoloop の作り方か、Resonite の Component の既定値か）は調べていない
- `URL` が空（null）のとき: `Index` を 1（動画）・2（画像）にすると、テクスチャは細かい暗い市松の模様（ほぼ黒）になる（Flux が無い段階の撮影で確かめた）。`ScreenDrive` は、このとき `TintColor` を黒にして、市松の模様を出さない（下の「ProtoFlux（show-screens）」）。読み込めない URL（URL としては読める）のときは、同じ暗い市松の模様が写る（下の「反映と撮影（show-screens の ProtoFlux）」）（2026-12-03 の子キー `round-screens` の撮影では、読み込めない動画の URL で 8 面が白一色になった。画像の読み込めない URL は今も暗い市松の模様。原因は調べていない。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「確かめていないこと（round-screens）」）

### 音の出口

- `vision-audio`（`AudioOutput`）を、ビジョンの中心 (0, 26.8, 0) の Slot `vision-video-slot` に置いた。`Source` は `vision-video`（observe で、参照が `vision-video` に解決されることを確かめた）（子キー `round-screens` の後も、位置は変えていない。今の画像の面は y 27.50〜52.70 の円にあり、(0, 26.8, 0) はその円の中心の軸の上で、画像の下端より 0.7 m 下。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「後の子に持ち越すこと（round-screens）」）
- `fields`: `Spatialize` true、`SpatialBlend` 1、`Global` false（会場全体へ配信しない）、`RolloffMode` Linear、`MinDistance` 25、`MaxDistance` 60、`DopplerLevel` 0、`AudioTypeGroup` Multimedia
- `Volume` は `initialFields` で 0（既定は消音）。`show-mute` に合わせて ProtoFlux が駆動する
- 距離の決め方（計算値。聞いて確かめていない）: ビジョンの中心から、ステージの床の中心まで 25 m、辺の中点まで約 45 m、角まで約 58.6 m。`MinDistance` 25 で床の中心は最大の音量、`MaxDistance` 60 でステージの角まで届く。Linear なので 60 m より遠くは聞こえない（南のアリーナの `rig-view-arena-s` の位置は約 66.9 m）

### カメラ

5 台とも同じ RenderTexture（`vision-live-texture`）に描く。`Enabled` が true のカメラだけが描く。

（下の表と回転の `cam-north`・`cam-east`・`cam-south`・`cam-west` の位置と回転は、子キー `round-screens` の前の値。`round-screens` で直した今の値は、[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「カメラ（round-screens）」にある。`cam-top` と、5 台の狙い・`FieldOfView`・`Enabled` の初期値・共通の `fields` は変えていない）

| key | 位置 | 狙い | `FieldOfView` | `Enabled`（`initialFields`） |
|---|---|---|---|---|
| `cam-north` | (5.0, 3.3, 32.1) | (0, 3.3, 0) | 30 | true |
| `cam-east` | (32.1, 3.3, −5.0) | (0, 3.3, 0) | 30 | false |
| `cam-south` | (−5.0, 3.3, −32.1) | (0, 3.3, 0) | 30 | false |
| `cam-west` | (−32.1, 3.3, 5.0) | (0, 3.3, 0) | 30 | false |
| `cam-top` | (0, 21.0, 0) | 真下。画像の上が北 | 70 | false |

- 回転（Slot の +Z を狙いへ向け、上を +Y にした値）: `cam-north` [0, −0.99701687, 0, 0.07718393]、`cam-east` [0, −0.65042011, 0, 0.75957467]、`cam-south` [0, 0.07718393, 0, 0.99701687]、`cam-west` [0, 0.75957467, 0, 0.65042011]、`cam-top` [0.70710678, 0, 0, 0.70710678]（X 軸まわり 90°。Slot の +Z が下、+Y が北、+X が東）
- 共通の `fields`: `Projection` Perspective、`NearClipping` 0.3、`FarClipping` 1000（外景の層 r 600 m まで入る）、`Clear` Skybox、`RenderTexture` は `vision-live-texture`、`Postprocessing`・`ScreenSpaceReflections`・`MotionBlur`・`RenderShadows` は false。カメラは各ユーザーの手元で描くので、描く量を減らす設定にした
- 横の 4 台の決め方: 中継カメラの機材（`broadcast-camera-<n・e・s・w>`、[配置の表](#配置の表)）の位置から、会場の中心の側へ 0.9 m 出した所に置いた（[円形のステージ（round-stage）](#円形のステージround-stage)で機材を半径 21.5 m の円周へ動かしたので、今は機材の前に無い。カメラの位置は子キー `round-screens` で直す）（直したこと: `round-screens` で、機材（r 21.5 m）から中心の側へ 0.9 m の r 20.6 m・同じ φ・y 3.3 に置き直した。機材の前に置き、狙いを (0, 3.3, 0) にする決め方は同じ）。機材のレンズは −Z の端（中心から 0.675 m）にあるので、カメラはレンズの約 0.2 m 先で、機材の中に入らない。高さは床から 1.5 m（y = 3.3）で、狙いはステージの中心の同じ高さ（演者の高さ 1〜2 m の中ほど）なので、画面の中心は水平になり、演者の高さが画面の中心に写る。計算では、ステージの中心で横に約 ±15 m が入り、スポーンの円（中心、半径 4 m）とマイク（z = 6）が画面の中に入る。向こう側のステージの外の観客席と看板が、画面の上半分の奥に写る（撮影で確かめた）（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)で、スポーンの円を (0, 1.81, −17)・半径 2.5 m へ動かし、中心にドラムライザーとドラムセットを置いた。狙いの (0, 3.3, 0) は、ドラムセットの外接する箱（y 2.3〜4.0）の中になった（計算値）。横の 4 台の映像は撮り直していない）
- 横の 4 台の画角: `FieldOfView` 30。縦の画角とみなして計算すると、ステージの中心（距離 約 32.5 m）で画面の上端は y ≈ 12 m で、ビジョン（y = 23.2 以上）は写らない（画面の中に画面が写り込まない）。撮影でも、ライブ映像にビジョンは写っていなかった（子キー `round-screens` の後は、ステージの中心までの距離が 20.6 m になり、枠と画像の面（y 27.00 以上）の頂点は、4 台とも視野に入らない（計算値））
- `cam-top` の決め方: ステージの中心の真上で、ビジョンの枠の下面（y = 23.2）より 2.2 m 下（子キー `round-screens` の後は、枠の下面は r 28.70〜29.50 の y 27.00 の円環で、中心の上には枠もスクリーンも無い。`cam-top` は変えていない）。トラスはステージの縁の上（±35 m）にあり、中心の上には無い（[円形のステージ（round-stage）](#円形のステージround-stage)の後は、トラスは円形の床の縁（半径 25 m）の約 10 m 外にある。トラスは子キー `round-rig` で作り直す。作り直した後は、リングの中心線が半径 23.5 m（床の縁の内側）で、中心の上にトラスが無いことは変わらない。[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)）。`FieldOfView` 70 を縦の画角とみなすと、床で南北 約 ±13 m・東西 約 ±24 m が写る（計算値）。この高さからステージの外の観客まで入れるには、横の画角が 120° を超えるので、`cam-top` には観客を入れていない
- `show-camera` の番号との対応は、0 `cam-north`・1 `cam-east`・2 `cam-south`・3 `cam-west`・4 `cam-top`（[演出の設定値と操作パネル（show-panel）](#演出の設定値と操作パネルshow-panel)の「設定値」）

### 駆動の受け口

ProtoFlux（`ScreenDrive`）と後の子が使う。すべて `initialFields` に置いた値か、宣言に書いていない値で、宣言はこれらを管理しない（駆動しても diff に更新が出ない）。初期値のままでは、描くカメラは `cam-north` の 1 台だけで、ライブ映像（`Index` 0）が映り、音は消音になる。今は `ScreenDrive` が `Playback` 以外のすべてを駆動し、`Playback` には書き込む（下の「ProtoFlux（show-screens）」）。

| 受け口（駆動先） | 型 | 初期値 | 動かすもの | 何から駆動するか |
|---|---|---|---|---|
| `$member:vision-texture-select.Index` | int | 0 | 4 面に映すもの（上の「材質と映すもの」の表） | `show-screen-source`。`ScreenDrive` が 0〜3 の外を 0 に直してから渡す。`AssetMultiplexer` 自体が範囲外の `Index` をどう扱うかは確かめていない（下の「確かめていないこと」） |
| `$member:cam-north-camera.Enabled`・`cam-east-camera`・`cam-south-camera`・`cam-west-camera`・`cam-top-camera` の `.Enabled` | bool | `cam-north` だけ true、ほかは false | 描くカメラ | `show-camera` と `show-screen-source`。`show-screen-source` が 0 のときだけ `show-camera` の 1 台を true、0 以外では 5 台とも false |
| `$member:vision-video.URL` | Uri | 空（null） | 動画の URL | `show-url`（string から Uri へ直す）。`show-screen-source` が 1 のときだけ渡し、ほかは null |
| `$member:vision-image.URL` | Uri | 空（null） | 画像の URL | `show-url`（同上）。`show-screen-source` が 2 のときだけ渡し、ほかは null |
| `$member:vision-audio.Volume` | float | 0 | 動画の音量 | `show-mute`（true で 0、false で 1） |
| `$member:vision-material.TintColor` | colorX | (1, 1, 1, 1) | 4 面の色（テクスチャに掛かる） | ライブ映像（0）は白。動画（1）・画像（2）は、渡す Uri が null（`show-url` が null・空の文字列・URL として読めない文字列）なら黒、ほかは白。模様（3）は `show-preset` の代表の色（[照明の演出（show-lighting）](#照明の演出show-lighting)の「プリセット」の「番号ごとの代表の色」）× ゆっくりした変化 × `show-brightness` |
| `$member:vision-video.Playback` | `SyncPlayback`（同期する値） | play false・loop false | 動画の再生とループ | 宣言では決められない。駆動ではなく、ホストだけが、動画の URL が null でない値に変わったときに 1 回、loop を on にして再生する（`ScreenDrive` の入力 `Playback` は `mode: source`） |

- `vision-material.Texture` は `vision-texture-select`（native の driver）が駆動するので、ProtoFlux から駆動しない
- 宣言が `fields` で管理する member（カメラの位置・画角、AudioOutput の距離、材質の `BlendMode` など）は駆動しない

### 撮影用のカメラ

`content/main.json` の `cameras` に足した 2 つ（`fieldOfView` 30、1280 × 720。位置、狙い）。既存のカメラは変えていない。

- `screens-view-stage-ne`: (24, 3.4, 24)、(0, 26.8, 0)。ステージの北東から、ビジョンの北の面と東の面（距離 約 41 m、仰角 約 35°）。[円形のステージ（round-stage）](#円形のステージround-stage)の後は、円形の床の外（中心から 33.9 m）で、アリーナの床から 3.4 m 上の宙にある。子キー `round-screens` で直す（直したこと: `round-screens` で、縁の (16.971, 3.4, 16.971)・狙い (−20.36, 39.0, −20.36)・`fieldOfView` 60 にした。向こう側の内向きの南と西の面が写る）
- `screens-view-stage-sw`: (−24, 3.4, −24)、(0, 26.8, 0)。ステージの南西から、南の面と西の面。round-stage の後は、`screens-view-stage-ne` と同じく円形の床の外の宙にある（直したこと: `round-screens` で、縁の (−16.971, 3.4, −16.971)・狙い (20.36, 39.0, 20.36)・`fieldOfView` 60 にした。内向きの北と東の面が写る）
- 子キー `round-screens` で、`screens-view-center-n`・`screens-view-arena-ne`・`screens-view-arena-sw` を足した（[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「カメラ（round-screens）」）

### 反映と撮影

- 反映前の diff（`studio_worktree.py run` の `--mode diff`。`--summary`・`--deletes-only`・`--changes-only`）は、作成 31（Slot 14・Component 17）、更新 0、削除 0、変更なし 1830、警告なし。すべて `Root/KisarazuMegaStage/Screens` の下で、asset は無い。apply は Slot 14・Component 17 を作り、apply の後の diff は 0 件（変更なし 1861）
- 撮影は `resoloop capture content/main.json --camera <カメラ> --output artifacts/show-screens-<名前>.jpg`（画像は Git の追跡外）。夜の環境光のままで、一時的な照明は置いていない（画面は Unlit で光る）
- 既定の状態（`cam-north` だけが描く、`Index` 0）: `screens-view-stage-ne`・`screens-view-stage-sw` で、4 面に `cam-north` の映像（南の観客席と看板「木更津メガステージ／KISARAZU MEGA STAGE」、手前に明るいステージの床）が写る。看板の文字は左から右へ読め、日本語が上で、空と観客席が上・床が下にある（左右・上下とも反転していない）。`rig-view-arena-s` では、南の面に同じ映像が小さく写る
- 反転の確かめ: 台帳の裁定のとおり、`vision-image` の `URL` を、ワールドにすでにある看板のテクスチャ（`sign-megastage-tex` の `URL`。observe で読んだ `local://` の URL）にし、`vision-texture-select` の `Index` を 2 にして撮った（`artifacts/show-screens-tmp-image-sign-screens-view-stage-ne.jpg`・`-sw.jpg`）。4 面とも「木更津メガステージ」が上の段、「KISARAZU MEGA STAGE」が下の段で、左から右へ読める
- `Index` 1（動画、URL 空）・2（画像、URL 空）では、画面は細かい暗い市松の模様（ほぼ黒）になった。`Index` 3 では、白と灰色の柔らかい斑の模様が写った
- カメラの切り替え: `Enabled` を一時的に書き換えて撮った。`cam-top` だけのとき（`artifacts/show-screens-tmp-cam-top-ne.jpg`）は、真上からのステージの床、中央のスポーンの円、その上（北）にマイク、下（南）の端にホログラム投影機が写り、画像の上が北になる（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)で、スポーンの円と光る円盤は (0, 1.81, −17)・半径 2.5 m へ動き、中央にはドラムライザーとドラムセットを置いた。`cam-top`（高さ 21.0、`FieldOfView` 70）が床（y 1.8）に写す範囲は、画角を縦・横のどちらとしても中心から南北に約 13.4 m 以内で、新しい円（z −19.5〜−14.5）は入らない見込み（計算値）。`cam-top` の映像は撮り直していない）。`cam-east` だけのときは西の看板「N◎VA」と観客席、`cam-south` だけのときは北の看板「KISARAZU MEGA STAGE」と観客席、`cam-west` だけのときは東の看板「N◎VA」と観客席が写り、どれも文字は反転していない
- 一時的に書いた値（`vision-image` の `URL`、`vision-texture-select` の `Index`、カメラ 5 台の `Enabled`）は、撮った後に初期値（`URL` 空、`Index` 0、`cam-north` だけ true）へ戻し、observe で初期値を確かめた。`show-*` の設定値には書いていない（observe で既定値のまま）。戻した後の diff は 0 件

### ProtoFlux（show-screens）

manifest `flux/resoloop.flux.json` の行 `screens`（`source` `ScreenDrive.pg`、`module` `ScreenDrive`）。`KisarazuMegaStage` の直下に Slot `ScreenDrive` として置かれる。module の名前を `Screens` にしなかった理由は、下の「ProtoFlux の事故と復旧」。`flux build` で 197 ノード（選択の待ちを足す前は 140。lighting-presets で代表の色 6・7 を足して 203）。表示の切り替え自体は Component（`vision-texture-select` の `AssetMultiplexer`）が行い、Flux は範囲の確かめ・条件・URL と選択の落ち着きの待ち・ホストだけの再生の書き込みを受け持つ（Component だけでは、待ちとホストに絞った書き込みを組めないため）。

| name | source | 入口 | 処理するユーザー | 値の種類 |
|---|---|---|---|---|
| `screens` | `ScreenDrive.pg`（module `ScreenDrive`） | データフロー（出力の Drive）、`LocalUpdate`、`FireOnObjectValueChange<Uri>`（`OnlyForUser` = `HostUser`） | Drive と `LocalUpdate` は各ユーザーが手元で評価する。`Playback` に書くのはホストだけ | 入力 7 つのうち設定値 6 つは読むだけで、`Playback` はホストの書き込みの対象。出力 10 個は Drive。Store は 12（URL の待ちの `_seenUrl`・`_seenAt`・`_settledUrl`、選択の待ちの `_seenSrc`・`_seenCam`・`_seenK`・`_selAt`、画面に渡す値の `_shownSrc`・`_shownCam`・`_shownK`・`_shownUrl`・`_shownAt`。どれもユーザーごとの値で同期しない）と、書き込まない 1 つ（`_noUri`、null の Uri）。同期する値に書くのは、ホストの `SetLoop`・`Play`（`vision-video.Playback`）だけ。設定値には書かない |

`bindings` は 17（`source` 7・`drive` 10。1 行に 1 つ。セッションの ID は書かない）:

| key | mode | target |
|---|---|---|
| `ScreenSource`・`Camera`・`Url`・`Mute`・`Preset`・`Brightness` | source | `show-screen-source`・`show-camera`・`show-url`・`show-mute`・`show-preset`・`show-brightness` の `$member:<key>.Value` |
| `Playback` | source | `$member:vision-video.Playback`（Flux の型は `SyncPlayback element`。グラフの中で `ObjectCast<SyncPlayback,IPlayable>` にして `SetLoop`・`Play` に渡す） |
| `TextureIndex` | drive | `$member:vision-texture-select.Index` |
| `CamNorth`・`CamEast`・`CamSouth`・`CamWest`・`CamTop` | drive | `$member:cam-north-camera.Enabled` など 5 台の `Enabled` |
| `VideoUrl`・`ImageUrl` | drive | `$member:vision-video.URL`・`$member:vision-image.URL` |
| `AudioVolume` | drive | `$member:vision-audio.Volume` |
| `ScreenTint` | drive | `$member:vision-material.TintColor` |

- 駆動するのは上の「駆動の受け口」の member だけ。`Lighting` が駆動する member（照明の「駆動の受け口」の 25 個（lighting-presets の後は 27 個）。ペンライトの材質は `Crowd` が駆動する。[観客の動き（show-crowd）](#観客の動きshow-crowd)）と、宣言が `fields` で管理する member は駆動しない。`vision-material.Texture` は `vision-texture-select` が駆動する
- 駆動を外したときに残る値: `ScreenDrive` のモジュールを消したとき（または deploy が途中で失敗したとき。deploy の出力は `atomic: false`）は、駆動していた 10 個（`vision-texture-select.Index`、カメラ 5 台の `Enabled`、`vision-video.URL`・`vision-image.URL`、`vision-audio.Volume`、`vision-material.TintColor`）に最後の値が残り、apply しても戻らない（宣言は `initialFields` の値を管理しない）。とくに、消音を外していたときは `Volume` 1 のまま残り、既定の消音が崩れる。deploy し直せば、新しいグラフが駆動を戻す（この子の deploy のたびに observe で確かめた）。モジュールを消したまま戻すときは、照明の節の「駆動を外したときの戻し方」と同じく、`resoloop component inspect '$component:<key>' --state .resoloop/state/world-kisarazu-megastage.json` で Component の ID を調べ、`resoloop component set <ID> <member> <値>` で初期値（`Index` 0、`cam-north-camera` だけ `Enabled` true でほかの 4 台は false、`Volume` 0、`TintColor` (1, 1, 1, 1)、URL 2 つは空）を書く。上の「反映と撮影」では、モジュールが無かったときに `URL`・`Index`・`Enabled` を書き換えて初期値に戻した。`Volume`・`TintColor` を書いて戻すことは試していない。`vision-video.Playback` は宣言で決められず、play true・loop true が残る
- 範囲外: `show-screen-source` の 0〜3 の外、`show-camera` の 0〜4 の外、`show-preset` の 0〜5 の外は、どれも 0 として扱う（`Init.pg` が直す既定値と同じ）。`ValueClamp<int>` は使わず、`if X < 0 or X > N then 0 else X` で確かめる（照明の「ProtoFlux」の件）。範囲外の値を書いて試してはいない（lighting-presets で `show-preset` の範囲を 0〜7 にし、8 と −1 でプリセット 0 の色になることを実機で確かめた。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「範囲と範囲外（lighting-presets）」）
- カメラ: `show-screen-source` が 0 のときだけ、`show-camera` の 1 台の `Enabled` が true。ほかの表示では 5 台とも false
- 選択の待ち: `show-screen-source`・`show-camera`・`show-preset`（範囲を確かめた後の値）は、URL と同じく `LocalUpdate` がユーザーごとの Store に写し、0.4 秒変わらなかったときだけ使う。画面に渡す値（この 3 つと、1.5 秒待った後の URL）を変えるのは、前に変えてから 0.4 秒たった後だけ。Store の値は `ContinuouslyChangingValueRelay<int>`・`ContinuouslyChangingObjectRelay<string>` で読む。同期する値には書かない。ボタンを押してから画面が変わるまで 0.4 秒遅れる（モジュールが始まるときも、最初の 0.4 秒はライブ映像）。理由は下の「明滅の回数」

URL の扱い:

- string から Uri へは `uri(...)`（`StringToAbsoluteURI` の node。`flux check` の hint で勧められた書き方。入力 `Input` が string、出力が Uri）で直す。`show-screen-source` が 1 のときは動画の provider だけ、2 のときは画像の provider だけに渡し、もう一方と、0・3 のときの両方は null にする（使わない provider に読み込ませない）
- 実機での扱い（下の「反映と撮影（show-screens の ProtoFlux）」）: 空の文字列と、URL として読めない文字列（「これは URL ではない」）は null になり、画面は黒になった。null の `show-url` は試していない（パネルからは空の文字列になる。null も null になる見込み）。どれでも、グラフは止まらず、その後の表示とカメラの切り替えが効いた
- 日本語を含む URL: パスに日本語を含む URL は、observe で `vision-image.URL`・`vision-video.URL` に日本語のまま表示された（`show-url` と同じ文字列）。Flux ではエスケープしていない（文字列全体をエスケープすると `://` まで変わるため）。読み込むときに `%XX` へ直されるかは確かめていない
- 長い URL: 1,974 文字の URL が、`vision-image.URL` に同じ長さ・同じ文字列で渡った
- 入力中の書き戻り: パネルの入力欄を inspect で読んだ。`TextEditor` の `Text` は入力欄の Text（`url-text`）を指し、`ValueCopy<string>`（`url-copy`）が WriteBack で、その `Content` を `show-url` に書き戻す。確定のときだけ書き戻す設定は無い（`FinishHandling` は `LeaveAsIs`。確定の通知 `EditingFinished`・`SubmitPressed` は SyncDelegate で、宣言を変えないと使えない）。このため、打つたびに `show-url` が書き戻ると判断した（構造からの判断で、打って確かめてはいない）。台帳の裁定に従い、`show-url` が 1.5 秒変わらなかったときだけ provider に渡す。待ちは `LocalUpdate`（各ユーザー、毎フレーム）が、ユーザーごとの Store だけに書いて行い、同期する値には書かない。Store の書き込みは dataflow の値を自動では更新しないので、`ContinuouslyChangingObjectRelay<string>` で読む（resoloop の例 `InertialMarker.pg` と同じ形）。打っている途中の URL は読み込まれず、打ち終えてから 1.5 秒後（画面に渡すのは、下の「明滅の回数」の 0.4 秒の間隔の後）に読み込みが始まる見込み（グラフを読んだ結論で、実機で打って確かめてはいない）。1 文字ごとに 1.5 秒より長く止まりながら打つと、途中の URL が落ち着いたものとして読み込まれうる
- 読み込めない URL（URL としては読めるもの。`.invalid` のドメイン）: Uri は null にならないので `TintColor` は白のままで、画面は provider の暗い市松の模様（ほぼ黒）になった。直前の看板の画像は残らなかった。provider の読み込みの状態は Flux で読んでいない。台帳の裁定どおり、黒にするのは null のときだけにした。利用者の確認で、この見え方（暗い市松の模様）は受け入れられたので、実装は変えていない。黒にしたいと言われたときの候補（node search で名前があることだけを確かめ、試していない）: 動画は、`Playback` を `IPlayable` にした値の `PlaybackState`・`ClipLengthFloat`（読み込めていない動画は長さが 0 になる見込み）。画像は、`$component:vision-image` を `mode: source` でつないだ `GetAsset<A>`・`Texture2D_Format`。どちらも Flux だけで読める。`AssetLoadProgress<A>` は `UsersAssetLoadProgress<A>` の Component が要る（`screens.json` に足せば使える）（2026-12-03 の子キー `round-screens` の撮影では、読み込めない動画の URL で 8 面が白一色になった。利用者の確認で受け入れた暗い市松の模様とは違う見え方で、原因は調べていない。画像の読み込めない URL は今も暗い市松の模様。黒にすることは子キー `show-sync` に持ち越した。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「確かめていないこと（round-screens）」）（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)では扱っていない。この子は `flux/` を変えないため。黒にする修正は残る）

消音: `vision-audio.Volume` は `show-mute` が true で 0、false で 1（observe で両方を確かめた）。

（変わったこと: [動画の音量のバー（screen-volume）](#動画の音量のバーscreen-volume)で、入力 `Volume`（`$member:show-volume.Value`、`source`）を足し、`AudioVolume` を、`show-mute` が true なら 0、false なら `show-volume` を 0〜1 に丸めた値（NaN は 0）にした。入力は 8 つ（設定値 7 つと `Playback`。上の表の「入力 7 つのうち設定値 6 つ」から 1 つ増えた）、`bindings` は 18（`source` 8・`drive` 10。上の「17」から 1 つ増えた）になった。上の「音の出口」の `Volume` と「駆動の受け口」の `vision-audio.Volume` の行も、この式で駆動される。上の「`flux build` で 197 ノード」（lighting-presets の後は 203）は当時の数で、今は 212。上の「駆動を外したときに残る値」で、消音を外していたときに残る `Volume` は、1 ではなく最後の音量（`show-volume` を丸めた値）になる）

動画の再生の状態（`Playback`）:

- ホストだけが書く。`FireOnObjectValueChange<Uri>` の `OnlyForUser` を `HostUser` にし、ホストの手元の動画の Uri（上の待ちの後に画面に渡す値）が変わったときに、null でなければ `SetLoop`（true）と `Play` を 1 回ずつ実行する。`uri(...)` は評価のたびに新しい Uri を作るので、変化の通知が毎フレーム発火して `Play` が走り続ける恐れがあった。実機では、URL を変えないまま、`Playback` の position が時刻どおりに進み続け、2 枚の撮影で映像が変わった。deploy の直後には position が 0 に戻ったので `Play` は先頭から再生し直す。このため、`Play` が毎フレーム走ってはいない（下の「反映と撮影（show-screens の ProtoFlux）」）。`FireOnObjectValueChange<Uri>` が Uri を値で比べるのか、ほかの仕組みで発火しないのかは調べていない
- 書く時点は、台帳の裁定の 2 つの候補のうち「URL が動画の provider に渡ったときの変化 1 回」にした。新しい URL のたびに最初から再生できる。グラフが始まるときは、待ちの Store が空から始まって Uri が null から変わるので、同じ経路で 1 回書かれる。deploy のときは実機で確かめた（deploy の直後に position が 0.25 に戻り、その後は時刻どおりに進んだ）。ワールドを開いたときも同じ経路で 1 回書かれる見込み（開き直しは試していない）。「play を立てたまま URL を変えても再生が続くか」という確かめていない挙動に頼らない
- 実機: `.invalid` の動画の URL を渡した後、observe で play true・loop true（position 0）になった。動画の URL が null に戻っても書き戻さないので、play true・loop true のまま残る。`Enabled` を直した後、利用者が入れた動画の URL で映像が再生された（下の「反映と撮影（show-screens の ProtoFlux）」）。音は、利用者の状態が消音（`Volume` 0）のままなので確かめていない

模様（3）と色:

- `TintColor` = 代表の色（照明の「プリセット」の「番号ごとの代表の色」の表）×（0.9 + 0.1 × cos(2π t / 8)）× Clamp01(`show-brightness`)。`t` は各ユーザーの手元の `WorldTimeFloat`。プリセット 5 は代表の色が (0, 0, 0) なので黒
- 色相を回す式（表の番号 3 の欄）は使っていない。色相が回ると明るさが大きく変わる（純色の緑と青では相対輝度が約 10 倍違う）ので、コントラストを低くするため 1 色にした
- `show-brightness` は模様にだけ掛ける。模様は「照明と連動する模様」で、照明の明るさに合わせる。ライブ映像・動画・画像は、映すものをそのまま見せるため掛けない
- 模様のテクスチャ（`vision-pattern-texture`）は止まった斑の模様（明るさ 0.6〜1.0）で、時間の変化は `TintColor` の波だけ

明滅の回数（定数からの計算）:

- 模様の波: 8 秒で 1 周（毎秒 0.125 周）。明るくなる・暗くなるの変化は 8 秒に 1 回ずつ（毎秒 0.25 回）で、幅は 0.8〜1.0 倍。変化はなめらか（cos）
- 画面に渡す値の切り替え（表示・カメラ・プリセットと、URL による黒と白）: 上の「選択の待ち」のとおり、画面に渡す値を変えるのは、前に変えてから 0.4 秒たった後だけ。1 人の操作者がボタンを続けて速く押しても、URL が選択の直後に落ち着いても、切り替わりは 0.4 秒に 1 回まで。どの 1 秒の間にも 3 回まで（0・0.4・0.8 秒）、平均で毎秒 2.5 回以下で、上限（1 秒に 3 回）を超えない。押すのをやめてから 0.4 秒たって、最後に選んだ値に変わる。渡す URL が変わるのは、`show-url` が 1.5 秒変わらなかったときだけ（毎秒 0.67 回以下）
- 数え方: この節は、明るくなる・暗くなるを 1 回ずつ数えている。明暗の 1 往復を 1 回と数えると、切り替えはどの 1 秒にも 1.5 回までで、模様の波（8 秒で 1 往復）を合わせても 1 秒に 3 回を超えない
- ライブ映像: 4 面に映る明るさの変化は、カメラの視野に入る照明の速さで決まる（照明の節の「目を横切る回数」と同じ考え方で、カメラの位置を目の位置とみなす。横のカメラは y 3.3 の高さから照明の光の筋を映し、その位置では模擬していない）。今の照明の値（明るさの周期は 4 秒以上、首振りは 8・12 秒。round-rig で 6 秒を 8 秒にした）なら上限の中に収まる見込み（画面の映像で回数は数えていない）。照明を速くする子は、その変化が 4 面に大きく映ることも考える
- 照明（`Lighting.pg`）のプリセットの切り替えには、この待ちが無い（`show-lighting` のファイルで、この子では変えていない）。下の「後の子に持ち越すこと（show-screens）」の `finish`

### ProtoFlux の事故と復旧

最初の deploy で、宣言の Slot を消した。記録（出力は、ワークスペースの作業ディレクトリの台帳の `B08`〜`B24`。Git の追跡外）:

- 起きたこと: 最初の版は module の名前を `Screens` にした（ファイル `Screens.pg`）。`flux deploy-manifest` は `screens` を `create`（理由「module has no deploy state」）と報告したが、`moduleSlotIdBefore` が宣言の Slot `screens`（名前 `Screens`）の ID だった（`B08-deploy-1.json`）。resoloop 0.2.0 の `deploy-manifest` は、deploy の記録が無いモジュールのとき、`parent` の下のモジュールと同じ名前の子を、Flux のモジュールかどうか確かめずに置き換える。`validate-manifest` は ok で、この重なりを確かめない
- 消えたもの: 宣言の Slot `screens` とその下のすべて（ビジョンの枠 `vision`、`vision-display` の下の画面の板 4 枚・材質・multiplexer・provider・音の出口・カメラ 5 台。復旧の diff で数えると Slot 17・Component 23）。ほかの直下の Slot（`Stage`・`Venue`・`Props`・`Rig`・`Show`・各 `*-providers`・`Init`・`Lighting`）は残った（`B09`）
- 消えた後の宣言の diff（`B11`）は、`$slot:screens` を、残ったモジュールの Slot（名前 `Screens`）に解決し直し、その下に作る計画だった（`Screens` の Slot そのものの作成が無い）。このまま apply すると、次の deploy でまた消えるので、apply しなかった
- 復旧（利用者が承認した手順）:
  1. module の名前を `ScreenDrive` にした。Flux-SDK は module の名前とファイル名が同じことを求める（`Screens.pg` のままでは check が「The module name ScreenDrive does not match the file name Screens.」で止まった）ので、ファイルも `ScreenDrive.pg` にした。manifest の `name` は `screens` のまま。`KisarazuMegaStage` の子に `ScreenDrive` が無いことを hierarchy で確かめた（`B12`）
  2. 削除の前に、対象のモジュールの Slot を確かめた（`B13`・`B14`）: ID、名前 `Screens`、親が `KisarazuMegaStage`、子孫の Slot 144 がすべて ProtoFlux のノードとモジュールの入出力・補助の Slot（`Init` のモジュールと同じ形）で、world の state に載った ID が無い、flux の deploy の記録の `screens` の `slotId` と一致
  3. そのモジュールの Slot 1 つだけを `resoloop slot delete` で消し、hierarchy で消えたことを確かめた（`B15`・`B16`）
  4. 宣言の diff（`--summary`・`--deletes-only`・`--changes-only`）は、作成 40（Slot 17・Component 23。`Root/KisarazuMegaStage/Screens` の Slot そのものの作成を含み、すべてその下）、更新 0、削除 0、変更なし 1821、asset の取り込み 0（`B17`）。apply は Slot 17・Component 23 を作り、更新・削除 0。apply の後の diff は 0 件（変更なし 1861）。observe で、最初の apply の後と同じ初期値（`Index` 0、`cam-north` だけ `Enabled`、`Volume` 0、URL 2 つが null、`TintColor` 白、`Playback` play false・loop false）に戻ったことを確かめた（`B18`〜`B20`）
  5. 名前を変えたモジュールを deploy した。`screens` は `update`（`moduleSlotIdBefore` は null）、`init`・`lighting` は `no-op`。hierarchy で、宣言の `Screens` が残り、`ScreenDrive` が新しくできたことを確かめた（`B23`・`B24`）
- 再発防止: 照明の「ProtoFlux」の、後の子が manifest に自分のモジュールを足すときの決まりに、module の名前を `parent` の子の Slot の名前と重ねない決まりを足した

### 反映と撮影（show-screens の ProtoFlux）

- `flux validate-manifest`: ok（`init` port 5・binding 5、`lighting` 35・35、`screens` 17・17）。`flux check flux/ScreenDrive.pg --project flux`: 診断 0
- `flux deploy-manifest`: 復旧の後に 4 回（名前を変えた版、コメントだけを直した版 2 つ（3 回目は利用者の 1 回目の確認の後）、選択の待ちを足した版）。どれも `init`・`lighting` は `no-op`、`screens` は `update`。2 回目からの `moduleSlotIdBefore` は前の `ScreenDrive` の Slot で、宣言の Slot ではない。`KisarazuMegaStage` の直下は 27（`Screens` と `ScreenDrive` が 1 つずつ）
- deploy の後の inspect: モジュールの入力 7 個の参照先（`Reference`）と、出力 10 個の Drive の先（`FieldDriveBase<T>` の proxy の `Drive`）が、deploy の結果の binding と全部一致し、observe で読んだ設定値と受け口の member の ID とも一致した。`FireOnObjectValueChange<Uri>` の `OnlyForUser` は `HostUser` の node、`Value` は動画の Uri の条件の node につながる。`SetLoop`・`Play` の `Target` は `Playback` を `IPlayable` にした node
- 宣言の diff は、deploy の後も撮影の後も、作成・更新・削除 0（変更なし 1861）。モジュールの Slot と、駆動された値は diff に出ない
- 撮影は、台帳の裁定のとおり `show-screen-source`・`show-camera`・`show-url`・`show-mute`・`show-preset` の `Value` を `resoloop component set` で書いて行った（パネルの操作の代わり）。外部の URL は使っていない（ワールドにある看板のテクスチャの `local://` の URL と、`.invalid` のドメインの URL だけ）。画像は `artifacts/show-screens-<名前>.jpg`（Git の追跡外）で、どれも画像を見て確かめた

| 設定 | 画像 | 見たこと・observe |
|---|---|---|
| ライブ映像、`show-camera` 0〜4 | `live-camera-0`〜`4`（`screens-view-stage-ne`） | 0 は南の観客席と看板「木更津メガステージ」、1 は西の看板「N◎VA」、2 は北の看板「木更津メガステージ」と床の機材、3 は東の看板「N◎VA」、4 は真上からの床とスポーンの円（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)で、スポーンの円は `cam-top` の範囲の外（z −19.5〜−14.5）へ動いた見込み（計算値。上の「カメラの切り替え」の注記）。撮り直していない）。番号ごとに映像が変わる。observe で、`Enabled` が true のカメラは毎回 1 台だけ（番号のカメラ） |
| 画像、看板のテクスチャの URL | `image-sign-ne`・`image-sign-sw` | 4 面に「木更津メガステージ／KISARAZU MEGA STAGE」が左から右へ読める。カメラは 5 台とも false、`vision-video.URL` は null |
| 画像、`.invalid` の URL・パスに日本語を含む `.invalid` の URL | `image-invalid-ne`・`image-invalid-ja-ne` | 暗い市松の模様（ほぼ黒）。直前の看板は残らない。`TintColor` は白 |
| 動画、同じ 2 つの URL | `video-invalid-ne`・`video-invalid-ja-ne` | 暗い市松の模様（ほぼ黒）。`vision-video.URL` だけに URL が入り、`vision-image.URL` は null。`Playback` は play true・loop true（2026-12-03 に、子キー `round-screens` の撮影で同じ 2 つの URL を入れると、8 面が白一色になった。下の利用者の確認で実際の動画を読み込んだ後の状態で、原因は調べていない。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「確かめていないこと（round-screens）」） |
| 動画、`show-mute` false → true | （observe だけ） | `vision-audio.Volume` が 1 → 0 |
| 読み込めない URL の後にライブ映像・カメラ 2 | `live-after-invalid-camera-2` | 北の観客席のライブ映像に戻る。`cam-south` だけが true |
| 読み込めない URL の後に `show-preset` 1 | `lighting-preset-1-after-invalid`（`rig-view-stage`） | 琥珀の光の筋が交差する（照明の表のプリセット 1）。`stage-light-color` は (1.0, 0.55, 0.2) |
| 画像、1,974 文字の `.invalid` の URL | `image-long-url-ne` | 暗い市松の模様。その後 `show-screen-source` 0・`show-camera` 4 で `cam-top` だけが true になった |
| 画像、URL として読めない文字列 | `image-not-a-uri-ne` | 黒（`TintColor` (0, 0, 0)、`vision-image.URL` は null） |
| 動画、空の文字列 | `video-empty-ne` | 黒（`TintColor` (0, 0, 0)） |
| 模様、`show-preset` 0〜5 | `pattern-preset-0`〜`5` | 0 白、1 琥珀、2 青、3 緑、4 紫の柔らかい斑の模様で、5 は黒。observe の `TintColor` は代表の色の 0.80〜0.99 倍（読んだ時刻で違う。波の幅 0.8〜1.0 の中）（6・7 は lighting-presets で代表の色を足した。observe の色の比だけを確かめ、模様は撮っていない。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「スクリーンの代表の色（lighting-presets）」） |
| 戻した後 | `final-default-sw` | `cam-north` のライブ映像 |

- `show-url` の 1.5 秒の待ちは、実機では確かめられなかった（`component set` と observe は 1 回にそれぞれ 2〜3 秒かかり、書いた直後に読んでも、待ちが終わった後の値になる）。確かめたのは、inspect で `LocalUpdate` の `OnUpdate` が待ちの処理につながり、`uri(...)` の入力が `ContinuouslyChangingObjectRelay<string>` であることと、グラフを読んだ結論だけ
- URL の空の値の表し方: 宣言の `initialFields` の null は observe で `"null"` と表示されたが、`ScreenDrive` が駆動した null は、observe の結果に値が無い形で返った。表示が違うので、`initialFields` の null が本当の null かは今も区別できていない。`ScreenDrive` は、null・空の文字列・URL として読めない文字列を、どれも null の Uri として扱う
- 撮った後に、設定値を既定値（`show-screen-source` 0・`show-camera` 0・`show-url` 空の文字列・`show-mute` true・`show-preset` 0）に戻し、observe で 8 個の設定値が既定値であることと、受け口が初期の状態（`Index` 0、`cam-north` だけ true、URL 2 つが null、`Volume` 0、`TintColor` 白）であることを確かめた。`Playback` は上のとおり play true・loop true のまま。戻した後の宣言の diff は 0 件
- 利用者の確認の後（`vision-video` の `Enabled` を直した後）: 設定値は利用者が入れた状態（`show-screen-source` 1、外部の動画サイトの URL、消音）のまま書かず、observe と撮影だけで確かめた。出力の名前（`C06` など）は、ワークスペースの作業ディレクトリの台帳の出力で、Git の追跡外。撮影は `artifacts/show-screens-video-user-<n>.jpg`・`artifacts/show-screens-video-user-after-deploy-<n>.jpg`（Git の追跡外。動画の中身は利用者が選んだもの）
  - apply の後: `Enabled` true。`Playback` の position は、約 47 秒の間に 20.9 → 24.2 → 27.4 → 46.3 → 58.4 → 67.9 と時刻どおりに進んだ（`C06`・`C07`・`C09`・`C11`）。約 14 秒あけた 2 枚（`video-user-1`・`-2`）で、4 面に写る動画の場面が変わった
  - コメントを直した版の deploy（`screens` だけ `update`）の前は position 137.6、deploy の直後は 0.25 で、その後 4.1 → 8.5 → 12.0 → 34.5 と進んだ（`C14`〜`C18`）。約 6 秒あけた 2 枚（`video-user-after-deploy-1`・`-2`）でも場面が変わった
  - `VideoTitle`・`CurrentPlaybackEngine`・`CurrentClockError` は、直す前も後も observe・inspect で値が返らず（値の無い形）、読めなかった。`Stream` false・`ForcePlaybackEngine` null・`ForceVideoStreamingServiceParsing` false のままで読み込めた
  - 宣言の diff は apply の後も deploy の後も 0 件。inspect でモジュールの binding 17 個が一致した
  - 利用者の実機の確認（2 回目）の答えは「すべて問題なし」: 動画が映って進む、消音を切ると音が出る、別の URL で先頭から再生される、画像が映る、読み込めない URL で黒か直前の表示のまま照明とカメラが効く、日本語を含む URL（利用者の報告）
  - その後、設定値を既定値（表示 0、URL 空）に戻したときの宣言の diff も 0 件（`C26-diff-after-restore`）。`vision-video` の `Enabled` を `fields` で持っても、URL が入った状態と空の状態のどちらでも diff に更新は出なかった
- 選択の待ちを足した版の deploy（`screens` だけ `update`、`init`・`lighting` は `no-op`）の後: inspect でモジュールの binding 17 個の参照先が一致し、宣言の diff 0 件。既定値の状態から `show-screen-source` を 3 にして 1.5 秒待ってから observe すると `Index` 3・カメラ 5 台 false、0 に戻して 1.5 秒待ってから observe すると `Index` 0・`cam-north` だけ true（出力 `D11`〜`D15`。台帳の出力で Git の追跡外）。0.4 秒の待ちそのもの（押してから変わるまでの時間、続けて押したときの間隔）は、`component set` と observe が 1 回にそれぞれ 1〜3 秒かかるので、実機では測っていない

### 確かめていないこと

- `vision-audio` の距離による音量の変わり方、動画の終わりでループして先頭に戻るか。映像の再生は撮影で、音が出ること・別の URL で先頭から再生されることは利用者の確認（2 回目）で確かめた
- 選択の 0.4 秒の待ちの実機での働き（押してから変わるまでの時間、続けて押したときの切り替わりの間隔）。グラフを読んだ結論と、切り替えが 1 回反映されたことだけを確かめた
- `FireOnObjectValueChange<Uri>` が Uri をどう比べるか（実機で先頭に戻り続けないことだけを確かめた）。ワールドを開き直したときに `Play` が 1 回書かれるか
- `vision-video` の `Enabled` が作った直後に false だった原因。ほかの Component を足す子でも同じことが起きるか
- 読み込めた画像・動画から、読み込めない URL に変えたときの見え方は、画像で 1 回だけ見た（直前の表示は残らず、暗い市松の模様）。動画では見ていない（2026-12-03 に、子キー `round-screens` の撮影で、上の表と同じ `.invalid` の動画の URL を入れると、8 面が白一色になった。上の「反映と撮影（show-screens の ProtoFlux）」の利用者の確認で実際の動画を読み込んだ後の状態で、この経路での観測になる。画像の読み込めない URL は暗い市松の模様のまま。原因は調べていない。黒にするのは子キー `show-sync` に持ち越した。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「確かめていないこと（round-screens）」）（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)では扱っていない。この子は `flux/` を変えないため。黒にする修正は残る）
- null の `show-url`。パネルの入力欄に実際に打ったときの書き戻りと、1.5 秒の待ちの実機での働き
- 範囲外の `show-screen-source`・`show-camera`・`show-preset` の表示（グラフを読んだ結論だけ。`show-preset` の 8 と −1 は、lighting-presets で実機で確かめた。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「範囲と範囲外（lighting-presets）」）。`AssetMultiplexer` 自体が範囲外の `Index` をどう扱うか（`ScreenDrive` は 0〜3 だけを渡すので、今の構成では範囲外の `Index` は入らない。モジュールを消したときに残る値は、上の「ProtoFlux（show-screens）」の「駆動を外したときに残る値」）
- カメラを 5 台とも止めたときに、RenderTexture（`vision-live-texture`）が直前の映像を保つか。止めている間は `Index` が 0 以外で、RenderTexture は映らないので、見え方には出ない見込み。ライブ映像に戻した直後の 1 フレームに古い映像が出るかは見ていない
- `FieldOfView` が縦の画角か横の画角か。上の画角の計算は縦の画角とみなした値
- 負荷: 描くカメラは 1 台だが、各ユーザーの手元で 1920 × 1080 に描く。`ScreenDrive` は各ユーザーが毎フレーム、`LocalUpdate` で文字列を比べ、`ContinuouslyChangingObjectRelay` のため `uri(...)` を毎フレーム評価する（URL が長いほど量が増える）。どれも測っていない
- 2 人以上での見え方（各ユーザーの手元の駆動、ホストだけの `Playback` の書き込みと途中で入ったユーザー、動画の再生位置の同期）、保存して開き直したとき（`initialFields` の値と駆動された値、`Playback` の値、モジュールが残ること、diff 0 件か）
- `cam-top` の東西の向きは、写った範囲に東西を見分ける目印が無く、画像では確かめていない。上下（北が上）は、マイクとホログラム投影機の位置で確かめた。同じ RenderTexture・材質・板を使う横のカメラの映像が反転していないので、回転の計算（X 軸まわり 90°）と合わせて、左右も反転しない見込み

### 後の子に持ち越すこと（show-screens）

- **`show-sync`**: 上の「確かめていないこと」の 2 人での見え方と、保存して開き直したとき。とくに、2 人目の手元でも同じ表示・カメラになること、ホストが動画の URL を渡したときに 2 人目も再生されること、途中で入ったユーザーの動画の位置、ホストが抜けたときの再生の書き込み（新しいホストで書かれるかは確かめていない）。パネルの入力欄に打ったときの書き戻りと 1.5 秒の待ち。範囲外の `show-screen-source` を書いて、ライブ映像として写ることも確かめる（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「ユーザーごとに計算するもの（show-sync）」に、途中で入ったユーザーの手元の待ちと表示を、グラフを読んだ結論として書いた。範囲外の `show-screen-source` は、この子の制約で、書いてよいのは `show-preset` だけだったため試していない。グラフでは、範囲外の値と 3 は URL を渡さない（読んだ結論）。2 人での見え方と入力欄の書き戻りは、利用者の確認を待つ。動画の再生と途中で入ったユーザーの再生位置、1.5 秒の待ちは、同じ節の利用者の一覧の任意の項目に入れた。ホストが抜けたときの再生の書き込みは、同じ節の「確かめていないこと（show-sync）」に残した）
- **`finish`**: 照明（`Lighting.pg`）のプリセットの切り替えに、この子の「選択の待ち」と同じ待ちが無い。1 人の操作者が `show-preset` を速く切り替えると、照明の明るさと色も同じ速さで変わる（ビジョンの模様は 0.4 秒の待ちで抑えた）。同じ形で直す。負荷（カメラの描画、毎フレームの URL の評価）。`Playback` は宣言で決められず、動画を一度選ぶと play true・loop true のまま残る（ほかの表示では動画の URL が null なので、再生されるものは無い）。パネルの `URL input` の Slot に `TextEditor` が 2 つあり、1 つは `Text` が空で使われていない（`show-panel` の構造の観察。変えていない）
- **`show-crowd`**: モジュールの名前は、照明の「ProtoFlux」の決まりのとおり、`KisarazuMegaStage` の子の Slot の名前と重ねない
- **Component を足す後の子**: 作った直後に inspect で `Enabled` を確かめる（`vision-video` は宣言に書かないと false で作られた）。動かすものなら、宣言の `fields` に `Enabled` true を書く

## 観客の動き（show-crowd）

観客の Slot 16 個（[近景の観客と下段スタンド](#近景の観客と下段スタンド)の「後の子が使う名前」の `crowd-<sector>-<g>`）を組ごとに上下と左右に小さく揺らせるよう、位置と回転を apply の管理から外し、駆動の受け口を 8 個足した。変えたのは `scripts/bundle_fragment.py`（引数 `--unmanaged-position`）、`content/megastage/bundles/arena-crowd-v1/fragment.json`（その script で作り直した）、`content/megastage/venue.json`（`arena-crowd` の下の受け口）。その後に、受け口 8 個とペンライトの材質 `penlight-material-<g>` の色を駆動する ProtoFlux（`flux/Crowd.pg`、module `Crowd`）を足した。観客は `show-bpm` に合わせて組ごとに位相をずらして上下・左右に小さく揺れ、ペンライトはプリセットごとの色で光り、明るさが組の順に時計回りの波になる（下の「ProtoFlux（show-crowd）」）。ペンライトは、利用者の判断（2026-12-03）でステージ照明（`Lighting`）から切り離し、`Crowd` だけが受け持つ（下の「ペンライトの切り離し」）。

### 宣言の構成

`venue.json` の `arena-crowd`（`Arena crowd`）の下に足した。`KisarazuMegaStage` の直下には Slot を足していない（照明の「ProtoFlux」の、モジュールの名前と直下の Slot の名前を重ねない決まり）。

| Slot の key（名前） | 位置・回転 | Component（key と型） |
|---|---|---|
| `crowd-drives`（`Crowd drives`） | 原点・回転なし（宣言に書いていない。inspect で確かめた） | なし。下の 8 つをまとめる |
| `crowd-bob-<g>-slot`（`Crowd bob <g>`、`g` は 0〜3） | 同じ | `crowd-bob-<g>`（`[FrooxEngine]FrooxEngine.ValueMultiDriver<float3>`） |
| `crowd-sway-<g>-slot`（`Crowd sway <g>`） | 同じ | `crowd-sway-<g>`（`[FrooxEngine]FrooxEngine.ValueMultiDriver<floatQ>`） |

- 1 つの Slot に受け口を 1 つ置いた（同じ型の Component を 1 つの Slot に置かない決まり）。書き方は `rig.json` の `light-yoke-<p>` と同じ形
- 受け口は観客の Slot を `$slot-member:` で参照するだけで、観客の Slot の場所（`crowd-cards` の下）と prototype `crowd` の形は変えていない

### 駆動の受け口

| 受け口（駆動先） | 型 | 既定値（`initialFields`） | 動かすもの | つなぎ方 |
|---|---|---|---|---|
| `$member:crowd-bob-<g>.Value`（`g` は 0〜3。Slot `crowd-bob-<g>-slot`） | `[FrooxEngine]FrooxEngine.ValueMultiDriver<float3>` | [0, 0, 0]（静止時の位置） | 組 `g` の 4 区画の観客の Slot `crowd-n-<g>`・`crowd-e-<g>`・`crowd-s-<g>`・`crowd-w-<g>` の位置。子のペンライト `penlight-<sector>-<g>` も一緒に動く | `Drives` に 4 つの `$slot-member:crowd-<sector>-<g>.Position` |
| `$member:crowd-sway-<g>.Value`（Slot `crowd-sway-<g>-slot`） | `[FrooxEngine]FrooxEngine.ValueMultiDriver<floatQ>` | [0, 0, 0, 1]（回転なし） | 同じ 4 つの Slot の回転。Slot の原点は会場の中心なので、会場の中心のまわりに回る | `Drives` に 4 つの `$slot-member:crowd-<sector>-<g>.Rotation` |

- `Drives` は `fields`、`Value` は `initialFields` に置いた。宣言が比べるのは `Drives` だけで、`Value` を駆動しても diff に出ない（照明の「駆動と宣言の管理」と同じ）。drive の binding は Component の member だけを対象にできるので、Flux は Slot の transform ではなく、受け口の `Value` を駆動する
- 4 区画の同じ組は同じ値で動く（上から見て 4 回対称）。組ごとの位相のずらし方は Flux が決める（下の「ProtoFlux（show-crowd）」）
- 上下の値: `Value` = (0, y, 0)。y は 0〜−0.06（[近景の観客と下段スタンド](#近景の観客と下段スタンド)の「後の子が使う名前」の決まり。上げると足が浮き、0.06 m より下げると足首から上が沈む）
- 左右の値: Y 軸まわりの角 θ で [0, sin(θ/2), 0, cos(θ/2)]。会場の中心から r m の観客は、横に約 r × θ（θ は rad）ずれる。計算値で、θ = 0.02° のとき、アリーナの最前列（約 43 m）で 1.5 cm、外側の縁（69 m）で 2.4 cm、下段スタンドの背の壁（113.2 m）で 4.0 cm。θ = 1° では 43 m で 75 cm になり、数 cm の揺れには大きすぎる
- 受け口の数: 上下 4・左右 4 の計 8。16 個の Slot を 1 つずつ動かさず、組で動かす

### 駆動と宣言の管理

- `arena-crowd-v1/fragment.json` を、上の「断片への変換」のコマンドで作り直した。変わったのは、16 個の `crowd-<sector>-<g>` に `managedFields`（`scale` だけ）が付いたことだけ（`git diff --stat` で、`arena-crowd-v1` の中で変わったのは `fragment.json` の 48 行の追加だけ）。ペンライトの Slot と、ほかの bundle は変えていない
- 宣言の位置 (0, 0, 0) と回転 [0, 0, 0, 1] は断片に残る。apply は以後、16 個の Slot の位置と回転を書かず、`scale` だけを書く
- 管理を外した直後の diff（受け口を足す変更と一緒に測った）に、観客の Slot の更新は出なかった（下の「反映と確かめ」の更新 0）。管理を外した時点の実機の位置と回転は、宣言の値と同じ静止時の値だった（その後は `Crowd` が受け口を通して動かす）
- 受け口を既定値以外にした状態（組 0 の位置を (0, −0.05, 0)、回転を Y 軸まわり 0.02°）でも、宣言の diff は 0 件だった。管理下の transform を駆動したときに毎回出る更新（照明の「駆動と宣言の管理」）は出ない
- 駆動を外したときに残る値: 受け口の `ValueMultiDriver<T>` は常に 4 つの Slot を駆動するので、受け口を駆動する Flux を外すと、受け口の `Value` の最後の値が残り、観客はその位置と回転のままになる。宣言は `Value` を管理しないので、apply しても戻らない。Flux を足す前に、Flux が無い状態で、`resoloop component set <ID> Value <値>` で `Value` を既定値に書くと、16 個の Slot が静止時の値に戻ることを確かめた（下の「受け口の確かめ」）

### 反映と確かめ

- 反映の前に、studio worktree の root で `resoloop hierarchy --under '$slot:root' --state .resoloop/state/world-kisarazu-megastage.json --depth 1 --url ws://localhost:<ポート>` を実行した（このときは 56225）。`KisarazuMegaStage` の直下は 27（`Stage`・`Venue`・`Props`・`Rig`・`Show`・`Screens`・各 `*-providers`・`Init`・`Lighting`・`ScreenDrive`）で、`Crowd` は無い
- 反映前の diff（`studio_worktree.py run` の `--mode diff`、`--summary`）は、作成 17（Slot 9・Component 8。すべて `Root/KisarazuMegaStage/Venue/Arena crowd/Crowd drives` の下）、更新 0、削除 0、変更なし 1861、警告なし。asset は無い。apply は Slot 9・Component 8 を作り、更新・削除 0。apply の後の diff は 0 件（変更なし 1878）
- inspect: 8 個の受け口は、どれも `Enabled` true で、`Value` は既定値（[0, 0, 0]・[0, 0, 0, 1]）。`Drives` の 4 つの参照先は、4 つの観客の Slot の `Position`（`crowd-bob-<g>`）と `Rotation`（`crowd-sway-<g>`）の member の ID と一致した。Slot の inspect には、member が駆動されているかの印が無いので、駆動されていることは、この ID の一致と下の「受け口の確かめ」の値の変化で確かめた
- 宣言の上限（`content/main.json` の `limits.expandedNodes`）は変えていない。`resoloop validate content/main.json` は上限を上げずに通った

受け口の確かめ（台帳の裁定のとおり、この Task の受け口の `Value` だけを `resoloop component set` で一時的に書いた。Flux はまだ無い）:

- `crowd-bob-0` の `Value` を (0, −0.05, 0) にすると、`crowd-n-0`・`crowd-e-0`・`crowd-s-0`・`crowd-w-0` の位置が (0, −0.05, 0) になり、組 1 の `crowd-n-1` などは (0, 0, 0) のままだった（inspect）
- 続けて `crowd-sway-0` の `Value` を Y 軸まわり 0.02°（[0, 0.00017453, 0, 1]）にすると、組 0 の 4 つの回転が同じ値になり、組 1 は回転なしのままだった
- その状態で宣言の diff は 0 件（変更なし 1878）
- 2 つの `Value` を既定値に戻すと、16 個の Slot はどれも位置 (0, 0, 0)・回転なしに戻り（inspect）、diff は 0 件（変更なし 1878）

撮影（`resoloop capture content/main.json --camera <カメラ> --output artifacts/show-crowd-<カメラ>.jpg`。画像は Git の追跡外）:

- `edge-s`: 観客のカードは、前の撮影（`artifacts/layers-near-edge-s.jpg`、近景の制作のとき）と同じ位置に写り、手前の列の人の並びも同じ。ペンライトは、今のプリセット 0（客電）の色で白く写る（observe で `show-preset` 0、`penlight-material-0` の `TintColor` (0.85, 0.85, 0.8)、`penlight-level-0` 1.0）
- `rig-view-arena-s`: 手前の観客のカードと白いペンライトが写り、カードの欠けやずれは見えない
- どちらも受け口が既定値の状態で撮った（Flux を足す前）。揺らした状態の撮影は、下の「反映と撮影（show-crowd の ProtoFlux）」

### ProtoFlux（show-crowd）

manifest `flux/resoloop.flux.json` の行 `crowd`（`source` `Crowd.pg`、`module` `Crowd`）。`KisarazuMegaStage` の直下に Slot `Crowd` として置かれる（照明の「ProtoFlux」の決まりのとおり、deploy の前に直下に `Crowd` という名前の子が無いことを hierarchy で確かめた）。`flux build` で 282 ノード（下の「ペンライトの切り離し」の前は 206、さらに前の motion の切り替えの待ちを足す前は 174）。Flux は拍の数の積み上げ、`show-preset` と `show-crowd-motion` の待ち、波の値、ペンライトの色を受け持つ。観客の Slot は受け口の `ValueMultiDriver<T>` を通して、ペンライトは材質の `TintColor` を直接駆動して動かす（BPM を変えても跳ばない位相を、同期しないユーザーごとの Store に積み上げるため、Flux にした）。

| name | source | 入口 | 処理するユーザー | 値の種類 |
|---|---|---|---|---|
| `crowd` | `Crowd.pg`（module `Crowd`） | データフロー（出力の Drive）と `LocalUpdate` | 各ユーザーが手元で評価する | 入力 3 つ（`show-bpm`・`show-crowd-motion`・`show-preset`）は読むだけ。出力 12 個は Drive。Store は 7 つ（拍の数の `_beat`、選択の待ちの `_seenK`・`_seenOff`・`_selAt`・`_shownK`・`_shownOff`・`_shownAt`。どれもユーザーごとの値で同期しない）。同期する値には書かない |

`bindings` は 15（`source` 3・`drive` 12。1 行に 1 つ。セッションの ID は書かない）:

| key | mode | target |
|---|---|---|
| `Bpm`・`Motion`・`Preset` | source | `$member:show-bpm.Value`・`$member:show-crowd-motion.Value`・`$member:show-preset.Value` |
| `Bob0`〜`Bob3` | drive | `$member:crowd-bob-<g>.Value`（float3） |
| `Sway0`〜`Sway3` | drive | `$member:crowd-sway-<g>.Value`（floatQ） |
| `Penlight0`〜`Penlight3` | drive | `$member:penlight-material-<g>.TintColor`（colorX） |

- `dependsOn` は書いていない（ほかのモジュールの出力を使わない）。`show-preset` は `Lighting`・`ScreenDrive` も読むが、どれも `mode: source` で読むだけ
- 12 個はどれも `Crowd` だけが駆動する。ペンライトの材質は `Crowd` だけが駆動し、`Lighting` は駆動も読み取りもしない（照明の「ProtoFlux」の決まり）

### ペンライトの切り離し

利用者の実機の確認（2026-12-03、暗転のプリセット 5 で見た）で、ペンライトが光って見えず、明るさの波もまったく見えなかった。それまでは `Lighting` がペンライトの材質の色を駆動し、`Crowd` は明るさの受け口 `penlight-level-<g>`（0.45〜1.0 の波）を駆動して、`Lighting` がそれを 0〜1 に丸めてプリセットの色に掛けていた。

- 原因: どのプリセットでもペンライトの色は 1 以下で、暗転では暗い桃色 (0.3, 0.1, 0.24) だった。加算の材質で光って見える明るさにならず、`Crowd` の側は明るさを下げることしかできなかった
- 利用者の判断: ペンライトをこの子で光らせる、ペンライトとステージ照明の仕組みを分ける、波を見えるようにする
- 変えたこと:
  - `Lighting.pg` から、ペンライトの入力 4 つ（`PenlightLevel<g>`）と出力 4 つ（`Penlight<g>`）と、ペンライトの色の表を外した。ステージ照明（光の筋・実際のライト・回転）の式と値は変えていない
  - manifest の `lighting` の行から、ペンライトの `bindings` 8 個を外した。`crowd` の行は、出力を `penlight-level-<g>` の 4 つから `penlight-material-<g>.TintColor` の 4 つに替え、入力に `show-preset` を足した
  - `Crowd.pg` がペンライトの色の表を持ち、`show-preset` で選んだ色に倍率と波を掛けて、材質の `TintColor` を直接駆動する
  - `rig.json` から、使わなくなった受け口 `penlight-level-<g>`（`light-drives` の下の Slot `penlight-level-<g>-slot` と `ValueField<float>` の 4 組）を消した
- 反映は 3 段に分けた（下の「反映と撮影（show-crowd の ProtoFlux）」）。1 つの member を 2 つのモジュールが同時に駆動しないため、また `Lighting` が読む受け口を先に消さないため

ペンライトの色の表（Linear の RGB。組 0〜3。元は `show-lighting` がプリセットの表に書いた色で、暗転だけを替えた）:

| 番号 | 名前 | 組 0〜3 の色 |
|---|---|---|
| 0 | 客電 | 4 組とも (0.85, 0.85, 0.8)（白） |
| 1 | 暖色 | (1.0, 0.35, 0.05)・(1.0, 0.75, 0.05)・(1.0, 0.1, 0.05)・(1.0, 0.55, 0.25)（橙・黄・赤・薄橙） |
| 2 | 寒色 | (0.1, 0.4, 1.0)・(0.1, 0.9, 1.0)・(0.4, 0.2, 1.0)・(0.6, 0.85, 1.0)（青・水色・藍・薄青） |
| 3 | 虹色の追いかけ | (1.0, 0.1, 0.1)・(0.1, 1.0, 0.2)・(0.1, 0.3, 1.0)・(1.0, 0.9, 0.1)（赤・緑・青・黄） |
| 4 | ゆっくりした明滅 | (0.75, 0.15, 1.0)・(1.0, 0.3, 0.8)・(0.5, 0.2, 1.0)・(1.0, 0.5, 0.9)（紫・桃・菫・薄桃） |
| 5 | 暗転 | 4 組とも (1.0, 0.35, 0.8)（既定の桃色。暗くしない。暗い会場で光るのはペンライトだけ） |

- 材質の `TintColor` = 表の色 × 倍率 4.0 × 波の値（0.2〜1.0）。波の山と、揺れを切ったときは表の色の 4 倍（たとえば暗転で (4.0, 1.4, 3.2)）になる。加算の材質なので、1 より大きい値で光って見える
- 倍率の選び方: 揺れを切った状態（波の値 1.0）で、倍率 1・2・4・8 の版をそれぞれ deploy し、`edge-s` でプリセット 5 と 0 を撮って比べた（`artifacts/show-crowd-glow-<倍率>-p<番号>.jpg`、並べた画像は `artifacts/show-crowd-glow-compare-p5.png`・`-p0.png`）
  - 1: 切り離す前のいちばん明るい状態と同じ。プリセット 5 では淡い桃色の棒、0 では白い棒で、光って見えない
  - 2: 棒は明るくなるが、周りのにじみ（撮影のブルーム）は小さい
  - 4: 棒の周りがにじんで光って見え、プリセット 5 では桃色が残る。0 では白く光る
  - 8: 棒の芯が白く飛び、プリセット 0 ではにじみが手前の観客の顔まで覆う
  - 色が残ったまま光って見える 4 を選んだ。倍率は `Crowd.pg` の `_glow`
- 色の表を変えるときは、`Crowd.pg` の 4 つの色の並び（プリセット 0〜5）の同じ番号を直し、この表も直す
- `show-preset` が 0 未満・5 より大きいときはプリセット 0 の色にする（`Lighting.pg` と同じく、比べる式で確かめる。`ValueClamp<int>` は使わない。照明の「ProtoFlux」の件）。範囲外の値は実機で試していない（lighting-presets で 6・7 を足したが、`Crowd.pg` は変えていないので、6・7 でもペンライトはプリセット 0 の色と動きになる。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「範囲と範囲外（lighting-presets）」）

### 拍の位相と波

拍の位相（拍の数 b）:

- 各ユーザーの手元の Store `_beat`（float）に、`LocalUpdate`（各ユーザーで毎フレーム 1 回）が `DeltaTime` × BPM / 60 を足す。足した値 x は x − 4 × floor(x / 4) で 0〜4（1 小節 = 4 拍）に戻し、値が大きくならないようにする。下の 3 つの波は 1・2・4 拍で繰り返すので、4 の倍数を引いても形は変わらない。長いフレームで 4 拍より多く進んでも、1 回で 0〜4 に戻る（グラフを読んだ結論）
- 時刻と BPM の積ではなく、毎フレームの増分を積み上げるので、BPM を変えると進む速さだけが変わり、揺れの位置は跳ばない（グラフを読んだ結論。BPM を変えた瞬間の値は実機で見ていない。下の「確かめていないこと」）
- Store の書き込みは dataflow の値を自動では更新しないので、`ContinuouslyChangingValueRelay<T>` で読む（`ScreenDrive.pg` と、resoloop の例 `InertialMarker.pg` と同じ形）
- ユーザーごとに位相はそろわない: Store はユーザーごとの値で、グラフがそのユーザーの手元で始まったときに 0 から積み上げる。同期しない毎フレームの動きなので、各ユーザーが自分の画面で一貫して見えればよいとした（台帳の裁定）。2 人で見た様子は確かめていない

式と定数（g は組 0〜3）:

| 出力 | 式 | 周期 | 範囲 |
|---|---|---|---|
| `crowd-bob-<g>` | (0, y, 0)、y = −0.06 ×（0.5 − 0.5 × cos(2π(b − g/4))） | 1 拍で 1 往復 | y は 0〜−0.06 m。上には動かない |
| `crowd-sway-<g>` | Y 軸まわりの角 θ = 0.00044 × sin(π(b − g/4)) rad の回転 [0, sin(θ/2), 0, cos(θ/2)] | 2 拍で 1 往復 | θ は ±0.00044 rad |
| `penlight-material-<g>.TintColor` | 表の色 × 4.0 × L、L = 0.6 + 0.4 × cos(2π(b/4 − g/4)) | 1 小節（4 拍）で 1 周 | L は 0.2〜1.0 |

- 組の位相差: 上下と左右は組ごとに拍の 1/4、ペンライトは小節の 1/4（1 拍）ずつ遅らせる。組 0〜3 は区画の中を時計回りに並ぶ（[近景の観客と下段スタンド](#近景の観客と下段スタンド)の「後の子が使う名前」）ので、ペンライトの明るさの山は、組 g−1 の 1 拍後に組 g に来て、区画の中を時計回りに進む。組 3 の 1 拍後には隣の区画の組 0 に山が来るので、4 つの区画の波がそろって会場を時計回りに回る。上下と左右の山も同じ向きに 1/4 拍ずつ進む
- 波の幅: 0.2〜1.0（いちばん暗いときは山の 5 分の 1）。切り離す前の 0.45〜1.0 では、利用者の実機の確認で波が見えなかったので広げた。谷でも表の色の 0.8 倍で、切り離す前のいちばん明るい状態に近い明るさは残る。周期（1 小節で 1 周）と組の位相差は変えていない
- 左右の大きさ: θ の最大は 0.00044 rad。会場の中心から r m の観客は横に約 r × θ ずれるので、下段スタンドの背の壁（113.2 m）で 4.98 cm、アリーナの外側の縁（69 m）で 3.0 cm、最前列（約 43 m）で 1.9 cm（計算値。子キー `round-arena` で詰めた後の最前列（カードの中心 28.5 m）では 1.3 cm）
- 定数は `Crowd.pg` の `_bobDepth`（0.06）・`_swayMax`（0.00044）・`_waveMid`（0.6）・`_waveHalf`（0.4）・`_glow`（4.0）にまとめた。組 0〜3 の 4 つのブロックは同じ形を手で書き写したもので、違うのは組の番号、位相のずれ（上下は g × π/2、左右は g × π/4、ペンライトは g × π/2）、ペンライトの色の並びだけ。変えるときは 4 つとも同じように直す（`Crowd.pg` のコメント。`Lighting.pg` と同じ決まり）。ブロックの数は組の数（4）から増やさない
- 上下を深くする、左右を大きくする、ペンライトの波を速くする・深くするときは、上の範囲（足が浮かない・沈まない、ずれは数 cm）と下の明滅の回数を確かめ直す

### 明滅の回数と選択の待ち

明滅の回数（定数からの計算。照明・スクリーンの節と同じく、明るくなる・暗くなるを 1 回ずつ数える）:

| BPM | ペンライトの波 | 明るさの変化 |
|---|---|---|
| 60（下限） | 毎秒 0.25 周 | 毎秒 0.5 回 |
| 120（既定、範囲外のとき） | 毎秒 0.5 周 | 毎秒 1.0 回 |
| 180（上限） | 毎秒 0.75 周 | 毎秒 1.5 回 |

- どの BPM でも上限（1 秒に 3 回）の半分以下。波はなめらか（cos）で、急に切り替わる値は無い。波の幅を広げても周期は変えていないので、回数は変わらない
- 上下と左右は位置と向きの動き（180 BPM で上下は毎秒 3 往復）で、明るさは変えない。ペンライトは観客の Slot の子なので一緒に動く。床や視点は動かさない
- 段の変化: ペンライトの色と明るさが段で変わるのは、`show-preset` の切り替え（表の色が替わる）と `show-crowd-motion` の切り替え（波の値と 1.0 の間）だけで、どちらも `Crowd` の中の 1 つの待ち（下の「選択の待ち」）を通る。ペンライトの材質を駆動するのは `Crowd` だけなので、ペンライトの段の変化の回数は `Crowd` の中で数え切れる。使う値を変えるのは、前にどちらかを変えてから 0.4 秒たった後だけなので、1 人の操作者がプリセットと揺れのボタンを交互に速く押しても、段の変化はどの 1 秒の間にも 3 回まで（0・0.4・0.8 秒）、平均で毎秒 2.5 回以下で、上限（1 秒に 3 回）を超えない
- 数え方: この節は、明るくなる・暗くなるを 1 回ずつ数えている。明暗の 1 往復を 1 回と数えると、段の変化はどの 1 秒にも 1.5 回まで、ペンライトの波は 180 BPM で毎秒 0.75 回で、合わせても 1 秒に 2.25 回で 3 回を超えない（スクリーンの節の「明滅の回数」と同じ形）。明るくなる・暗くなるを 1 回ずつ数えたまま上の上限どうしを足すと 3 回を超える数になる（段の変化 3 回と波の毎秒 1.5 回。揺れを切っている間は波が止まるので、実際に加わるのは揺れている間の分だけ）。スクリーンの節と同じく、段の変化と波を合わせるときは往復で数えた。プリセットの切り替えで色が替わっても明るさがほとんど変わらないこともあるが、どれも 1 回と数えた
- ステージ照明: プリセットの切り替えは光の筋と実際のライトをすぐに変える（`Lighting` には待ちが無い。[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「後の子に持ち越すこと（show-screens）」の `finish`）。ペンライトは 0.4 秒遅れて替わる。照明の切り替えはペンライトの回数に入らない

選択の待ち（`ScreenDrive.pg` の「選択の待ち」と同じ仕組み）:

- `LocalUpdate`（各ユーザー、毎フレーム）が、範囲を確かめた `show-preset` と、`show-crowd-motion` の反対の値（切った状態なら true）を、ユーザーごとの Store `_seenK`・`_seenOff` に写す。どちらかが変わったら、その時刻を `_selAt` に書く（1 つの待ちを始め直す）
- 0.4 秒どちらも変わらなかったときだけ、出力が使う値 `_shownK`・`_shownOff` に 2 つ一緒に移す。移すのは、前に移してから 0.4 秒たった後だけ（`_shownAt`）。同期する値には書かない。時刻は `WorldTimeDouble`
- Store の始めの値（0 と false）が既定の設定（プリセット 0、揺れあり）に当たるように、motion は反対の値（切った状態）を持つ。既定の設定のままグラフが始まるとき（deploy のとき、ユーザーが入ったとき）は、待たずに最初から揺れ、値の変化も無い（グラフを読んだ結論。途中で入ったユーザーでは確かめていない）。設定が既定でないままグラフが始まったときは、最初の 0.4 秒だけ既定の値（プリセット 0 の色、揺れあり）で動いてから、設定の値になる（グラフを読んだ結論）
- 拍の数の積み上げと待ちは互いに依存しないので、1 つの `LocalUpdate` の中で順に行う（実機のグラフで、`LocalUpdate` の `OnUpdate` は `Sequence` につながり、その `Calls` は拍の数の書き込みと、待ちの `If` の順）。ペンライトの色の `ValueMultiplex<colorX>` の `Index` は `_shownK` を、12 個の出力の `ValueConditional<T>` の `Condition` は `_shownOff` を反対にした値を、どちらも `ContinuouslyChangingValueRelay<T>` を通して読む
- 操作から見え方が変わるまで 0.4 秒遅れる。0.4 秒の中で切り替えて戻したときは、見え方は変わらない
- 0.4 秒の待ちそのもの（押してから変わるまでの時間、続けて押したときの間隔）は、`component set` と observe が 1 回にそれぞれ数秒かかるので、実機では測れない。上の働きはグラフを読んだ結論で、実機では、設定を書いて 1 秒以上待つと書いた値に従うことを確かめた（下の「反映と撮影（show-crowd の ProtoFlux）」）

`show-crowd-motion` と範囲外の BPM:

- false のとき（上の待ちの後）: 上下は (0, 0, 0)、左右は回転なし [0, 0, 0, 1]、ペンライトは波を止めて表の色 × 4.0（波の値 1.0）。`if _on then … else …`（`ValueConditional<T>`。`_on` は待った後の値）で切り替える。拍の数は false の間も積み上げ続けるので、true に戻すと、その時の位相から揺れと波が始まる（切り替えた時に 1 回だけ値が変わる。グラフを読んだ結論で、true に戻した後に動くことは observe で確かめた）
- `show-bpm` が 60 より小さい、180 より大きい、NaN のときは 120 として扱う（範囲を比べる式は NaN では成り立たないので、NaN も 120 になる）。`Init.pg` が範囲外の値を直すのは、ホストがワールドを始めるときだけなので、その間の値に備える。実機では 0 を書いて確かめた（下）。NaN と 180 より大きい値は試していない
- `ValueClamp` は使わず、比べる式で範囲を確かめる（照明の「ProtoFlux」の `ValueClamp<int>` の件）

駆動を外したときに残る値: `Crowd` のモジュールを消したとき（または deploy が途中で失敗したとき。deploy の出力は `atomic: false`）は、8 個の受け口とペンライトの材質の `TintColor` に最後の値が残り、観客はその位置と回転のまま、ペンライトはその色と明るさ（1 より大きい値のこともある）のままになる。宣言は `initialFields` の値を管理しないので、apply しても戻らない。戻し方は、上の「駆動と宣言の管理」と照明の「確かめていないこと」の「駆動を外したときの戻し方」と同じく、`component set` で既定値（(0, 0, 0)・[0, 0, 0, 1]・ペンライトは (1.0, 0.35, 0.8, 1)）を書く。モジュールを消して戻すことは試していない

### 反映と撮影（show-crowd の ProtoFlux）

出力の名前（`B05`・`C19` など）は、ワークスペースの作業ディレクトリの台帳の出力で、Git の追跡外。

ペンライトの切り離しの反映（3 段。`C10`〜`C54`）:

- 反映の前の設定値は既定値ではなかった（`show-preset` 4・`show-bpm` 108.13。`C11`）。比べるために、`show-preset` を 0 と 3 にして、`Rig` の受け口（ヨーク 8・ヘッド 8・光の筋の材質 8・`stage-light-color`）を 1 回の inspect で読んだ（`C14`）
- (1) `Lighting.pg` と manifest の `lighting` の行だけを変えた。`flux check flux/Lighting.pg`: 診断 0。`flux build`: 755 ノード。`flux validate-manifest`: ok（`init` 5・5、`lighting` 27・27、`screens` 17・17、`crowd` 14・14）。deploy の前の直下は 28。`flux deploy-manifest`: `lighting` が `update`、ほかの 3 つは `no-op`。直下は 28 のままで、入れ替わったのは `Lighting` の Slot だけ（`C19`・`C20`）
  - ステージ照明の値: プリセット 0 では、25 個の受け口の値が、変える前と 1 つずつ同じだった（ペンライトの明るさの受け口 4 個だけが違い、これは `Crowd` の波）。プリセット 3 では、変える前も後も、25 個が `Lighting.pg` の式に 1 つの時刻 t で合い、最大の差は前が 1.2e-3・1.3e-3、後が 1.9e-3・1.5e-3（2 回ずつ。t の探し方の刻みと float の精度の差で、前と同じ大きさ）（`C14`・`C22`）
  - ペンライトの材質の `TintColor` は、`Lighting` が最後に書いた値（プリセット 3 の色 × その時の明るさ）のまま止まった。2 秒あけた 2 回の observe で同じ値で、`penlight-level-<g>` は変わり続けた（`C23`）。`Lighting` が駆動をやめた
- (2) `Crowd.pg` と manifest の `crowd` の行を変えた。`flux check flux/Crowd.pg`: 診断 0。`flux build`: 282 ノード。`flux validate-manifest`: ok（`crowd` 15・15）。上の倍率の比べのために 4 回 deploy し、最後に倍率 4.0 で deploy した。どれも `crowd` だけが `update`、ほかの 3 つは `no-op`。直下は 28 のままで、入れ替わったのは `Crowd` の Slot だけ（`C27`・`C28`・`C33`・`C34`）
  - inspect（`C35`〜`C37`）: 入力 3 個と出力 12 個の参照先は、deploy の結果の binding 15 個と全部一致した。`LocalUpdate` → `Sequence`（`_beat` への書き込み、待ちの `If` の順）。待ちの `ValueWrite` は `_seenK`（値は範囲を確かめた `show-preset`）・`_seenOff`・`_selAt` と、`_shownK`（値は `_seenK`）・`_shownOff`・`_shownAt`。`_k`・`_off` の `ContinuouslyChangingValueRelay<T>` は `_shownK`・`_shownOff` を読む。`_glow` は 4
  - 値（`penlight-materials` の 4 つの材質を 1 回の inspect で読んだ。`C38`・`C42`）: 揺れを切ったプリセット 0 で 4 組とも (3.4, 3.4, 3.2)。揺れているときは、プリセット 0〜5 のどれでも、4 組の色が表の色 × 4.0 × L に合い（差は 1e-7 以下）、4 つの L は上の式で 1 つの b に合った（差は 6e-5 以下）。L はどれも 0.2〜1.0 の中
- (3) `rig.json` から `penlight-level-<g>` を消した。`resoloop validate`: ok（slots 663）。diff（`C51`）: 削除 4（`Root/KisarazuMegaStage/Rig/Light drives/Penlight level 0`〜`3` の Slot。中の `ValueField<float>` は Slot と一緒に消える）、作成 0・更新 0・名前の変更 0、変更なし 1870。apply（`--prune --yes` を `studio_worktree.py run` の後ろに渡した。`C52`）で 4 つの Slot を消した。apply の後の diff は 0 件（変更なし 1870。`C53`）。`light-drives` の下はヨークとヘッドの 16 だけになった（`C54`）

撮影（`resoloop capture content/main.json --camera edge-s --output artifacts/show-crowd-penlight-p<番号>.jpg` など。画像は Git の追跡外。並べた画像は手前の観客を 2 倍に拡大した）:

- プリセット 0〜5（揺れあり。`artifacts/show-crowd-penlight-p0.jpg`〜`p5.jpg`、並べた画像は `show-crowd-penlight-p0-2-crops.png`・`-p3-5-crops.png`）: どのプリセットでも、ペンライトが周りににじんで光って見え、表の色が残った（0 は白、1 は左が黄・右が赤、2 は左が水色・右が紫、3 は左が緑・右が青、4 は桃・菫、5 は桃色）。暗転の 5 でも光った。画面の左右は主に組 1 と組 2 なので、色の違う 2 組が並んで写る
- 波（プリセット 5、`artifacts/show-crowd-penlight-wave-edge-s-1.jpg`・`-2.jpg`、並べた画像は `-crops.png`）: 1 枚目は左右とも明るく、2 枚目は左（組 1）が暗く右（組 2）が明るい。手前の観客の帯（y 380〜559）のペンライトの光（線形の輝度のうち 0.25 を超えた分の和）は、揺れを切ったときと比べて、1 枚目が左 0.81 倍・右 0.79 倍、2 枚目が左 0.12 倍・右 0.57 倍（`C49`）。2 枚の画素の差（差が 12 を超えた画素）は 291,954（`C49`）
- `overhead` でも 2 回撮ったが、上から見るとペンライトの棒が細い点になり、波は見分けられなかった（根拠にしていない）
- 揺れを切ったとき（プリセット 5、`artifacts/show-crowd-penlight-still-edge-s-1.jpg`・`-2.jpg`）: 書いてから 1.5 秒後の 2 回の observe で、4 つの材質はどれも (4.0, 1.4, 3.2)、`crowd-bob-0` は (0, 0, 0)、`crowd-sway-2` は [0, 0, 0, 1]（`C47`）。約 3 秒あけた 2 枚の画素の差は 1,292（最大の差 24。描画と JPEG の揺らぎの大きさ）で、波は止まった（`C49`）。左右のペンライトの光の比は 2 枚とも 1.000 倍

利用者の確認（2026-12-03、切り離した後の版を実機でパネルを操作して見た）: 次の 3 点を確かめ、「すべて問題なし」と答えた。

- プリセット 0〜5（暗転を含む）のどれでも、ペンライトが光って見える
- 揺れが ON のとき、ペンライトの明るさの波が分かる
- 揺れが OFF のとき、波が止まる
- 確かめたのはこの 3 点だけ。揺れの見え方の細部（足元の沈み、カードの重なり、ペンライトの棒と手のずれ）は、利用者の答えに含まれていない。どの画面（VR かデスクトップか）と描画の設定で見たかは記録していない（下の「確かめていないこと」）

切り離す前の反映（明るさの受け口 `penlight-level-<g>` を駆動した版。後で上のとおり置き換えた。ペンライトの値は今の版と違う）:

- 反映の前: `KisarazuMegaStage` の直下は 27 で、`Crowd` という名前の子は無かった（`B05`。上の「反映と確かめ」と同じ hierarchy のコマンド）。宣言の diff は 0 件（変更なし 1878）
- `flux validate-manifest`: ok（`init` port 5・binding 5、`lighting` 35・35、`screens` 17・17、`crowd` 14・14）。`flux check flux/Crowd.pg --project flux`: 診断 0
- `flux deploy-manifest`: `crowd` が `create`（理由「module has no deploy state」。`moduleSlotIdBefore` は無い）、`init`・`lighting`・`screens` は `no-op`。`parentSlotId` は `KisarazuMegaStage`。deploy の後の直下は 28 で、増えたのは `Crowd` だけ、消えた子は無い（`Screens`・`ScreenDrive` などは残った。`B08`）
- deploy の後の inspect（`B10`）: モジュールの入力 2 個の参照先（`GlobalReference` の `Reference`）と、出力 12 個の Drive の先（`FieldDriveBase<T>` の proxy の `Drive`）が、deploy の結果の binding と全部一致した。`LocalUpdate` の `OnUpdate` は `ValueWrite<float>` につながり、その `Variable` は Store `_beat`（`StoredValue<float>`）。`ContinuouslyChangingValueRelay<float>` の入力も同じ Store
- 宣言の diff（`studio_worktree.py run` の `--mode diff`）は、deploy の後も、すべての確かめの後も、作成・更新・削除 0（変更なし 1878）。モジュールの Slot と、駆動された値は diff に出ない
- motion の切り替えの待ちを足した後の反映（`B51`〜`B61`）: `flux check` で診断 0、`flux build` で 206 ノード、`flux validate-manifest` は ok（4 つとも上と同じ数）。`flux deploy-manifest` で `crowd` が `update`、ほかの 3 つは `no-op`。直下は 28 のままで、入れ替わったのは `Crowd` の Slot だけ。inspect で、入力 2 個と出力 12 個の参照先は binding と全部一致し、出力の `Condition` は待った後の値につながった

値の確かめ（切り離す前の版。既定値 `show-bpm` 120・`show-crowd-motion` true）:

- observe で 12 個の受け口を約 80 秒あけて 2 回読むと、値はすべて変わり、上下は 0〜−0.06、左右の角は ±0.00044 rad の中、ペンライトの明るさは当時の範囲 0.45〜1.0 の中だった。x・z は 0。observe は 1 回に 5〜7 秒かかり、受け口を 1 つずつ別の時に読むので、同じ回の組どうしを比べる根拠にはしなかった
- 同じ時の値: `crowd-drives` の Slot を 1 回の inspect（`--depth 2 --members`）で読むと、8 個の受け口の値が同じ時の値として返る。8 個の値は、組 g の位相を b − g/4 とした上の式で、1 つの b に合った（40 回読み、正規化した残差はどれも 1e-7 以下）。`light-drives` の `penlight-level-<g>` 4 個も、当時の式（0.725 + 0.275 × cos）で同じく 1 つの b に合った（2 回）
- 観客の Slot: `arena-crowd` を 1 回の inspect で読み、16 個の `crowd-<sector>-<g>` の `Position`・`Rotation` が、同じ時の `crowd-bob-<g>`・`crowd-sway-<g>` の `Value` と全部同じ値だった（4 区画の同じ組は同じ値）

撮影（切り離す前の版。`show-preset` 0 で光の筋は止まっている。`resoloop capture content/main.json --camera <カメラ> --output artifacts/show-crowd-<状態>-<カメラ>-<n>.jpg`）。揺れのずれは数 cm なので、2 枚を画像として見たうえで、画素の差（3 つの色のうち最も大きい差が 12 を超えた画素）を数えた:

| 状態 | カメラ | 2 枚の間隔 | 差が 12 を超えた画素 | 場所 |
|---|---|---|---|---|
| 揺れている（true） | `edge-s` | 約 6 秒 | 180,004（19.5 %。40 を超えたもの 37,909） | 観客の上（画像の高さで分けて、スタンドの帯 y 180〜379 が 55,431、アリーナの帯 y 380〜559 が 124,566）。ステージの縁と床の帯（y 560〜）は 0、上端の帯（y 0〜179）は 7。看板には出ない（差の画像で確かめた） |
| 揺れている（true） | `overhead` | 約 7 秒 | 128,770（14.0 %） | アリーナとスタンドの観客の輪の上。ステージ・看板には出ない（同じ） |
| 止まっている（false） | `edge-s` | 約 7 秒 | 812（0.09 %。最大の差 23、40 を超えたもの 0） | 観客の細かい絵の上に散らばる |
| 止まっている（false） | `overhead` | 約 8 秒 | 1,736（0.19 %。最大の差 22） | 同じ |

- 止まっているときの小さな差は、描画と JPEG の揺らぎと判断した。Flux を足す前（受け口が既定値で何も動いていない時）の `edge-s`（`artifacts/show-crowd-edge-s.jpg`）と、false にした後の `edge-s` を比べても、同じ大きさ（848 画素、最大の差 24）だった。false の間、16 個の Slot の位置と回転は静止時の値と同じだった（hierarchy）
- 画像を見て: 2 枚とも観客・ペンライト・光の筋・看板が同じ配置で写り、揺れのずれは目では見分けられない。手前の観客を 2 倍に拡大して、止まっている 1 枚と揺れている 2 枚を並べると（`artifacts/show-crowd-edge-s-crops.png`）、揺れている 2 枚ではペンライトの白い棒が暗く写る。止まっている 1 枚でも、ペンライトは光って見えない淡い白い棒だった（切り離した理由の 1 つ）

`show-crowd-motion` の確かめ（台帳の裁定のとおり、設定値を `resoloop component set` で一時的に書いた）:

- 切り離す前の版: false にし、約 2 秒待ってから observe で 2 回読むと、12 個の受け口はどれも (0, 0, 0)・[0, 0, 0, 1]・1 だった。true に戻すと、observe の 2 回で値が変わり、範囲の中だった。motion の切り替えの待ちを足した後も、false・true を書いて 1.5 秒待った後に同じ結果だった（`B62`〜`B66`）
- 今の版: 上の「ペンライトの切り離しの反映」の撮影のとおり

BPM の確かめ（切り離す前の版。拍の数の積み上げは今の版でも変えていない。同じく `show-bpm` を一時的に書いた）:

- `show-bpm` を 60・180・0 にし、それぞれ observe で 2 回読んだ。どの値でも、受け口は時間で変わり、上の範囲の中だった
- 進む速さ: observe の 2 回の値からは、読む時刻が粗いので速さが分からない。代わりに、`crowd-drives` の inspect を続けて 8〜10 回読み（1 回に約 2.5 秒）、各回の b（上下と左右は 1・2 拍で繰り返すので、2 を法とした値）と読み終えた時刻から、すべての回に最もよく合う速さ（拍/秒、−4〜4）を探した

| `show-bpm` | 最もよく合う速さ | BPM に直すと | 合い方（1 で全部一致） | 次に合う速さ（合い方） |
|---|---|---|---|---|
| 120（既定） | 1.982 拍/秒 | 118.9 | 0.981 | 2.690（0.927） |
| 60 | 1.000 拍/秒 | 60.0 | 0.999 | 0.191（0.985） |
| 180 | 2.997 拍/秒 | 179.8 | 0.995 | 3.777（0.926） |
| 0（範囲外） | 1.994 拍/秒 | 119.6 | 0.971 | 1.272（0.855） |

- 速さは BPM / 60 になり、範囲外の 0 では 120 として動いた。逆向きの速さは合い方が低かった（120 で −1.985 拍/秒が 0.779）。b は時間とともに増えるので、組 0 → 3 の順に遅れて進む（時計回り）
- 読んだ時刻は inspect のコマンドを終えた時刻で、0.1〜0.2 秒ほどずれうる。次に合う速さとの差は大きくないが、どれも設定した BPM の速さが最もよく合った

設定値を戻した: どの確かめの後も、`show-preset`・`show-crowd-motion`・`show-bpm` を既定値（0・true・120）に戻し、observe で 8 個の設定値がすべて既定値（`show-preset` 0・`show-brightness` 1・`show-screen-source` 0・`show-camera` 0・`show-url` 空の文字列・`show-mute` true・`show-crowd-motion` true・`show-bpm` 120）であることを確かめた。その後の宣言の diff は 0 件（変更なし 1870。切り離す前は 1878）

### 確かめていないこと

- ペンライトの見え方の違い: VR とデスクトップの画面の違いと、利用者ごとの描画の設定（にじみの強さなど）での見え方。光って見えることと波が分かることは、利用者の確認（上の「反映と撮影（show-crowd の ProtoFlux）」）で 1 人の画面について確かめたが、どの画面と設定で見たかは記録していない。2 人以上での見え方は下の箇条
- 揺らしたときの見え方の細部（足元の沈み、カードの重なり、ペンライトの棒と手のずれ）。揺れは数 cm で、撮影の画像では目で見分けられない。利用者の確認の 3 点には含まれていない
- 2 人以上での見え方。各ユーザーの手元で拍の数が積み上がり、位相がユーザーごとにそろわないこと、観客の位置と回転とペンライトの色と明るさが同期されないこと、途中で入ったユーザーの手元でも動くこと。確かめたのは 1 人（このセッションのホスト）での構造と値だけで、`component set` で書いた値は同期する値への一時的な書き込みだった
- パネルの BPM のスライダーをドラッグしたとき（BPM が連続して変わるとき）に、揺れが跳ばないこと。BPM を変えた瞬間の値は、observe と inspect が遅いので見ていない（グラフを読んだ結論だけ）
- 長いフレーム（4 拍より長い間止まった後）の戻り方（グラフを読んだ結論だけ）。`show-bpm` が NaN・180 より大きいとき（0 だけを試した）。`show-preset` が範囲外のとき
- 選択の待ちの時間（押してから見え方が変わるまでの 0.4 秒、続けて押したときに変わる間隔）と、設定が既定でないままグラフが始まったときに最初の 0.4 秒だけ既定の値で動くこと。グラフを読んだ結論だけ
- 保存して開き直したとき: `managedFields` から外した位置と回転、受け口とペンライトの材質の値、モジュールが残って駆動が続くこと、開き直した後の宣言の diff が 0 件か
- 新しいワールドで初めて作るとき、位置を `managedFields` から外した Slot に宣言の位置が入るか。回転は照明の「駆動と宣言の管理」で確かめたが、位置では試していない
- Flux のモジュールを消したとき（または deploy が途中で失敗したとき）の残る値と戻し方。上の「駆動と宣言の管理」の戻し方は、Flux が無い状態で `Value` を書いて確かめたもので、Flux を外した後には試していない
- 負荷: 受け口 8 個が 16 個の Slot を駆動し、各ユーザーが `Crowd` のグラフ（282 ノード。`LocalUpdate` の Store の書き込み（毎フレームの拍の数と、切り替えたときの待ちの Store）と Drive 12 個）を毎フレーム評価する。1 より大きい色の加算のペンライト（13,346 個。子キー `round-arena` の後は 15,226 個）とにじみの描画の負荷も測っていない

### 後の子に持ち越すこと（show-crowd）

- **`show-sync`**: 上の 2 人での見え方（各ユーザーの手元で揺れとペンライトの波が動き、位相がユーザーごとにそろわなくても見え方として問題が無いか）、パネルの BPM のスライダーをドラッグしたときに揺れが跳ばないこと、保存して開き直したとき（モジュールが残って駆動が続く、受け口とペンライトの材質の値、宣言の diff 0 件）。範囲外の `show-bpm`（たとえば 0）が 120 として動くことと、開き直して `Init.pg` が 120 に直すことも一緒に確かめる。`show-bpm` の NaN と 180 を超える値は試していない（0 だけを試した）ので、そこで試す。範囲外の `show-preset` でペンライトがプリセット 0 の色になることも一緒に確かめる（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)で、`show-preset` 9 のときに、ペンライトの材質の色がプリセット 0 の色 × 4.0 になることを実機で確かめた（`show-crowd-motion` は false のままで、波は止まっている。書く前の 7 でも同じ色。`Crowd.pg` は 5 を超える値を 0 として扱うので、7 と 9 は区別できない）。範囲外の `show-bpm`（0）と `Init.pg` の書き戻しは、保存して開き直す確認と一緒に行う（台帳の裁定で許された場合）。`show-bpm` の NaN と 180 を超える値は、同じ節の「確かめていないこと（show-sync）」に残した。2 人での見え方と、保存して開き直したときは、利用者の確認を待つ。BPM のスライダーをドラッグしたときに揺れが跳ばないことは、同じ節の利用者の一覧の任意の項目に入れた）
- **`finish`**: 負荷（16 個の Slot の駆動、各ユーザーの毎フレームの評価、光るペンライトの描画）。照明のプリセットの切り替えに待ちを足すとき（[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「後の子に持ち越すこと（show-screens）」）は、ペンライトを数えなくてよい。ペンライトの段の変化は `Crowd` の 1 つの待ちからだけ出る。ペンライトの色や明るさを変える子は、`Crowd` の待ちの中で回数を数え直す

## 円形のステージ（round-stage）

ステージを、会場の中心（原点）を中心とする直径 50 m（半径 25 m）の円形にした。床の上面は y = 1.8 m のまま。柵・見えない壁・バリケード帯を取り除き、縁から落ちた人がアリーナの床で止まり、南のスロープからステージへ戻れるように作った。ステージの上と縁の機材は、台数を変えずに円周へ置き直した。宣言は `content/megastage/stage.json`（床と台）、`content/megastage/venue.json`（アリーナの床の衝突判定とスロープ）、`content/main.json`（prototype `solid-cylinder` とカメラ）、`content/megastage/props.json`（機材の位置と向き）、`content/megastage/show.json`（パネルの位置）。方角は北 = +Z、東 = +X で、角度 φ は北（+Z）から東（+X）へ測る（位置は (r sin φ, y, r cos φ)）。

### 床と台

床 `floor` と台 `stage-base` を、`main.json` に足した prototype `solid-cylinder` の円柱にした。見た目は `FrooxEngine.CylinderMesh`（`Radius`・`Height`・`Sides`）、衝突判定は `FrooxEngine.CylinderCollider`（`Radius`・`Height`・`CharacterCollider` = true）。型とメンバーは `resoloop type query` で確かめた。`CylinderCollider` の `Type` の既定値は `Static` で、四角の床の `BoxCollider` と同じ。

| key | 半径 | 高さ | Slot の位置（y） | 上下の範囲（y） | 辺の数 | Component の key |
|---|---|---|---|---|---|---|
| `floor` | 25 m | 0.3 m | 1.65 | 1.5〜1.8 | 128 | `floor-cylinder-mesh`・`floor-cylinder-collider` |
| `stage-base` | 25 m | 1.5 m | 0.75 | 0〜1.5 | 128 | `stage-base-cylinder-mesh`・`stage-base-cylinder-collider` |

- 辺の数 128: 1 辺は約 1.23 m で、辺の中点は半径 25 m の円から約 7.5 mm 内側にある（計算値）。`CylinderCollider` には辺の数のメンバーが無く、半径 25 m の値だけを持つ。見た目と衝突判定の縁のずれは、この 7.5 mm の程度と見ている（0.2 m 未満の条件）
- 上下の範囲は、円柱が Slot の位置を中心に上下へ高さの半分ずつ広がるとして決めた（四角の床・台と同じ Slot の位置）。見た目は、スロープの正面と横から撮った画像で、床の縁とスロープの上端がそろい、台が床の上に出ていないことを見た。床の衝突判定の上を、利用者が実機で縁まで歩けた（下の「確かめたこと（利用者の確認）」）。上面の高さを値では測っていない（下の「確かめていないこと」）
- 台にも衝突判定を付けた（四角のときは見た目だけだった）。見えない壁を取り除いたので、アリーナに落ちた人が台の中（床の下）へ入り込まないようにするため
- Component の key を変えた理由: 同じ key のまま型を変えると、resoloop 0.2.0 の diff は、今ある Component の型（`BoxMesh`・`BoxCollider`）でメンバーを確かめ、`APPLY_VALIDATION_FAILED`（`COMPONENT_MEMBER_NOT_FOUND`。`Radius`・`Height`・`Sides` が無い）で止まった。`type check --manifest` は通るので、宣言だけを見る検査では分からない。Slot の key（`floor`・`stage-base`）は保ち、Component の key を `<key>-cylinder-mesh`・`<key>-cylinder-collider` にした。前の `floor-mesh`・`floor-collider`・`stage-base-mesh` は `--prune` で消えた。`MeshRenderer` は同じ Component のまま、`Mesh` の参照だけが新しい `CylinderMesh` に変わった
- 変わったこと: [床と段の質感（surfaces）](#床と段の質感surfaces)で、`floor`・`stage-base` の `CylinderMesh` と `MeshRenderer` を外し、見た目を bundle `stage-surfaces-v1` の mesh（上面・ふち・台の側面。円周の分割は同じ 128）に替えた。`CylinderCollider` の key と値は変えていない。材質 `stage-floor-mat`・`stage-base-mat` と、下の「落ちたときの扱い」のアリーナの床・スロープの板の材質には、テクスチャを貼った（スロープの材質は明示の宣言に書き直し、色は画像の色になった）

### 取り除いたもの

- 柵 `fence-n`・`fence-e`・`fence-s`・`fence-w`
- 見えない壁 `stage-walls`（`wall-n`・`wall-e`・`wall-s`・`wall-w`）
- バリケード帯 `barricade`（`barricade-n`・`barricade-e`・`barricade-s`・`barricade-w`）
- 材質 `fence-mat`・`barricade-mat`（Slot `fence-mat-slot`・`barricade-mat-slot` ごと）

`main.json` の prototype `wall` は使われなくなったが、この子では prototype を足すだけにしたので残した。この節より前の記述にある「縁の柵」「壁の内側の面（±37.2 m）」は、取り除く前の配置のこと。バリケード帯の代わりのロープと支柱は、子キー `round-arena` が置く。

### 落ちたときの扱い

- **アリーナの床:** `venue.json` の `arena-ground` を prototype `box` から `solid-box` にし、`BoxCollider`（key `arena-ground-collider`、140 × 0.2 × 140 m、`CharacterCollider` = true）を付けた。大きさと位置（中心 y −0.1、上面 y = 0）は変えていない。縁から落ちた人が、この上面で止まるようにした（利用者が実機で、縁から落ちてこの床で止まることを確かめた。下の「確かめたこと（利用者の確認）」）
- **アリーナの床の外（直していない）:** 止まる床は、この 140 m 四方（x・z = −70〜+70）だけ。宣言の JSON で置いた衝突判定は、床 `floor`・台 `stage-base`・`arena-ground`・スロープの 4 つだけで、観客・下段スタンド・機材などの bundle（`fragment.json`）には衝突判定が無い（下段スタンドは「衝突判定は付けない」）。テンプレートの床 `Root/Ground` も消してある（[world-setup.md の「消した Slot」](world-setup.md#消した-slot)）。そのため、アリーナに落ちた人が観客のカードの中を外へ歩き、この正方形の外へ出ると、受け止める床が無く落ち続ける。そこからスロープでは戻れない。壁があった間は歩いてアリーナへ出られなかったので、壁を取り除いたことで届くようになった経路。実機では試していない。直すのは子キー `round-arena`（下の「後の子に持ち越すこと（round-stage）」）（変わったこと: `round-arena` では直さなかった。子キー `finish`（#18）で、見た目の無い衝突判定だけの床 `arena-outer-floor`（1,400 m 四方、上面 y = 0）を `venue.json` に足した。`arena-ground` は変えていない。[アリーナの外の床（finish）](#アリーナの外の床finish)）
- **スロープ:** `venue.json` の `Venue` の下に、Slot `stage-ramp`（名前 `Stage ramp`、ObjectRoot `stage-ramp-root`）を置いた。南の縁の外（φ = 180°）に 1 本。子は材質の Slot `stage-ramp-mat-slot`（材質 `stage-ramp-mat`）と、板 `stage-ramp-deck`（`BoxMesh`・`MeshRenderer`・`BoxCollider`。`BoxCollider` は `CharacterCollider` = true）

| 項目 | 値 |
|---|---|
| 中心線 | x = 0（φ = 180°） |
| 幅 | 3.0 m（x = −1.5〜+1.5） |
| 勾配 | 約 12.68°（水平に 8.0 m 進んで 1.8 m 上がる。tan = 0.225） |
| 上端 | 上面が z = −24.95 で y = 1.8（床の縁の 0.05 m 内側）。幅の両端（x = ±1.5）で床の縁は z = −24.955 なので、縁との間に隙間ができない。中央（x = 0）の床の縁 z = −25 では、スロープの上面が床の上面より約 1 cm 低い（計算値）。利用者が実機で、スロープを歩いて上り、床に戻れた（下の「確かめたこと（利用者の確認）」） |
| 下端 | 上面が z = −32.95 で y = 0。そこから水平に 0.3 m 先（z = −33.25）までは、アリーナの床の下に埋めた |
| 板 | 3.0 × 0.2 × 8.5075 m。Slot の位置 (0, 0.768689, −29.078049)、回転は X 軸まわり −12.68°（[−0.11043153, 0, 0, 0.99388373]） |
| 中心からの水平の範囲 | 24.95〜33.25 m |
| 材質 | prototype `material-emissive`。AlbedoColor (0.45, 0.45, 0.48)、EmissiveColor (0.08, 0.09, 0.12)。夜でも暗い床・地面と見分けられるように少し光らせた（取り除いた柵に近い色） |

- 使い方: アリーナに落ちたら、ステージの南（中心から南へ 25〜33 m）にある明るい灰色のスロープを北へ上る。スロープの上端は、ステージの床の縁につながるように置いた。歩いて上り、床に戻れることは、利用者が実機で確かめた（下の「確かめたこと（利用者の確認）」）
- **後の子が使う場所（`round-arena`・`speakers`）:** スロープの範囲は x = −1.5〜+1.5、z = −33.25〜−24.95（地面から上に出るのは z = −32.95 から北）。観客・ロープ・支柱・アリーナの床に置く機材は、この範囲と、その両側の 1.5 m（x = −3〜+3）、下端から南へ 3 m（z = −36.25 まで）を空けて置く
- 縁の演出機とサブウーファーは、スロープの上端の前を空ける角度に並べた（下の「機材の置き直し」）

### カメラ

- `edge-n`・`edge-e`・`edge-s`・`edge-w`: 半径 24 m（縁の 1 m 内側）、高さ 3.4 m、外向き（狙いは同じ向きに 80 m 先）。前は半径 36.2 m
- `corner-ne`・`corner-se`・`corner-sw`・`corner-nw`: φ = 45°・135°・225°・315°、半径 24 m（x・z = ±16.971）、高さ 3.4 m、外向き（狙いは x・z とも 80 m 先）
- `rig-view-corner-sw`: (−20, 3.4, −20)（中心から 28.3 m で、円の外）を (−15.5, 3.4, −15.5)（21.9 m）へ動かした。狙い (−35, 12, −35) は変えていない（南西のタワーは `round-rig` まで残る）
- `rig-view-stage`: (0, 3.4, −20) は円の中（中心から 20 m）なので変えていない
- `rig-view-arena-s`: (0, 1.6, −62) はアリーナの位置のままにした。アリーナの観客の中にあり、手前の観客のカードが視界の下半分をふさぐ。この子の前の撮影（`show-screens`）でも同じで、円形にしたことでは変わらない。観客の配置は `round-arena` の担当
- `rig-view-console`: 操作卓に合わせて、同じ相対の位置（操作卓から x・z とも −2.2 m、高さ 3.3 m）と狙い（操作卓の 0.7 m 上）にした。(−33.2, 3.3, −33.2)・狙い (−31.0, 2.5, −31.0) を、(−17.0492, 3.3, −17.0492)・狙い (−14.8492, 2.5, −14.8492)（中心から 24.1 m で、円の中）へ動かした（下の「機材の置き直し」）
- `overhead`・`center`・`screens-view-*` は変えていない。`screens-view-stage-ne/sw`（(±24, 3.4, ±24)、中心から 33.9 m）は、円形の床の外の宙になった（[撮影用のカメラ](#撮影用のカメラ)）。この子では `main.json` の `edge-*`・`corner-*`・`rig-view-*` だけを動かす範囲にしたので、直すのは子キー `round-screens`（直したこと: `round-screens` で、縁の r 24 m・y 3.4 へ動かした。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「カメラ（round-screens）」）

### 反映と撮影

- 反映前の diff（`studio_worktree.py run` の `--mode diff`）は、作成 14・更新 2・削除 11、変更なし 1827。すべて `KisarazuMegaStage` の下で、`Root`・ユーザー・システムの Slot は出なかった
  - 作成: Slot 3（`stage-ramp`・`stage-ramp-mat-slot`・`stage-ramp-deck`）と Component 11（`floor-cylinder-mesh`・`floor-cylinder-collider`・`stage-base-cylinder-mesh`・`stage-base-cylinder-collider`・`arena-ground-collider`・`stage-ramp-root`・自動で付く `AI_GeneratedContent`・`stage-ramp-mat`・`stage-ramp-deck-mesh`・板の `MeshRenderer`・`stage-ramp-deck-collider`）
  - 更新: `Floor`・`Base` の `MeshRenderer`（`Mesh` が新しい `CylinderMesh` を指す）
  - 削除: Component 3（`floor-mesh`・`floor-collider`・`stage-base-mesh`。上の「Component の key を変えた理由」）と Slot 8（`stage-walls`（Slot 5・Component 4 を含む）・`barricade`（Slot 5・Component 8）・`fence-mat-slot`・`barricade-mat-slot`・`fence-n`・`fence-s`・`fence-e`・`fence-w`）
- apply（`--prune --yes`）は、Slot 3・Component 11 を作り、Component 2 を更新し、Component 3・Slot 8 を消した（asset の取り込みは 0）。apply の後の diff は 0 件（変更なし 1843）。`KisarazuMegaStage` の直下の子は 28 のまま
- inspect で、作った Component 11 個の `Enabled` がすべて true、衝突判定 4 個（`floor-cylinder-collider`・`stage-base-cylinder-collider`・`arena-ground-collider`・`stage-ramp-deck-collider`）の `Type` が `Static`、`CharacterCollider` が true、半径・高さ・大きさが宣言の値であることを確かめた
- 一時的な照明は置いていない（照明の演出のライトが点いた状態で撮った）
- 撮影は `resoloop capture content/main.json --camera <カメラ> --output artifacts/round-stage-<カメラ>.jpg`（`overhead`・`center`・`edge-*`・`corner-*`・`rig-view-arena-s`・`rig-view-corner-sw`・`rig-view-stage`）。スロープは、追跡外の撮影用の文書（`artifacts/round-stage-cameras.json`、カメラだけを書いたもの）の 3 つのカメラでも撮った: `ramp-side`（(−9, 2.2, −29) から (0, 1.0, −28)）、`ramp-front`（(0, 1.7, −40) から (0, 1.8, −25)）、`stage-oblique`（(0, 40, −60) から原点）。画像は Git の追跡外

撮影の所見:

- `overhead`: 柵の線とバリケード帯の黄色の線が消えた。床と地面はどちらも暗い色で、そのままの画像では、円の縁はステージの照明が当たる所でしか見分けにくい。画像の明るさを上げると、照明の当たる床の縁が円に見え、南の縁にスロープが明るい長方形で写る。中心から 15° ごとに、中心から 21〜29 m の間でいちばん強い明るさの段差を測ると、14 の向きで段差が中心から 24.4〜25.5 m にあった（床の高さで 1 px は約 0.25 m）。ほかの 10 の向き（北・南の近くと斜めの 45° の近く）では、21.4 m か 28.5〜29.0 m の段差のほうが強かった。明るさを上げた画像では、この位置に照明の輪の縁が見える。そのままの画像では、円の縁より、観客の内側の暗い正方形が目立つ。アリーナの観客の最前列が、取り除いたバリケード帯の正方形に沿って並ぶ（中心から約 43 m。[近景の観客と下段スタンド](#近景の観客と下段スタンド)）ためで、観客の詰め直しは子キー `round-arena` の担当
- `center`: 照明の当たる床の上に、マイクスタンドとモニターが写る。柵は無い
- `edge-*`・`corner-*`: 縁の 1 m 内側から外を向くので、画面の下は縁の外のアリーナの床（照明が当たる所は灰色）で、柵とバリケード帯が無い。ほかは観客・看板・光の筋。`corner-*` は 4 つとも、画面の中央に四隅のタワーの格子が縦に写る（画像の中央を切り出し、明るさを上げて見た）。カメラ（半径 24 m）から対角線の外を向くと、(±35, ±35) のタワーが約 25 m 先の正面に来るため。正方形のときはカメラ（半径 51.2 m）がタワーの外にあり、タワーは後ろだった
- `edge-s`: 足元から南へ下るスロープが、アリーナの床に向かって写る
- `ramp-front`: 円形の台の側面が楕円に見え、その中央にスロープが床の縁までつながる
- `ramp-side`: 床の縁が曲がって写り、縁からスロープが地面まで下る。上端の段差は見えない（数 cm の差は画像では見えない）
- `rig-view-corner-sw`: 床の上から、南西のタワーと 2 本のトラスが写る
- 機材: 四角の縁にあった機材（縁の演出機・フォグマシン・中継カメラ・操作卓）は、この時点では円の外の宙に残り、サブウーファーは台から離れたアリーナの床に残る。`edge-s`・`ramp-front` に、宙に浮いた中継カメラが写る（下の「機材の置き直し」で直した）

### 機材の置き直し

`props.json` の機材 49 台（縁の演出機 24・サブウーファー 16・フォグマシン 4・中継カメラ 4・操作卓 1）を、台数と key を変えずに円周へ置き直した。変えたのは各行の `position` と `rotation` だけ。位置は (r sin φ, y, r cos φ)、回転は Y 軸まわりの yaw で [0, sin(yaw/2), 0, cos(yaw/2)]。yaw > 0 は +Z を +X の側へ回す（[後の子が使う名前と値](#後の子が使う名前と値)の「β > 0 で −Z が −X へ回る」と同じ向き）ので、機材の −Z の面は yaw + 180°、−X の面は yaw − 90° の向きを指す。値は小数 4 桁（回転は 8 桁）に丸めた。

| 機材（prototype） | 台数 | 半径 r | φ（k = 0, 1, …） | y | yaw | 向き |
|---|---|---|---|---|---|---|
| `flame-unit` | 8 | 24.3 m | 7.5° + 45°k | 1.8 | φ | 操作面（−Z）が中心へ |
| `co2-jet` | 8 | 24.3 m | 22.5° + 45°k | 1.8 | φ | 操作面（−Z）が中心へ |
| `spark-machine` | 8 | 24.3 m | 37.5° + 45°k | 1.8 | φ | 操作面（−Z）が中心へ |
| `subwoofer` | 16 | 25.35 m | 11.25° + 22.5°k | 0 | φ + 180° | 前面（ウーファー、−Z）が外へ（[スピーカー（speakers）](#スピーカーspeakers)で `subwoofer-large` の 24 台に替えた。この行は替える前の値で、今の値はその節の「配置（speakers）」） |
| `fog-machine` | 4 | 21.5 m | 60° + 90°k | 1.8 | φ − 90° | 噴出口（−X）が中心へ |
| `broadcast-camera` | 4 | 21.5 m | 15° + 90°k | 1.8 | φ | レンズ（−Z）が中心へ |
| `mixing-console`（key `console`） | 1 | 21 m | 225° | 1.8 | φ + 180°（= 45°） | 操作面（−Z）が外。操作する人は外側に立ち、中心を向く |

- **向きの決め方:** 正方形のときの「辺の外向きの法線に対する yaw の差」を保ち、新しい半径の向きに掛けた。差は、縁の演出機と中継カメラが 0°、サブウーファーと操作卓が 180°、フォグマシンが −90°（四隅のフォグマシンは、角の位置の半径の向きに対する差）。結果は Issue の「操作面は内側」「噴出口・レンズを中心へ向ける」「操作する人が中心を向く」と食い違わなかった。撮影でも確かめた（下の「反映と撮影（機材の置き直し）」）
- **縁の演出機:** 縁から 0.7 m 内側（r 24.3 m）に 15° 間隔で 24 台。種類は flame・co2・spark の順にくり返す。南のスロープ（φ = 180°）の両隣は `spark-machine-s-0`（172.5°）と `flame-unit-s-1`（187.5°）で、中心の間は 6.34 m（x = ±3.17）
- **サブウーファー:** 台のすぐ外のアリーナの床に 22.5° 間隔で 16 台。半径は、台（半径 25 m）に食い込まない最小に近い値にした。bundle の mesh は奥行きが ±0.2993 m（幅 ±0.4773 m）なので、台の側の面は中心から 25.35 − 0.2993 = 25.051 m で、台との間は約 5 cm。スロープの両隣（168.75°・191.25°）は x = ±4.95（[スピーカー（speakers）](#スピーカーspeakers)で、この 16 台を `subwoofer-large` の 24 台（key `subwoofer-<0〜23>`、原点の r 25.393297 m、φ = 190° + 14.7826087° × j）に替えた。上の表と下の key の表の `subwoofer` の行は、替える前の値）
- **フォグマシンと中継カメラ:** 8 台を合わせて 45° 間隔にし、縁の演出機の間の角度（15° の倍数）に置いた。中継カメラ（高さ 1.6 m）が縁の演出機（高さ 0.3〜0.55 m）と同じ角度にあると、中心から見て演出機を隠すため。中継カメラは方角 + 15°、フォグマシンは斜めの方角 + 15° で、key の方角の文字に近い。操作卓（225°）とスロープの上端（180°）からは、どちらも 15° 以上離れる（いちばん近いのは `fog-machine-sw` の 240° と `broadcast-camera-s` の 195°。中心どうしの距離は操作卓と `fog-machine-sw` が 5.57 m）
- **動かしていない行:** `mic-stand`・`stage-monitor-w/e`・`holo-projector` は、床の上でスポーンの円に重ならないことを数値で確かめ、動かしていない（下の「数値の確かめ」）。`line-array-*`・`security-drone-*` はこの子の範囲の外で、変えていない（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)で、スポーンの円を (0, 1.81, −17)・半径 2.5 m へ動かした。新しい円で確かめ直した値は、その節の「数値の確かめ（backband）」）

key と角度の対応: key の辺の文字（`n`・`e`・`s`・`w`）は、その方角を中心とする 90° の範囲（北は φ = 315°〜45°、東は 45°〜135°、南は 135°〜225°、西は 225°〜315°）を表す。範囲の中で時計回り（上から見て北 → 東）の順に、縁の演出機は `-0`・`-1`、サブウーファーは `-0`〜`-3` とした。（変わったこと: `subwoofer-<辺>-<0〜3>` の 16 台は [スピーカー（speakers）](#スピーカーspeakers)で消した。下の表の `subwoofer` の列は消した key と角度で、今の key は `subwoofer-<0〜23>`（その節の「配置（speakers）」））

| 辺 | `flame-unit-<辺>-0` / `-1` | `co2-jet-<辺>-0` / `-1` | `spark-machine-<辺>-0` / `-1` | `subwoofer-<辺>-0` / `-1` / `-2` / `-3` |
|---|---|---|---|---|
| `n` | 322.5° / 7.5° | 337.5° / 22.5° | 352.5° / 37.5° | 326.25° / 348.75° / 11.25° / 33.75° |
| `e` | 52.5° / 97.5° | 67.5° / 112.5° | 82.5° / 127.5° | 56.25° / 78.75° / 101.25° / 123.75° |
| `s` | 142.5° / 187.5° | 157.5° / 202.5° | 172.5° / 217.5° | 146.25° / 168.75° / 191.25° / 213.75° |
| `w` | 232.5° / 277.5° | 247.5° / 292.5° | 262.5° / 307.5° | 236.25° / 258.75° / 281.25° / 303.75° |

| key | φ |
|---|---|
| `fog-machine-ne`・`-se`・`-sw`・`-nw` | 60°・150°・240°・330° |
| `broadcast-camera-n`・`-e`・`-s`・`-w` | 15°・105°・195°・285° |
| `console` | 225° |

### 数値の確かめ

bundle の mesh（`*.mesh.json`）の頂点を、上から見た凸包にして各行の位置と回転で置き、次を計算した（計算のスクリプトは Git に入れていない）。

- **床からはみ出さない:** 床の上の機材（動かしていない行を含む）の、中心からの水平の距離の最大は 24.484 m（`co2-jet`）。床の円柱の mesh（128 辺）の辺の中点（24.9925 m）より内側にある
- **浮かない:** どの bundle も mesh の一番低い点が y = 0。床の上の機材は y = 1.8（床の上面）、サブウーファーは y = 0（アリーナの床の上面）に置いた
- **スポーンの円に重ならない:** 中心にいちばん近いのは、動かしていない `mic-stand`（5.786 m）。`stage-monitor-w/e` は 7.05 m、`holo-projector` は 10.93〜13.07 m。動かした機材は 20.55 m 以上（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)で、スポーンの円を中心 (0, −17)・半径 2.5 m へ動かした。新しい円にいちばん近いのは `holo-projector`（1.4265 m）、次は `line-array-3`（2.7848 m。高さ 14.42 m の宙の物）、`broadcast-camera-s`（3.6973 m）で、バンドの物では `band-key1-stand`（9.3523 m）。どれも計算値）
- **サブウーファー:** 中心から 25.051〜25.654 m、高さ y = 0〜0.6。台（半径 25 m、y = 0〜1.5）と重ならない（[スピーカー（speakers）](#スピーカーspeakers)の後の 24 台は、中心から 25.050〜25.753 m、y 0〜1.32 で、台に食い込まない（計算値））
- **スロープの上端の前が空く:** スロープの板（x = −1.5〜+1.5、z = −33.25〜−24.95）と、上端の前の床（同じ幅で z = −24.95〜−21.0）にいちばん近いのは、`flame-unit-s-1`（1.50 m）と `spark-machine-s-0`（1.57 m）。サブウーファーは 2.92 m 以上、`broadcast-camera-s` は 3.70 m 離れる（speakers の後のサブウーファーは、上から見てスロープの板から 1.8655 m、空ける範囲から 0.3706 m（計算値）。上端の前の床までは測っていない）
- **機材どうし:** 上から見た形はどれも重ならない。いちばん近いのは、動かしていない `mic-stand` と `stage-monitor-w/e`（約 0.98 m）。動かした機材では、縁の演出機とサブウーファー（1.18 m。高さも違う）（speakers の後のサブウーファーとほかの機材は、上から見て最小 0.5662 m（`subwoofer-22` と `co2-jet-n-0`。高さは違う。計算値））
- **操作する人の立つ所:** 操作卓の局所の (0, 1.65, −0.75)（中心から 21.75 m）から、いちばん近い機材は `flame-unit-w-0`（3.74 m）

### 操作卓とパネル

- **操作卓:** (−14.8492, 1.8, −14.8492)（φ = 225°、r = 21 m）、yaw 45°（[0, 0.38268343, 0, 0.92387953]。正方形のときと同じ）。局所から世界への式と、操作面・画面の面の世界の座標は、[操作卓](#操作卓)の節を直した
- **パネル（`show.json` の `panel`）:** [パネルの位置](#パネルの位置)の式で直した。中心は、操作卓の局所の (0, 1.50637, 0.40353) を世界へ直した (−14.8492 + 0.70711 × 0.40353, 1.8 + 1.50637, −14.8492 + 0.70711 × 0.40353) = (−14.56386, 3.30637, −14.56386)。yaw が同じなので、回転 [0.12059048, 0.37940952, −0.04995021, 0.91597562] と scale、パネルの中身は変えていない。動かした後の `capture --frame` の四隅は計算と合った（[パネルの位置](#パネルの位置)）
- **`rig-view-console`:** 上の「カメラ」

### 反映と撮影（機材の置き直し）

- `resoloop validate content/main.json` は `ok`、`./scripts/verify.sh </dev/null` は終了コード 0
- 反映前の diff（`studio_worktree.py run` の `--mode diff`）は、作成 0・更新 50・名前の変更 0・削除 0、変更なし 1793。更新はどれも Slot で、理由は「managed transforms differ」（位置と回転）。内訳は `Props` の下の 49（上の機材）と `Show/Panel` の 1。Component・asset の変更は無く、`Root`・ユーザー・システムの Slot も出なかった。`main.json` のカメラは宣言の Slot ではないので、diff には出ない
- apply（`--prune` なし）は Slot 50 を更新し、作成・削除・Component の更新・asset の取り込みは 0。apply の後の diff は 0 件（変更なし 1843）
- inspect で、`console`・`panel`・`subwoofer-s-1`・`fog-machine-sw` の位置と回転が宣言の値になったことを確かめた
- 一時的な照明は置いていない（照明の演出のライトが点いた状態で撮った）
- 撮影: `content/main.json` の `overhead`・`rig-view-console`・`center`・`edge-*`・`rig-view-corner-sw` を `artifacts/round-stage-b-<カメラ>.jpg` に撮った。近くからの確かめは、追跡外の撮影用の文書 `artifacts/round-stage-b-cameras.json`（カメラだけを書いたもの）のカメラで撮った（`round-stage-b-tmp-<カメラ>.jpg`）。パネルは `capture --frame '$slot:panel' --view front`。画像は Git の追跡外

撮影の所見:

- `overhead`: 床の高さで 1 px が約 0.25 m なので、0.2〜0.5 m の機材は明るさを上げても縁の近くの点にしか見えない。追跡外のカメラ `overhead-close`（(0, 70, 0) から真下、画角 50°、1920 × 1080。床の高さで 1 px が約 6 cm）では、明るさを上げると、円形の床の縁の内側に縁の演出機が等間隔に並び、縁のすぐ外にサブウーファー 16 台の上面が並ぶ。中継カメラ 4 台（三脚）・フォグマシン 4 台・南西の操作卓は、縁より内側の円周に写る。円の外の宙に残る機材は無い。南のスロープの上端の前には何も無い
- `rig-view-console`: 操作卓が床の上にあり、パネルが操作卓の上に立って、表がカメラ（操作する人の側）を向く。操作卓の画面 3 つとメーターはパネルの下に見え、隠れていない
- パネルの正面（`--frame`）: 8 項目と、選ばれた選択肢（客電・ライブ映像・北）の青が写る
- `center`: 北の縁に沿って小さな機材が並び、`broadcast-camera-n`（15°）の三脚が写る。マイクスタンドとモニターは前と同じ
- `edge-*`: 外向きなので機材は写らない（置き直す前は、縁の外の宙の中継カメラや地面のサブウーファーが写っていた）。`edge-s` の足元のスロープの前に物は無い
- `rig-view-corner-sw`: 南西のタワーとトラス、観客席が写る。カメラは今の操作卓の外側（操作する人の立つ所のあたり）にあるが、外を向くので、操作卓もほかの機材も写らない
- 向き（近くから）: `edge-s-close` では `spark-machine-s-0` の表示とボタンの面が中心の側を向く。`cam-n-close` では `broadcast-camera-n` のレンズが中心の側を向く。`fog-nw-close` では `fog-machine-nw` の丸い噴出口が中心の側を向く。`rim-n-outside`（北のアリーナから）では `subwoofer-n-1`・`-n-2` のウーファーが外を向き、台の側面のすぐ外の地面に置かれる。`console-side`（操作卓の横から）では、操作面が南西（外）を向き、パネルが上端の稜線の上で奥へ倒れる
- `ramp-top-inside`（スロープの上端を内側から）: `spark-machine-s-0` と `flame-unit-s-1` の間が空き、`broadcast-camera-s` は西に離れて写る
- `rim-n-inside`（北の縁を内側の上から）: 縁の演出機・中継カメラが曲がった床の縁に沿って並ぶ

### 確かめたこと（利用者の確認）

利用者が 2026-12-03 に、機材を置き直してパネルを動かした後の実機で次の 4 点を確かめ、「すべて問題なし」と答えた。

- 円形の床の縁まで歩ける
- 縁から落ちると、アリーナの床で止まる
- 南のスロープを上って、ステージの床に戻れる
- 動かした後の操作卓で、パネルをレーザーで操作できる
- 確かめたのはこの 4 点の可否だけ。パネルの各操作（選択肢・スライダー・入力欄・トグル）を一つずつ確かめたか、縁のどこから落ちたか、どの画面（VR かデスクトップか）で見たかは、利用者の答えに含まれていない

### 後の子に持ち越すこと（round-stage）

この子では円形にしなかった配置（正方形のときのまま残るもの）と、ステージを円形にしたことで後の子が直すことを、子ごとに書く。

- **`round-rig`（#29）:**（3 つとも `round-rig` で直した。[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)）
  - 四隅のタワー (±35, ±35) は円形の床の外にあり、台座板の底（y = 1.80）がアリーナの床（y = 0）より 1.8 m 上にある（[トラスの寸法](#トラスの寸法)）。`corner-*` の正面にも写る（上の「撮影の所見」）（直したこと: 四隅のタワーを取り除き、支柱 4 本を r 23.5 m・φ = 30° + 90°k に置いた。台座の底は床の上面 y 1.8 で、台座は中心から 23.005〜24.005 m）
  - トラスの辺・ムービングライト・`line-array-*`（中心から辺に垂直に 34.91 m）は正方形のまま（直したこと: トラスを半径 23.5 m のリングにし、ムービングライト 32 台を r 23.5 m・11.25° 間隔、`line-array-*` を r 23.41 m のリングの下へ吊り直した）
  - `rig-view-corner-sw` の狙い (−35, 12, −35) は今の南西のタワーを向く。タワーを動かしたら、狙いも直す（直したこと: 狙いを南西の支柱 (−11.75, 12, −20.3516) に向け、位置を (−4.9497, 3.4, −4.9497) へ動かした）
- **`round-arena`（#30）:**（観客の最前列は `round-arena` で直し、スロープとその前は空けた。アリーナの床の衝突判定と `rig-view-arena-s` は直していない。[アリーナの観客とロープ（round-arena）](#アリーナの観客とロープround-arena)）
  - アリーナの床の衝突判定は 140 m 四方だけで、その外へ歩くと落ち続ける（上の「落ちたときの扱い」の「アリーナの床の外」）。直し方の候補は、`arena-ground` の衝突判定を、下段スタンドの背の壁（中心から 113.2 m）まで覆う大きさにすること。prototype `solid-box` は見た目の `BoxMesh` と `BoxCollider` に同じ `size` を渡すので、見た目を 140 m のままにするなら、衝突判定は別の宣言にする（直していない: Issue #30 が `arena-ground` の編集を禁止している。直す子は決まっていない）（変わったこと: 子キー `finish`（#18）で、別の宣言 `arena-outer-floor`（衝突判定だけ、1,400 m 四方、上面 y = 0）を足して直した。下段スタンドの背の壁にもパノラマの層にも衝突判定が無いので、背の壁（113.2 m）で止めず、外景のパノラマの層（r 600 m）の外まで覆った。[アリーナの外の床（finish）](#アリーナの外の床finish)）
  - 観客の最前列は、取り除いたバリケード帯の正方形（中心から約 43 m）に沿ったまま。そのままの `overhead` では、観客の内側の暗い正方形が円形の床より目立つ（上の「撮影の所見」）（直したこと: アリーナの行を円にし、最前列のカードの中心を r 28.5 m にした（`arena-crowd-v2`）。`overhead` で暗い正方形は見えなくなった）
  - スロープとその前を空ける範囲は、上の「後の子が使う場所」（空けたこと: この範囲に、観客のカード・ペンライト・ロープ・支柱の頂点は 1 つも無い）
  - `rig-view-arena-s` (0, 1.6, −62) は観客の中にあり、手前のカードが視界の下半分をふさぐ（上の「カメラ」）（直していない: `content/main.json` は Issue #30 の担当ファイルではない。観客を詰めた後は、手前のカードがさらに近く写る）
- **`round-screens`（#31）:**（3 つとも `round-screens` で直した・見直した。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)）
  - ライブ映像のカメラ `cam-north`・`cam-east`・`cam-south`・`cam-west`（`screens.json`）は、正方形のときの中継カメラの前（中心から約 32.5 m）のまま残る。今はステージの縁の約 7 m 外の宙にあり、中継カメラの機材の前ではない（カメラに mesh は無いので、見た目には出ない）。追跡外のカメラ `live-cam-north`（`cam-north` と同じ位置・狙い・画角）で撮ると、手前に `broadcast-camera-n` と `flame-unit-n-1` が写り、その向こうにステージの中心と観客席が写る（観客を円形に詰める前の撮影。詰めた後は撮っておらず、カメラは観客の行の上にある。[アリーナの観客とロープ（round-arena）](#アリーナの観客とロープround-arena)の「後の子に持ち越すこと（round-arena）」）。中継カメラの新しい位置（上の表）に合わせて直すのは `round-screens` の担当（この子では `screens.json` を変えない）（直したこと: 4 台を、中継カメラの機材の 0.9 m 内側の r 20.6 m・同じ φ・y 3.3 へ動かした。ライブ映像も撮った）
  - 撮影用のカメラ `screens-view-stage-ne/sw`（(±24, 3.4, ±24)）は、円形の床の外（中心から 33.9 m）の宙にある（[撮影用のカメラ](#撮影用のカメラ)）（直したこと: 縁の (±16.971, 3.4, ±16.971)（r 24 m）へ動かした）
  - `cam-top` の決め方（[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「カメラ」）の前提「トラスはステージの縁の上（±35 m）」は、今は成り立たない（トラスは円形の床の縁の約 10 m 外）。トラスを作り直す `round-rig` の後に見直す（`round-rig` の後は、トラスは半径 23.5 m のリングで床の縁の内側にあり、中心の上には無い。使う値は [円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「後の子に持ち越すこと（round-rig）」）（見直したこと: `round-screens` の後も、中心の上にはトラスもスクリーンも無いので、`cam-top` は変えていない）
- **`speakers`（#32）:**（2 つとも `speakers` で使い、確かめた。[スピーカー（speakers）](#スピーカーspeakers)）
  - サブウーファー 16 台は、半径 25.35 m・φ = 11.25° + 22.5°k で、φ = 180° のスロープの前を空けている。台の側面との間は約 5 cm（計算値。上の「機材の置き直し」）（直したこと: `subwoofer-large` の 24 台に替え、φ = 180° ± 10° を空けた弧に等間隔に並べた。台の側の面は r 25.05 で、台との間は約 5 cm のまま（計算値））
  - 大きさや台数を変えるときは、台（半径 25 m）に食い込ませず、スロープとその前を空ける範囲（上の「後の子が使う場所」）に重ねない（確かめたこと: 内側の最小の r は 25.05022 で、台に食い込まない。空ける範囲とスロープに、上から見てかかる頂点・三角形は 0 で、空ける範囲から上から見て 0.3706 m（計算値））
- **`drones`（#35）:**
  - `security-drone-*` は (±40, 14, ±40) のまま。[配置の表](#配置の表)の「角のカメラを避ける」は、角のカメラ `corner-*` を半径 24 m へ動かしたので、今は置き場所の理由にならない（扱ったこと: [警備ドローン（drones）](#警備ドローンdrones)で (±40, 14, ±40) の 4 台を消し、16 台を中心から 38〜58 m・y 11.5〜23.5 の経路で飛ばした。角のカメラ（r 24 m・y 3.4）は、その節の「数値の確かめ（drones）」のステージの上の目の位置の円板の中にあり、ドローンから 15.317 m 以上離れる（計算値））

### 確かめていないこと

- `CylinderCollider` の上面が見た目の床の上面（y = 1.8）と同じ高さにあること（上の「床と台」）。利用者は縁まで歩けて「問題なし」と答えたが、沈み・段差の有無は個別に尋ねていない。上面の高さを値では測っていない
- アリーナの床の外へ歩いたとき（上の「落ちたときの扱い」の「アリーナの床の外」）。宣言から読んだ結論で、実機では試していない（変わったこと: `finish`（#18）で外の床を足した。利用者が歩いて、下段スタンドの前の壁（中心から 70 m）を越えても落ちないことと、そこから南のスロープまで戻ってステージに上れることを確かめた。背の壁（中心から 113.2 m）より外を歩いたかは確かめていない。[アリーナの外の床（finish）](#アリーナの外の床finish)の「利用者に確かめてほしいこと（外の床）」と、[仕上げの確認（finish）](#仕上げの確認finish)の確認 8）
- 夜の見え方: `overhead` のそのままの画像では、円の縁が照明の当たる所でしか見分けにくい。機材も、そのままの `overhead` では見分けられない（上の「反映と撮影（機材の置き直し）」）
- サブウーファーと台の間の約 5 cm は計算値。実機の見た目では、台の側面に接して見える（`rim-n-outside`）

## 円形のトラスと照明（round-rig）

トラスを、[円形のステージ（round-stage）](#円形のステージround-stage)に合わせて、半径 23.5 m の円形のリングと支柱 4 本に作り直し（`blender/truss.py`、bundle `truss-v2`）、ムービングライト 32 台・ラインアレイ 4 台・実際のライト 6 灯をリングに合わせて吊り直した。宣言で変えたのは、`content/megastage/rig.json`（`include` の bundle、`movinghead-<i>` 32 行の `position`・`rotation`、`stage-light-<n>` 6 行の `position`・`rotation`・`SpotAngle`）、`content/megastage/props.json`（`line-array-*` 4 行の `position`・`rotation`）、`content/main.json`（カメラ `rig-view-corner-sw`）。`flux/Lighting.pg` は、プリセット 3 の首振りの速さ（`_moveSpeed` の Index 3。6 秒で 1 周 → 8 秒で 1 周）だけを変えた（下の「目を横切る回数（round-rig）」）。`truss-v1` は `git rm` で消した。台数と key、位相 `p = i mod 8`、受け口、材質、`yoke-rotation`・`head-rotation`、光の筋の長さ、`flux/Lighting.pg` のほかの値は変えていない。角度 φ は北（+Z）から東（+X）へ測り、位置は (r sin φ, y, r cos φ)、回転は [x, y, z, w]。

### リングと支柱

値は Blender で測った値と bundle の mesh から読んだ値。

| 項目 | 値 |
|---|---|
| 中心線 | 半径 23.5 m の円、高さ y = 21.8（正方形のときと同じ高さ） |
| 断面 | 0.76 m 角。4 本の弦の中心は、中心線から半径の向きと上下に ±0.355 m。弦は直径 0.05 m（8 角）、筋交いと横材は 0.025 m（6 角） |
| 内側と外側の面 | 内側の面 r 23.12、外側の面 r 23.88（下の弦の頂点の中心からの水平の距離は 23.120〜23.880 m） |
| 下の弦の下面 | 内側・外側とも y = **21.42**。ムービングライトとラインアレイを吊る面 |
| 上の弦の上面 | y = 22.18 |
| パネル | 円周を 148 パネル（弧 0.998 m）に等分し、継ぎ目の間はまっすぐな管でつなぐ（148 角形）。起点は φ = 30° で、継ぎ目 0・37・74・111 が支柱の中心に来る |
| 支柱の位置 | 4 本、φ = 30°・120°・210°・300°、中心線の半径 23.5 m の上。中心の (x, z) は (11.75, 20.3516)・(20.3516, −11.75)・(−11.75, −20.3516)・(−20.3516, 11.75) |
| 支柱の高さ | 台座板の底（床の上面 y = 1.8）から y = 22.18。台座板は 1.0 × 1.0 × 0.04 m（y 1.80〜1.84）、縦は 20 パネル（y 1.84〜21.42、1 パネル 0.979 m） |
| 台座の範囲 | 半径の向きにそろえ、中心からの水平の距離 23.005〜24.005 m |
| 支柱の頭 | リングの継ぎ目を覆う 0.84 m 角の箱、y 21.42〜22.18 |
| リングの頂点の範囲 | 中心からの水平の距離 23.084〜23.924 m（支柱の頭の箱を含む）、y 21.42〜22.18 |
| 資源 | 三角形 32,160、頂点 31,748、材質 1（`TrussAluminium`、`PBS_Metallic`。Metallic 1.0・Smoothness 0.6）、draw section 1、テクスチャなし（`report.json`） |

- bundle は `truss-v1` と同じく頂点が世界座標で、原点が会場の中心。`rig.json` のトラスの行（prototype `truss`、`position` [0, 0, 0]、`rotation` [0, 0, 0, 1]）と、key（`truss`・`truss-providers`・材質の key）は変えていない
- 支柱の角度を選んだ理由: 縁の演出機（7.5° + 15°k）のちょうど間（両隣から 7.5°）。スロープ（180°）から 30°、操作卓（225°）から 15° 離れる。機材との実際の間は、下の「数値の確かめ（round-rig）」
- 半径を 23.5 m にしたことで、`overhead` の画像では、リングが床の縁の少し外に写る（遠近のため。下の「反映と撮影（round-rig）」）

### ムービングライトの吊り方

- **位置:** φ_i = 1.875° + 11.25° × i（i = 0〜31）で、(23.5 sin φ_i, 21.42, 23.5 cos φ_i)。root の y は下の弦の下面
- **番号:** 北のすぐ東（φ = 1.875°）の台が 0 で、上から見て時計回り（φ が増える向き）
  - 同じ位相 `p = i mod 8` の 4 台（i・i + 8・i + 16・i + 24）は 90° おきに並ぶ（8 × 11.25° = 90°）
  - 支柱（30° + 90°k）とラインアレイ（75° + 90°k）は、隣り合う 2 台のちょうど中間（5.625° ずつ）に来る（[スピーカー（speakers）](#スピーカーspeakers)の後のラインアレイは φ = 41.25° + 45°k の 8 台で、これも隣り合う 2 台のちょうど中間）
- **root の回転:** 「中心を向く yaw × Z 軸まわり 180°」で、[sin(ψ_i/2), 0, cos(ψ_i/2), 0]。ψ_i は φ_i を (−180°, 180°] に直した値（φ_i > 180° なら φ_i − 360°）
  - 正方形のときの辺ごとの値（北 [0, 0, 1, 0]、東 [0.70710678, 0, 0.70710678, 0]、南 [1, 0, 0, 0]、西 [−0.70710678, 0, 0.70710678, 0]）は、この式に φ = 0°・90°・180°・270° を入れた値と同じ
  - 値は `rig.json` の行にある（位置は小数 4 桁、回転は 8 桁に丸めた）。例: `movinghead-0` は (0.7689, 21.42, 23.4874)・[0.01636173, 0, 0.99986614, 0]、`movinghead-16` は (−0.7689, 21.42, −23.4874)・[−0.99986614, 0, 0.01636173, 0]
- **変えていないもの:** `yoke-rotation` [0, 0, 0, 1]（β = 0）、`head-rotation` φ = +31°。β > 0 は上から見て反時計回り、φ > 0 はレンズを下げる（前と同じ）
- **レンズ（既定の向きの計算値。32 台とも同じ）:**
  - 中心は y 20.4679、中心からの水平の距離 23.2168 m
  - 水平から 44.8644° 下を向く。上から見た向きは、中心へ向かう向きから 0.27° 以内（32 台とも同じ向きにずれる。下の「確かめていないこと（round-rig）」）
  - 床（y 1.8）に当たる点は、中心から 4.46 m（4.4615 m）
  - 隣の台との角度の差は 11.2499〜11.2501°

### 光の筋の長さとプリセットの当たる点

- **長さ:** 既定の向きで、レンズの中心から床（y 1.8）までは 26.463 m（32 台とも同じ）。26.5 m との差は 0.037 m なので、`beam-mesh` の `Height` 26.5 と、円錐の Slot の位置 (0, 13.25, 0) は変えていない
- **プリセットの向きで光の筋が当たる所（計算値）:** 向きの値は `Lighting.pg` の表（[照明の演出（show-lighting）](#照明の演出show-lighting)の「プリセット」）

| プリセット | 向き | 当たる所 |
|---|---|---|
| 0（客電） | β = 180°、φ = +40° | 外向き。アリーナの床（y = 0）の、中心から 38.65 m。レンズからの距離は 25.30 m で、光の筋の 26.5 m より短いので床で切れる |
| 1（暖色） | β = ±25°、φ = +31° | 床の、中心から 10.10〜10.27 m |
| 2（寒色） | φ = −30°、β は 20° の波 | 水平から 16.1° 上を向き、床に当たらない。β = 0 の台の光の筋の先は y 28.2、中心から 2.4 m |
| 3（虹色の追いかけ） | β = 30° sin m、φ = 45° + 15° cos m | 床の、中心から 3.785〜18.03 m（m を 2° 刻みで 1 周、32 台すべて。光の筋の軸が床に当たる点）。浅い向き（φ が 30° 付近）では、レンズから床までが最大 26.95 m あり、光の筋の 26.5 m より長いので、光の筋の先が床の上 0.3 m 以内（y 1.81〜2.11）で終わる（5,760 の向きのうち 672） |
| 4（ゆっくりした明滅） | β = 0°、φ = +70° | 床の、中心から 21.48 m（変わったこと: `finish`（#18）で φ = +76° にし、床の中心から 23.48 m に当たる（計算値）。[仕上げの確認（finish）](#仕上げの確認finish)の「プリセット 4 の向き（finish）」） |
| 5（暗転） | 既定の向き | 中心から 4.46 m（光の筋は見えない） |

- 床を照らすプリセット 1・3・4 は、どれも円形の床（r < 25 m）の中に当たる
- プリセット 0・2 の届く先は、正方形のときから変わった（下の「後の子に持ち越すこと（round-rig）」）

### 実際のライト（round-rig）

| key | φ | 位置 | 狙う床の点 |
|---|---|---|---|
| `stage-light-0` | 337.5° | (−8.7252, 21.2, 21.0645) | (−6.697, 1.8, 16.1679) |
| `stage-light-1` | 37.5° | (13.8798, 21.2, 18.0885) | (10.6533, 1.8, 13.8837) |
| `stage-light-2` | 97.5° | (22.6049, 21.2, −2.976) | (17.3503, 1.8, −2.2842) |
| `stage-light-3` | 157.5° | (8.7252, 21.2, −21.0645) | (6.697, 1.8, −16.1679) |
| `stage-light-4` | 217.5° | (−13.8798, 21.2, −18.0885) | (−10.6533, 1.8, −13.8837) |
| `stage-light-5` | 277.5° | (−22.6049, 21.2, 2.976) | (−17.3503, 1.8, 2.2842) |

- **位置:** r 22.8 m（リングの内側の面 r 23.12 と、ムービングライトの内側の端の 0.32 m 内側）、y 21.2。φ = 37.5° + 60°k で 6 灯を等間隔に置いた。番号は前と同じく、北の西の灯（337.5°）を 0 にして時計回り
  - 支柱（30° + 90°k）とラインアレイ（75° + 90°k）からは、どの灯も 7.5° 以上（r 22.8 の弧で 3.0 m 以上）離れる（[スピーカー（speakers）](#スピーカーspeakers)の後のラインアレイ（41.25° + 45°k）からは 3.75° 以上で、灯の位置からラインアレイの mesh までは最小 0.9373 m（計算値））
- **向き:** 同じ φ の、中心から 17.5 m の床の点を狙う（垂直から 15.28° 内側へ傾く）。Slot の +Z を狙う点へ向け、上の向きは +Y（前と同じ付け方）。回転は w ≥ 0 にそろえ、値は `rig.json` にある
- **`SpotAngle` を 70 から 80 にした理由:**
  - `SpotAngle` を照らす円錐の全角として、各灯が自分の 60° の扇形（中心から床の縁まで）を照らす形にした（全角かどうかは下の「確かめていないこと（round-rig）」）
  - 床の上の点（0.25 m 間隔の 31,417 点）が、照らす円錐に入るかを数えた（計算のスクリプトは Git に入れていない）
  - 70 では、いちばん良い狙い（中心から 17.5〜17.6 m）でも、最悪の点で円錐の縁まで 0.46〜0.65° しか余裕が無い。円錐の縁は光が弱まるので、灯の間の床の縁（φ = 7.5° + 60°k の r 25 m）が暗くなる見込みだった
  - 80 では、最悪の点でも余裕が 5.46° ある
  - 6 灯をすべて中心へ向ければ、70 でも床全体が円錐に入る（余裕 13°）。ただし、灯の下の床の縁は、向かい側の約 50 m 先の灯にしか照らされず（`Range` 55 の端で、ほとんど届かない）、採らなかった
  - 正方形のときの 6 灯の配置でも、円形の床は数の上ではすべて円錐に入っていた（余裕 13.7°）。ただし、遠い灯（最大 55.0 m で、`Range` の端）に頼っていた
- **結果（80、0.25 m 間隔、計算値）:**
  - 照らされない点は 0。1 点を照らす灯の数は 1〜6
  - 最悪の点は (−3.25, −24.75)（φ = 187.5° の縁で、灯 3 と 4 の間）で、余裕 5.46°
  - 床の点から照らす灯までの距離は最大 34.04 m（`Range` 55 の内側）
  - 照らす範囲は床より広い。y 1.8 の面で、半径の向きに −5.20 m（中心を越えた向こう側）から 31.73 m（床の縁の外のアリーナの上）まで
- `Intensity` 3・`Range` 55・`ShadowType` None と、`Color` の `initialFields` は変えていない
- `SpotAngle` の変更で、反映前の diff に Light の更新が 6 件出た（下の「反映と撮影（round-rig）」）

### ラインアレイ（round-rig）

この節は `line-array-v1` の 4 台の値。今の吊り下げ式（`line-array-large-v1` の 8 台）の key・位置・回転は、[スピーカー（speakers）](#スピーカーspeakers)の「配置（speakers）」にある。

| key | φ | yaw | 位置 | 回転 |
|---|---|---|---|---|
| `line-array-n` | 345° | 75° | (−6.059, 17.82, 22.6123) | [0, 0.60876143, 0, 0.79335334] |
| `line-array-e` | 75° | 165° | (22.6123, 17.82, 6.059) | [0, 0.99144486, 0, 0.13052619] |
| `line-array-s` | 165° | −105° | (6.059, 17.82, −22.6123) | [0, −0.79335334, 0, 0.60876143] |
| `line-array-w` | 255° | −15° | (−22.6123, 17.82, −6.059) | [0, −0.13052619, 0, 0.99144486] |

- 中心から 23.41 m（中心線 23.5 m の 0.09 m 内側。正方形のときの 34.91 m と同じずらし方）、root の y は 17.82（上端は 21.42）
- 向き: yaw = φ + 90°（(−180°, 180°] に直した値）、回転は [0, sin(yaw/2), 0, cos(yaw/2)]。正方形のときの「辺の外向きの法線に対する yaw の差」（4 台とも +90°）を保った。網の面（局所の −X）を世界の向きにすると、半径の外向きとの内積が 4 台とも 1.000000
- 上端の吊り具（mesh の y ≥ 3.55 の頂点の中心）は、中心から 23.851 m・y 21.42 で、外側の下の弦の中心（23.855 m）の真下に来る
- 置いた後の範囲は、中心から 22.717〜24.103 m、y 17.82〜21.42
- 大きさと台数は変えていない（子キー `speakers` の担当）（直したこと: `speakers` で、1 台 2.005 × 7.000 × 1.648 m の `line-array-large` の 8 台に替え、`line-array-n/e/s/w` は消した）

### 作り直し方（truss-v2）

`blender/truss.py` が `.blend` を作り、書き出して断片にする。studio worktree の root で、次の順に実行する（`blender/local/` は Git の追跡外）。prefix `truss` で、後の子が見る key（`truss-providers`・材質の key）は `truss-v1` と同じになる。

1. `resoloop blender run blender/truss.py --arg=--output --arg=blender/local/truss.blend --json`
2. `resoloop blender export blender/local/truss.blend --output content/megastage/bundles/truss-v2 --name Truss --parent KisarazuMegaStage --collection Truss --json`
3. 断片にして、`report.json` の絶対パスを相対パスに直す（commit の前に必ず）: `uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/truss-v2 --prefix truss --prototype --relative-report`
4. `resoloop validate content/megastage/bundles/truss-v2/model.apply.json --json` が `ok: true`。絶対パスの grep（「2D の層の試作」の「`report.json` の絶対パス」）と、50 MB を超えるファイルが無いことの確認

書き出し先は新しいディレクトリでなければならない。書き出し直すときは、古い bundle を `gomi` で消してから行う。

### 数値の確かめ（round-rig）

bundle の mesh の頂点を宣言の位置と回転で置き、上から見た凸包で計算した（計算のスクリプトは Git に入れていない）。使った mesh は `truss-v2`、`movinghead-v2`（Base・Yoke・Head を既定の向きで）、`line-array-v1`、ステージの機材の bundle 9 種（flame・co2・spark・fog・中継カメラ・操作卓・マイクスタンド・モニター・ホログラム投影機）。

| 確かめたこと | 結果 |
|---|---|
| リングの下面 | y 21.4200（リングの頂点の最小） |
| 支柱の台座が床の中 | 台座の頂点は中心から 23.0054〜24.0052 m。床の円柱の辺の中点（24.9925 m）より 0.99 m 内側 |
| 台座の底の高さ | y 1.8000（床の上面） |
| スポーンの円（半径 4 m）に重ならない | 支柱でいちばん中心に近い点は 23.005 m（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)で、スポーンの円を中心 (0, −17)・半径 2.5 m へ動かした。新しい円の中心から支柱（`truss-v2` の mesh の y 5 m より下の頂点）までの水平の距離の最小は 11.51 m で、円の外側から 9.01 m（計算値）） |
| ステージの機材と重ならない | 支柱にいちばん近いのは `co2-jet-*-1`（2.523 m）、次に `spark-machine-*-1`（2.567 m） |
| スロープとその上端の前（x ±1.5、z −33.25〜−21.0） | 支柱から 9.603 m |
| 操作する人の立つ所（(−15.3795, 3.45, −15.3795)、中心から 21.75 m） | 支柱から 5.502 m |
| ムービングライトと支柱 | 上から見た間が最小 1.493 m |
| ムービングライトとラインアレイ | 最小 1.528 m |
| ムービングライトどうし | 最小 3.985 m |
| ラインアレイと支柱 | 最小 16.649 m |
| ムービングライトの高さ | y 20.3727〜21.4200（上端はリングの下面と同じで、リングに食い込まない） |
| 実際のライトと、ムービングライト・ラインアレイ・支柱 | 上から見て最小 0.695 m（ライトに mesh は無く、`ShadowType` None なので、光を遮るものにはならない） |
| プリセット 1・3・4 が床に当たる点 | 上の「光の筋の長さとプリセットの当たる点」のとおり、どれも r < 25 m |

- `rig.json` の 32 台の位置・root の回転・レンズの向き、ラインアレイの向き、実際のライトの狙いと照らす円錐の数え方は、別の計算でも同じ値になった（すき間の距離は、頂点を間引いた近似）
- ラインアレイの行は `line-array-v1` の 4 台の値（上から見た距離）。[スピーカー（speakers）](#スピーカーspeakers)の 8 台（`line-array-large-v1`）では、ムービングライトまで 1.1753 m（宣言の向き）、支柱まで 3.4086 m、実際のライトまで 0.9373 m（どれも 3 次元の距離の計算値で、上の表の上から見た距離とは測り方が違う。その節の「数値の確かめ（speakers）」）

### 反映と撮影（round-rig）

- `resoloop validate content/main.json` は `ok`、`./scripts/verify.sh </dev/null` は終了コード 0
- 反映前の diff（`studio_worktree.py run` の `--mode diff`）は、作成 1・更新 48・名前の変更 0・削除 0、変更なし 1794
  - 作成: asset `truss-mesh_Truss_e97bd63e`（理由は「source is new or changed and must be imported」）。key は `truss-v1` と同じで、`source` のパスだけが `truss-v2` に変わった
  - 更新: Slot 42（`MovingHead <i>` 32・`Stage light <n>` 6・`Line array N/E/S/W` 4。理由はどれも「one or more managed transforms differ」）と、Component 6（`stage-light-<n>-light` の `SpotAngle` だけ）
  - 削除・作り直し・名前の変更は無かった。すべて `KisarazuMegaStage` の下と asset で、`Root`・ユーザー・システムの Slot は出なかった。`beam-mesh` と光の筋の円錐は変更なし
- apply（`--prune` なし）は、asset 1 を取り込み、Slot 42 と Component 7（Light 6 の `SpotAngle` と、トラスの `StaticMesh` の URL）を更新した。apply の後の diff は 0 件（変更なし 1843）
- observe・inspect: トラスの `StaticMesh` の URL が新しい mesh を指し、`StaticMesh` と `MeshRenderer` の `Enabled` は true。6 灯の Light の `Enabled` は true、`SpotAngle` は 80。`movinghead-0`・`-19`・`stage-light-1`・`line-array-w` の Slot の位置と回転は宣言の値と同じ
- カメラ `rig-view-corner-sw`: (−15.5, 3.4, −15.5)・狙い (−35, 12, −35) を、(−4.9497, 3.4, −4.9497)（φ = 225°、中心から 7.0 m の床の上）・狙い (−11.75, 12, −20.3516)（南西の支柱の中心線の上、y 12）へ動かした。前の位置は支柱から水平に 6.1 m しか離れておらず、狙いを y 12 にすると 55° 見上げることになり、支柱の足元が画面の下から外れる。新しい位置は支柱まで水平に 16.84 m で、見上げる角は 27.06°。縦の画角 75°（視線から上下に 37.5°）に、視線からの角度で台座（−32.5°）と支柱の頭（+21.1°）が入る（水平からの角度では −5.4° と +48.1°）
- 撮影（プリセット 0 の状態）: `content/main.json` の `overhead`・`center`・`edge-*`・`rig-view-stage`・`rig-view-arena-s`・`rig-view-console`・`rig-view-corner-sw` を `artifacts/round-rig-<カメラ>.jpg` に撮った。近くから・真上からの確かめは、追跡外の撮影用の文書 `artifacts/round-rig-cameras.json`（カメラだけを書いたもの）のカメラで撮った（`round-rig-tmp-<カメラ>.jpg`）。画像は Git の追跡外。一時的な照明は置いていない

撮影の所見:

- `rig-view-corner-sw`: 南西の支柱が画面の中央で床から立ち、リングまで伸びる。リングが頭上を左右へ曲がって続き、ムービングライトが等間隔に吊られ、光の筋が外の下へ伸びる。左上と右上に、下の弦の下に吊られたラインアレイが写る
- `rig-view-stage`: 北側のリングが弧を描き、ムービングライトが等間隔に並ぶ。ビジョンの枠の左右にラインアレイ、北東と北西の支柱の格子が縦に写る
- `overhead`: 32 本の光の筋が、円周に等間隔に放射状に並ぶ。床は 6 灯で照らされ、ほぼ一様な円に見える。リングとムービングライトは、この解像度（床の高さで 1 px が約 0.25 m）では細い線と点にしか見えない
- `center`・`edge-*`・`rig-view-arena-s`・`rig-view-console`: `center` では、北のリングのムービングライトから光の筋が外の下へ伸び、右寄りに北東の支柱が床から立つ。`edge-*` は外向きなので、観客・看板と、外の下へ伸びる光の筋だけが写り、光の筋はアリーナの床で切れる。`edge-s` の足元にスロープ。`rig-view-console` では、照らされた操作卓とパネルの左右の端に支柱が写る。`rig-view-arena-s` の手前の観客のカードが視界の下半分をふさぐのは前と同じ（子キー `round-arena` の担当）
- 追跡外のカメラ: `stage-oblique`（(0, 40, −60) から (0, 8, 0)）では、円形の床の縁に沿ってリングが回り、4 本の支柱が床から立つ。`post-sw-base` では、南西の支柱の台座が床の上にあり、縁の内側に立つ（浮いたり埋まったりは見えない）。`post-sw-head`・`mh-sw-close` では、支柱の頭の箱がリングの継ぎ目を覆い、その左右の `movinghead-18`・`-19` が下の弦の下に逆さに吊られ、レンズから光の筋が出る

遠近による `overhead` の見え方:

- `overhead`（真上 120 m、画角 75°）では、高さ 21.8 m のリングは、床（y 1.8）より約 1.2 倍大きく写る（(120 − 1.8) / (120 − 21.8) ≈ 1.20）。画像の明るさを横に読むと、床の縁は中心から約 99 px、リングとムービングライトの暗い点は 108〜118 px にあり、リングは床の縁の外に写る
- 形の上では、リングの外側の面（r 23.88 m）は床の縁（r 25 m）の内側にある
- 遠近のほぼ無い追跡外のカメラ `overhead-600`（(0, 600, 0) から真下、画角 6.6°、1920 × 1080）では、床の縁が中心から約 391 px（計算 391.4 px）、リングの外側の弦が約 387 px（計算 386.9 px）にあり、リングは床の縁の内側に沿って写る（`round-rig-tmp-overhead-600.jpg`、縁を拡大した `round-rig-tmp-overhead-600-edge-r/l/t.png`）。完了条件の「円形のトラスがステージの縁の内側に沿う」は、この画像と形の数値で確かめた
- `overhead` の画像でリングを床の縁の内側に写すには、中心線の半径を約 20.4 m 以下にする必要があり（計算値）、支柱が縁の機材の内側に入る。このため、半径は 23.5 m のままにし、`overhead` のカメラも変えていない
- 画角 4° のカメラは、capture に拒まれた（`CAPTURE_CAMERA_INVALID`。`fieldOfView` は 5〜170）。`overhead-close`（(0, 70, 0)、画角 50°）は遠近が大きく、リングは床の縁よりかなり外に写るが、支柱の足元は中心から約 399 px（計算の r 23.5 m と同じ）で、床の縁（約 425 px）の内側にある

### 目を横切る回数（round-rig）

[照明の演出（show-lighting）](#照明の演出show-lighting)の「プリセット」の「目を横切る回数」と同じ式・同じ数え方の模擬を、今の `rig.json` の 32 台でやり直した（模擬のスクリプトはリポジトリに入れていない）。

- **条件:**
  - 式: プリセット 3 の首振りと追いかけ（`Lighting.pg` の表の値。首振りは、前の値の 6 秒と今の値の 8 秒の両方）。各時刻の光の筋の円錐は、長さ 26.5 m、半径 0.09 m から 1.2 m（今の値）
  - 目の位置: 円形の床（中心から 25 m 以内）の x・z を 0.5 m 間隔で取り、床からの高さ 1.2・1.6・1.8 m の 3 通り（7,845 × 3 = 23,535 点）。前は ±36 m の正方形（63,075 点）
  - 60 fps で、プリセット 3 の全周期（首振り・追いかけ・色相の周期の最小公倍数。前の値で 24 秒、今の値で 8 秒）を計算した
  - 目の位置の明るさは「目を含む光の筋の色の相対輝度 × 明るさの波 × 0.55 × 層の数」（`show-brightness` は 1）。0.1 以上の反対向きの変化の組を 1 回とし、1 秒の窓で数えた。層の数は 1 層・2 層の 2 通り
  - プリセット 2・4 も同じ式で数えた（前は、首振りが無い・遅いので、プリセット 3 の結果で上限を確かめるとしていた）
- **同じ数え方であることの確かめ:** 同じスクリプトで、正方形のときの `rig.json`（round-stage の後の版）と ±36 m の目の位置を計算し直すと、前の結果（1 層 2.0 回、2 層 2.5 回で 52 点、例 (−27.5, 3.0, −18.0)）が、点の数の分布まで同じに出た
- **結果:**

| プリセット | 1 層 | 2 層 | 光の筋に入る回数（明るさの変化を考えない） | 補足 |
|---|---|---|---|---|
| 3（今の値、首振り 8 秒） | 最大 毎秒 2.0 回（304 点） | 最大 毎秒 2.0 回（816 点） | 最大 毎秒 2 回 | 例 (−14.5, 3.0, −3.0)。3.0 回・2.5 回の点は無い |
| 3（前の値、首振り 6 秒） | 最大 毎秒 2.0 回（3,904 点） | 最大 毎秒 3.0 回（60 点） | 最大 毎秒 2 回 | 2 層で 3.0 回の 60 点は、中心から 14.3〜15.0 m の輪の上にあり、90° ごとに同じ形で並ぶ。高さは 3 通りのどれにもある。例 (−14.0, 3.0, 3.0)（y は世界の座標で、床の上面 1.8 m + 1.2 m） |
| 2 | 0 | 0 | 0 | 光の筋は上を向き、床の上の目の高さを通らない |
| 4 | 最大 毎秒 0.5 回（780 点） | 最大 毎秒 0.5 回（780 点） | 0 | 光の筋は止まっていて、明るさの波（4 秒に 1 回）だけが変わる |

- **判断:** 前の値（首振り 6 秒）では、プリセット 3 の 2 層が上限と同じ毎秒 3.0 回になった（正方形のときは 2.5 回）。上限（1 秒に 3 回以下）は超えないが、show-lighting では、追いかけが 2 秒だった版の同じ 2 層 3.0 回を「上限に余裕が無い」として追いかけを 4 秒にした。点滅の上限は見る人の安全に関わるので、この決まりに揃えて、プリセット 3 の首振り（`flux/Lighting.pg` の `_moveSpeed` のプリセット 3 の値、Index 3）を 6 秒で 1 周（1.0471976 rad/s）から 8 秒で 1 周（0.7853982 rad/s）に遅くした。追いかけ（`_levelSpeed`）と、プリセット 2・4 の値は変えていない
- **値の選び方:** 1 つの値だけを変える候補を、小さい変化から計算した（首振りは 6.5〜8 秒を 0.5 秒刻みで、比べるために 9・10・12 秒も。追いかけは 4.5・5 秒）。試した値のうち、2 層の最大が 2.5 回以下になったのは首振り 8 秒だけだった。8.5・11 秒など、試していない値は分からない

| 変えた値 | 1 層 | 2 層 |
|---|---|---|
| 追いかけ 4.5 秒・5 秒（首振り 6 秒のまま） | 2.0 回 | 3.0 回（120 点・148 点） |
| 首振り 6.5 秒・7 秒・7.5 秒 | 3.0 回・2.0 回・3.0 回 | 3.0 回（184 点・88 点・260 点） |
| 首振り 8 秒（今の値） | 2.0 回 | 2.0 回 |
| 首振り 9 秒・10 秒・12 秒（比べるため） | 3.0 回 | 3.0 回（216 点・124 点・40 点） |

- **8 秒で減る理由の見込み:** 8 秒は色相の周期と同じで、追いかけ（4 秒）のちょうど 2 倍。`Lighting.pg` では首振りと色相の速さが同じ π/4 rad/s になり、同じ時刻 `t` から計算するので、光の筋が目を横切る時の色の組が、首振りの毎周期で同じになる。首振りの周期が色相と違う値（試した 6・6.5・7・7.5・9・10・12 秒）では、首振りの周期ごとに色相とのずれが変わり、その中に 3.0 回になる組がある見込み。どの組で 3.0 回になるかは調べていない
- **模擬の細かさの確かめ:** 首振り 8 秒で、目の位置を 0.25 m 間隔（94,251 点）にしても、120 fps にしても、1 層・2 層とも最大毎秒 2.0 回だった。首振り 6 秒で 0.25 m 間隔にすると、2 層は 3.0 回（200 点）で、前の結果と同じだった
- **余裕:** 今の値で、1 層・2 層とも最大毎秒 2.0 回。2 層は正方形のとき（2.5 回）より少なく、上限まで 1 回ある。光の筋に入る回数は、正方形のときの 3 回から 2 回に減った（首振りを遅くしても 2 回のまま）
- **反映の確かめ:** `resoloop flux deploy-manifest` で `lighting` だけが `update`、ほかの 3 つは `no-op`。宣言の diff は 0。プリセット 3 にして observe を約 2.5 秒おきに 5 回取ると、`light-yoke-3`・`light-head-3` の値から読んだ首振りの位相が毎秒 0.79 rad 進んだ（8 秒で 1 周なら 0.785、6 秒なら 1.047）。プリセット 3 の `overhead`・`rig-view-stage` を撮り直し、虹色の光の筋が出ることを確かめた（`artifacts/round-rig-fix1-preset-3-*.jpg`）。撮った後に `show-preset` を 0 に戻した。下の「プリセットの撮影（round-rig）」の画像は遅くする前に撮った。変えたのは首振りの速さだけで、向きの範囲と当たる点は変わらない
- **決まり:** プリセット 3 の首振りと追いかけを速くしない。首振りの周期は色相と同じ 8 秒から変えない。遅くするときも含め、光の筋・プリセットを足すとき、速さや明るさを変えるときは、この模擬で確かめる

### プリセットの撮影（round-rig）

- **切り替え:** `show-preset`（`ValueField<int>`。Component の ID は observe の全文から取った）の `Value` を、`resoloop component set` で 0〜5 に書き換えた。プリセットごとに `overhead`・`rig-view-stage`・`rig-view-arena-s` を撮った。動きのあるプリセット（2・3・4）は、切り替えてから 7 秒以上たってから撮った
- **値の確かめ:** 切り替えた後に observe で、受け口と色がプリセットの表のとおりになったことを確かめた。たとえば、プリセット 0 で `light-yoke-3` が β = 180°、プリセット 2 で `light-head-3` が φ = −30°、プリセット 4 で φ = +70°、プリセット 5 で `beam-material-3` と `stage-light-color` が 0（変わったこと: `finish`（#18）でプリセット 4 を φ = +76° にした。deploy の後の observe で、`light-head-<p>` の 8 つが φ = +76° の値になった。[仕上げの確認（finish）](#仕上げの確認finish)の「プリセット 4 の向き（finish）」）
- **真上の画像:** 遠近の小さい `overhead-600`（追跡外の撮影用の文書）で、プリセット 1〜4 も撮った。プリセット 0 は、上の「反映と撮影（round-rig）」の画像
- **画像（Git の追跡外）:**
  - `artifacts/round-rig-preset-<n>-<カメラ>.jpg`・`round-rig-preset-<n>-tmp-overhead-600.jpg`
  - 並べた画像 `round-rig-preset-mosaic-<カメラ>.jpg`
  - 明るさを上げた画像 `round-rig-preset-<n>-overhead-boost.jpg`・`round-rig-preset-<n>-tmp-overhead-600-boost.jpg`。`overhead-600` の方には、計算の床の縁（床の高さで r 25 m）の円を重ねた
- **戻したこと:** 撮った後に `show-preset` を既定値の 0 に戻し、observe で 0 を確かめた（`show-brightness` は 1 のまま）。宣言の diff は、撮影の前も後も 0 件（変更なし 1843）

撮影の所見（`overhead` は明るさを上げた画像と `overhead-600` で見た）:

| 番号 | `overhead` | `rig-view-stage` | `rig-view-arena-s` |
|---|---|---|---|
| 0 | 32 本の白い光の筋が、リングから外へ放射状に伸びる。床は白く照らされる。`overhead-600` では、光の筋の先がアリーナの床に丸く当たり、計算の 38.65 m の円の上に並ぶ。観客の最前列（約 43 m）の手前で終わる（round-rig の時点。観客を詰めた後は観客の中で終わる。[アリーナの観客とロープ（round-arena）](#アリーナの観客とロープround-arena)） | 白い光の筋が、リングから外（観客の側）の下へ伸びる。床は白っぽい灰色 | 外向きの光の筋が、カメラの側へ伸びる |
| 1 | 琥珀の光の筋が隣どうしで交差し、星形の輪になる。`overhead-600` では、光の筋の先はどれも計算の床の縁の円の内側 | 琥珀の光の筋が交差して床へ届く。床は橙色 | 交差した琥珀の光の筋が、観客の上に見える |
| 2 | 青い光の筋が、リングから内側の上へ長く伸び、ビジョンの枠に集まる | 青い光の筋が内側の上（空）へ伸び、先がビジョンの枠の側面の所で見えなくなる | 青い光の筋が、ビジョンの枠の周りに放射状に写る |
| 3 | 虹色の光の筋が、向きと長さを変えて床へ伸びる。`overhead-600` では、光の筋の先はどれも床の縁の円の内側 | 色の違う光の筋が床の上で交差する | 虹色の光の筋が内側の下へ伸びる |
| 4 | （変わったこと: この行は φ = +70° のときの撮影。`finish`（#18）で +76° にし、光の筋はリングの真下へほぼ垂直に下りる。撮り直していない）紫の短い光の筋が、リングのすぐ内側に 32 本並ぶ（ほぼ真下）。`overhead-600` では、どれも床の縁の円の内側 | 紫の光の筋が幕のように縦に並び、床の上で切れる | 紫の光の筋が縦に並ぶ |
| 5 | 光の筋は写らない。明るさを上げると、リングだけが細い輪に見える | 光の筋もライトも消え、ステージは暗い | 光の筋は見えない（ペンライトは光る） |

- **床を照らすプリセット 1・3・4:** 光の筋と、光の筋が床に当たる所は、円形の床の中に収まる（`overhead-600` と計算）。`overhead`（120 m）では、リングと同じ遠近のため、光の筋の根元（レンズ、y 20.47）は床の縁の外に写る
- **ライトの照らす範囲:** 6 灯の光は、床の縁の外のアリーナにも広がる（計算の照らす範囲と同じ）。プリセット 1 の `overhead-600` で、相対輝度が背景より 20 以上明るい範囲を半径の向きに読むと、アリーナの床の高さで、灯の向きは中心から 30.7 m、灯の間は 27.3〜28.2 m まで。全角 80° として計算した照らす円錐の外の縁は、アリーナの床で 32.6 m で、光は縁に向かって弱まる
- **床の縁の近くの明るさ:** `overhead-600` で床の相対輝度を円弧の上で読むと、中心から 22.5 m まで、灯の向きと灯の間でほぼ同じだった（プリセット 0 で 63〜76、プリセット 1 で 51〜60。8 bit の画素の値）。灯の間の縁が暗くなる様子は見えない。23 m より外は、リングと縁の演出機に隠れて真上からは読めない
- **プリセット 0・2:** プリセット 0 は外向き（観客の側）を照らし、プリセット 2 は空へ向く。プリセットの表の意図どおりだが、届く先が正方形のときから変わった（下の「後の子に持ち越すこと（round-rig）」）
- **プリセット 5:** 暗転

### 確かめていないこと（round-rig）

- **`SpotAngle` の意味:** 照らす円錐の全角として計算した。Resonite での意味は Reflection では確かめていない。半角なら、70 でも 80 でも照らす円錐は十分に大きく、床の全体が照らされるという結論は変わらない。プリセット 1 の `overhead-600` では、アリーナの床の明るい範囲は中心から 30.7 m までで、半角なら照らされるはずの 40〜42 m は背景と同じ暗さだった。全角の読み方と食い違わないが、値で確かめたことにはならない。問題が見つかったら、子キー `lighting-presets` で直す（lighting-presets でも意味は確かめていない。プリセット 0 の床の測定では、今の 6 灯だけで最小 ÷ 最大が 0.84 で、`SpotAngle` 80 は変えなかった。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「確かめていないこと（lighting-presets）」）
- **床の照度:** 照らす円錐に入るかを数えただけで、明るさの値（照度）は測っていない。画像で見た床の明るさは、上の「プリセットの撮影（round-rig）」の画素の値だけ
- **レンズの向きの横のずれ:** 計算では、32 台とも、上から見た向きが中心へ向かう向きから同じ向きに 0.27° ずれる。部品の局所のレンズの向きに横の成分があるためで、正方形のときも同じだった。直していない。画像では見分けられず、見た目に影響があるかは確かめていない
- **目を横切る回数:** 模擬の値で、実機で人が見て数えてはいない。目の位置は円形の床の上だけで、アリーナの観客の位置は数えていない。光の筋は円錐の内側か外側かで分け、縁のぼかしは考えていない
- **プリセット 2 の光の筋の先:** ビジョンの枠の中に入るのか、枠の後ろに隠れるのかは、画像では見分けられない（計算では、β = 0 の台の先は枠の中の y 28.2・中心から 2.4 m）（子キー `round-screens` の後は、中心の上に枠が無く、光の筋は枠の外形（r 28.70〜29.50）から 8.19 m 以上離れる計算。プリセット 2 は撮っていない。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「数値の確かめ（round-screens）」）
- **支柱の衝突判定:** `truss-v2` の bundle に衝突判定は無い（`truss-v1` と同じ）。床の上の支柱と台座は、歩いて通り抜けられる見込み。宣言から読んだ結論で、実機では試していない
- **縁の演出機と支柱:** 支柱にいちばん近い機材は `co2-jet-*-1`（上から見て 2.52 m）と `spark-machine-*-1`（2.57 m）（上の「数値の確かめ（round-rig）」）。宣言にあるのは機材の形だけで、噴き出す CO2 や火花の演出の形は無い。演出の範囲が支柱にかかるかは確かめていない
- **2 人以上での見え方と、保存して開き直したとき:** 前と同じく子キー `show-sync` で確かめる（利用者の確認を待つ: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「利用者に確かめてほしいこと（show-sync）」）

### 後の子に持ち越すこと（round-rig）

後の子が使う値は、上の「リングと支柱」「ムービングライトの吊り方」「光の筋の長さとプリセットの当たる点」「実際のライト（round-rig）」「ラインアレイ（round-rig）」の表にある。子ごとに、気を付けることを書く。

- **`round-arena`（#30）:**（3 つとも `round-arena` で確かめた。`Lighting.pg` とトラスは変えていない。[アリーナの観客とロープ（round-arena）](#アリーナの観客とロープround-arena)）
  - プリセット 0（客電）の光の筋は、アリーナの床の中心から 38.65 m に当たり、今の観客の最前列（約 43 m）に届かない（計算値と `overhead-600` の画像）。正方形のときは、北の辺の台が中心から約 50.4 m に当たり、観客を照らしていた（計算値）。観客を円形のステージの縁まで詰めた後に、プリセット 0 の向き（`Lighting.pg` の φ）を見直す。この子ではプリセット 0 の向き（`Lighting.pg` の φ）は変えていない（確かめたこと: 観客を詰めた後は、光の筋の先が観客の中（最前列から 10 m ほど外）に落ちることを撮影で確かめた。向きは変えていない。見え方がよいかは利用者に尋ねていない）
  - ライトの光は、アリーナの床の中心から約 31 m まで明るく写る（画像で読んだ値。計算の照らす円錐の外の縁は 32.6 m。上の「プリセットの撮影（round-rig）」）。ロープや支柱を置く範囲の明るさの目安になる（置いたこと: ロープと支柱は中心から 26.835〜27.165 m で、この明るい範囲の中にある）
  - リングと支柱（床の上の 4 本と台座）に衝突判定は無い。`truss-v2` の bundle に Collider は無く、正方形のときの `truss-v1` の宣言にも無かったので、この子での退行ではない。床の上の支柱は歩いて通り抜けられる見込みだが、実機では歩いて試していない。観客の配置や動線を決めるときに、支柱の所を通れてよいかを考える（考えたこと: 観客は中心から 28.181 m より外で、床の上の支柱（23.0〜24.0 m）とは重ならない。ロープと支柱にも衝突判定を付けていない）
- **`round-screens`（#31）:**（5 つとも `round-screens` で使い、確かめた。トラスと `Lighting.pg` は変えていない。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)）
  - リング: 中心線 r 23.5 m・y 21.8、内側の面 r 23.12 m、下の弦の下面 y 21.42、上面 y 22.18。支柱は φ = 30° + 90°k（中心から 23.0〜24.0 m、y 1.8〜22.18）（確かめたこと: 枠と画像の面は、トラスの頂点から 6.787 m 以上離れる。ステージの中心の目（y 3.0〜3.6）からリングを通る線は、内向きの画像の下端 y 27.50 に届かない（0.571 m 以上の余裕））
  - リングの内側の機材: ムービングライトは y 20.37〜21.42（レンズは中心から 23.22 m、y 20.47）、実際のライトは r 22.8 m・y 21.2、ラインアレイは中心から 22.72〜24.10 m・y 17.82〜21.42（確かめたこと: 枠の外形まで、ムービングライト 7.497 m 以上、ラインアレイ 7.386 m、実際のライト 8.273 m）（変わったこと: [スピーカー（speakers）](#スピーカーspeakers)の後のラインアレイは、中心から 22.227〜24.243 m・y 14.42〜21.42 の 8 台で、枠の外形まで 7.3666 m（計算値））
  - 光の筋: レンズから、プリセット 1・3・4 では床の中心から 3.785〜21.48 m の所へ、プリセット 2 では内側の上へ伸びる。スクリーンをリングの内側に置くときは、上の「光の筋の長さとプリセットの当たる点」から重なりを計算する（確かめたこと: スクリーンはリングの外（r 28.70〜29.50）に置いた。プリセット 0〜5 の光の筋は、枠の外形から 8.12 m 以上離れる）（変わったこと: `finish`（#18）でプリセット 4 を φ = +76° にし、プリセット 4 は床の中心から 23.48 m に当たる。プリセット 4 の光の筋は、枠・画像の面・縁のリングを合わせた外形から 8.32 m 離れる（計算値）。[仕上げの確認（finish）](#仕上げの確認finish)の「プリセット 4 の向き（finish）」）
  - プリセット 2 の光の筋の先は、β = 0 の台で y 28.2・中心から 2.4 m で、今のビジョンの枠（±6 m、y 23.2〜30.4）の中まで届く計算。撮影では、先が枠の側面の所で見えなくなる。正方形のときの北の辺の台は、先が中心から約 10.1 m で、枠の手前で終わっていた（計算値）。ビジョンを作り直すときに、プリセット 2 の光の筋との関係を見直す（`Lighting.pg` の φ を変えるか、スクリーンの位置で決める）（見直したこと: スクリーンの位置で決めた。中心の上に枠は無くなり、プリセット 2 の光の筋は枠の外形から 8.19 m 以上離れる（計算値）。`Lighting.pg` の φ は変えていない。プリセット 2 は撮っていない）
  - `cam-top` の決め方の前提（中心の上にトラスが無い）は、リングでも変わらない（[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「カメラ」）（確かめたこと: 中心の上にはスクリーンも無い。`cam-top` は変えていない）
- **`speakers`（#32）:**（2 つとも `speakers` で使い、確かめた。[スピーカー（speakers）](#スピーカーspeakers)）
  - ラインアレイは、リングの下の弦の下面（y 21.42）から吊る。外側の下の弦の中心は中心から 23.855 m で、今は上端の吊り具をその真下（23.851 m）に置いた（使ったこと: 8 台とも、吊り具の中心を r 23.85496〜23.85498・y 21.42 に置いた）
  - 今の φ は 75° + 90°k で、ムービングライトの間（隣の 2 台から 5.625°、弧で約 2.3 m）。今の大きさで、ムービングライトから上から見て最小 1.53 m 離れる。大きくするときや増やすときは、ムービングライト・支柱（30° + 90°k）・実際のライト（37.5° + 60°k、r 22.8 m、y 21.2）と重ならない角度と大きさにする（確かめたこと: φ = 41.25° + 45°k（ムービングライトの隣り合う 2 台の中間）にし、ムービングライトから 1.1753 m（宣言の向き）・1.1644 m（プリセット 0〜5）、支柱から 3.4086 m、実際のライトから 0.9373 m 離れる（どれも 3 次元の距離の計算値））
- **`lighting-presets`（#33）:**
  - ムービングライトの位置と root の回転の式、レンズの値、プリセットごとの当たる点は上の表にある。同じ位相 `p` の 4 台は 90° おきで、β > 0 は上から見て反時計回り、φ > 0 はレンズを下げる（使ったこと: 6・7 のムービングライトは、プリセット 5 と同じ既定の向き（β = 0°、φ = +31°）で止める。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「プリセット 6・7（lighting-presets）」）
  - 実際のライトは r 22.8 m・y 21.2・φ = 37.5° + 60°k、`SpotAngle` 80（理由は上の「実際のライト（round-rig）」）。床の点から照らす灯までの距離は最大 34.0 m（使ったこと: 全体照明の床のライト 6 灯は、この 6 灯と同じ r・y・狙う点・`SpotAngle` 80・`Range` 55 で、φ を 30° 回した 7.5° + 60°k に置いた。今の 6 灯の値は変えていない。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「足したライトと受け口（lighting-presets）」）
  - 目を横切る回数: プリセット 3 は、首振りを 6 秒から 8 秒に遅くして、1 層・2 層とも最大毎秒 2.0 回（6 秒では 2 層で 3.0 回と、上限と同じだった）。首振りの周期は色相と同じ 8 秒。試した値（首振り 6.5・7・7.5・9・10・12 秒、追いかけ 4.5・5 秒）は、遅い値でも 2 層で 3.0 回だった（試していない値は分からない）。新しいプリセット（全体照明・マイクスポット）を足すときや、速さ・明るさを変えるときは、上の「目を横切る回数（round-rig）」と同じ条件で確かめる（確かめたこと: 全体照明・マイクスポットは、首振り・明るさの波・虹色・揺れをどれも 0 にして止め、光の筋の明るさも 0 にしたので、目を横切る回数は 0。上と同じ条件の模擬はしていない）
  - プリセット 4 の幕と機材・操作する人: プリセット 4（φ = +70°）の光の筋は床の中心から 21.48 m に当たり、round-stage で置いた中継カメラ・フォグマシン（r 21.5 m）と操作卓（r 21 m）の円と同じ半径にある。床に当たる点から `broadcast-camera-*`・`fog-machine-*` の位置までは水平に 0.64 m、`console` までは 0.90 m。操作する人の立つ所の目の位置 (−15.3795, 3.45, −15.3795) は、`movinghead-20` の光の筋の円錐の 0.03 m 内側にある（計算値）。明滅は毎秒 0.5 回で上限の中にあり、光の筋は物を照らさない（加算の `UnlitMaterial` の円錐）ので、安全の問題ではない。ただ、操作する人は、ゆっくり明滅する紫の幕の縁の中で卓を操作することになる。プリセット 4 の向きを直すときや、プリセットを足すときに考える（扱っていない: lighting-presets ではプリセット 0〜5 の値を変えていない。足した 6・7 の光の筋は明るさ 0）（変わったこと: `finish`（#18）の利用者の確認で「操作しづらい」との答えを受け、φ を +76° にした。目の位置・操作卓の上面で手を置く所・持ち運び用のパネルの最初の位置は、どの円錐からも水平に 1.1 m 以上外になった。円錐から中継カメラ・フォグマシン・操作卓の外形の箱までは 0.457・0.953・1.151 m（どれも計算値）。直した後に、利用者が操作卓に立って操作のしやすさと幕の見え方を確かめ直し、回答は「OK」（問題なし）。[仕上げの確認（finish）](#仕上げの確認finish)の「プリセット 4 の向き（finish）」）
  - `SpotAngle` が全角か半角か（上の「確かめていないこと（round-rig）」）（扱っていない: lighting-presets でも確かめていない。足したライトの `SpotAngle`（床のライト 80・マイクスポット 10）も全角として決めた。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「確かめていないこと（lighting-presets）」）
  - `flux/Lighting.pg` のコメントが正方形のときの書き方のまま: 冒頭のコメントは位相 `p` を「辺に沿った位置」、同じ `p` の 4 台を「辺ごとに 1 台」と書き、`_levelStep` の上のコメントは追いかけの山が「各辺に沿って」時計回りに進むと書く。リングには辺が無く、同じ `p` の 4 台は 90° おきに並ぶ（上の「ムービングライトの吊り方」）。実行には影響しない。この子では `Lighting.pg` の編集を速さの値とそのコメントに限ったので、直していない。`Lighting.pg` を直すときに、このコメントも直す（扱っていない: lighting-presets でも直していない）（変わったこと: `finish`（#18）で、プリセット 4 の向きを直した commit で、冒頭のコメントと `_levelStep` の上のコメントを今のリングに合わせて直した。[仕上げの確認（finish）](#仕上げの確認finish)の「プリセット 4 の向き（finish）」）
  - 縁の演出機と支柱: 支柱にいちばん近い `co2-jet-*-1`・`spark-machine-*-1` は、上から見て最小 2.52 m。CO2 や火花の演出を付けるときに、その範囲が支柱にかかるかを確かめる（上の「確かめていないこと（round-rig）」）。かかるなら、演出の範囲か、演出機・支柱の角度を見直す（扱っていない: lighting-presets は CO2・火花の演出を付けていない）
- **`drones`（#35）:**
  - 会場の上を飛ばすときに避けるもの: リング（中心から 23.08〜23.92 m、y 21.42〜22.18）、支柱（φ = 30° + 90°k、中心から 23.0〜24.0 m、y 1.8〜22.18）、ムービングライト（y 20.37〜21.42）、ラインアレイ（中心から 22.72〜24.10 m、y 17.82〜21.42）、ビジョンの枠（±6 m、y 23.2〜30.7。`round-screens` で変わる）（変わったこと: 今のビジョンの枠の外形は r 28.70〜29.50 m・y 27.00〜53.20 の 360° のリング。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「後の子が使う値（round-screens）」）（変わったこと: [スクリーンの縁の虹色のリング（screens-rim）](#スクリーンの縁の虹色のリングscreens-rim)で、縁に虹色のリングを足した。枠・画像の面・リングを合わせた外形は r 28.68〜29.52 m・y 26.975〜53.20。その節の「後の子が使う値（screens-rim）」）（変わったこと: 今のラインアレイは、φ = 41.25° + 45°k の 8 台で、中心から 22.227〜24.243 m、y 14.42〜21.42。[スピーカー（speakers）](#スピーカーspeakers)の「後の子が使う値（speakers）」）（扱ったこと: [警備ドローン（drones）](#警備ドローンdrones)の経路は中心から 38 m より外で、リング・支柱・ムービングライト・ラインアレイ・ビジョンの枠の外を飛ぶ。mesh までの最小は、トラス 14.1181 m、ムービングライト 15.4381 m 以上（下限）、ラインアレイ 14.3295 m、ビジョンの枠と画像の面 13.9466 m（計算値。その節の「数値の確かめ（drones）」））
  - 光の筋はレンズ（y 20.47、中心から 23.22 m）から、プリセット 0 で外の下へ（アリーナの床の中心から 38.65 m まで）、1・3・4 で内側の下へ、2 で内側の上へ（y 28.2 まで）伸びる。光の筋とトラスに衝突判定は無い（扱ったこと: drones で、光の筋の円錐の面までの最小は、プリセット 0 で 5.51 m。プリセット 1〜7 は水平の下限だけで判定し、14.43 m 以上（計算値。[警備ドローン（drones）](#警備ドローンdrones)の「数値の確かめ（drones）」））（変わったこと: `finish`（#18）でプリセット 4 を φ = +76° にし、プリセット 4 の光の筋はリングの真下へほぼ垂直に下りる。プリセット 4 の水平の下限は 13.34 m（計算値））

## アリーナの観客とロープ（round-arena）

アリーナの観客を、[円形のステージ（round-stage）](#円形のステージround-stage)の縁のすぐ外まで円形に詰め（`blender/crowd_cards.py`、bundle `arena-crowd-v2`）、ステージの台と観客の間に、ロープの立ち入り制限（支柱 83 本とロープ 82 本。`blender/rope_barrier.py`、bundle `rope-barrier-v1`）を円周に並べた。宣言で変えたのは、`content/megastage/venue.json` の `include` の bundle の行（`arena-crowd-v1` を `arena-crowd-v2` に替え、`rope-barrier-v1` を足した）と、`Venue` の下の新しい Slot `rope-barrier` だけ。`arena-crowd-v1` は `git rm` で消した。観客の行（prototype `crowd`、key `crowd-cards`）の key・名前・位置・回転、観客とペンライトの key と組、材質（`crowd-unlit`・`penlight-material-<g>`）、`crowd-drives` の受け口、`arena-ground`、スロープ `stage-ramp`、`flux/` は変えていない。Meshy は使っていない（消費 0）。角度 φ は北（+Z）から東（+X）へ測り、位置は (r sin φ, y, r cos φ)。

### 後の子が使う値（round-arena）

子キー `speakers`（#32）など、アリーナの床に物を置く子が使う。値は Blender のスクリプトの定数と、bundle の mesh から読んだ値（下の「数値の確かめ（round-arena）」）。

| 項目 | 値 |
|---|---|
| ロープの円周 | 中心から 27.0 m。ロープの頂点は中心から 26.964〜27.017 m、y 0.785〜0.935 |
| 支柱の本数と位置 | 83 本。φ_j = 187° + j × 346° / 82（j = 0〜82、360° で割った余り。刻み 4.219512°）で、位置は (27.0 sin φ_j, 0, 27.0 cos φ_j)。φ = 0° に j = 41 の支柱がある |
| 支柱の間隔 | 隣の支柱の中心の間は、弧で 1.988398 m |
| 切れ目の端の支柱 | φ = 187°（x −3.290、z −26.799）と φ = 173°（x +3.290、z −26.799）。台座の内側の縁は \|x\| = 3.125 で、空ける範囲（\|x\| ≤ 3）の外 |
| 支柱の台座と高さ | 台座は中心から 26.835〜27.165 m、y 0〜0.04。支柱の上端は y 1.01、ロープを掛ける所は y 0.92 |
| ロープ | 隣の支柱の間に 82 本。切れ目（φ = 173°〜187° の間）には張らない |
| ステージの台とロープの間の帯 | r 25〜27 m。台の縁（25.0 m）から支柱の台座の内側の縁（26.835 m）までは 1.835 m。サブウーファー 16 台（上から見た形は中心から 25.054〜25.654 m）がこの帯にある（変わったこと: [スピーカー（speakers）](#スピーカーspeakers)の後は、サブウーファー 24 台が中心から 25.050〜25.753 m にある） |
| サブウーファーとロープ・支柱 | 上から見て最小 1.186 m（支柱）・1.311 m（ロープ）（変わったこと: speakers の後の 24 台は、支柱の台座の内側の縁（r 26.835）まで半径の向きに 1.0816 m、ロープ（r 26.964）まで 1.2106 m、上から見たロープと支柱の mesh まで頂点どうしで 1.0950 m（計算値。測り方は speakers の「数値の確かめ（speakers）」）） |
| 観客の最前列 | カードの中心の行は r 28.5 m から 1.0 m ごとに外へ並ぶ（中心の最小 28.250 m）。頂点の最小はカード 28.181 m・ペンライト 28.191 m。ほかの物との間を決めるときは、頂点の最小（28.181 m）を使う |
| 観客の外側の縁 | アリーナのカードの頂点の最大 68.843 m（下段スタンドの前の壁 r 70 m の内側） |
| 観客とロープ・支柱 | 上から見て最小 1.048 m（カードと支柱） |
| 空ける範囲 | x = −3〜+3、z = −36.25〜−24.95（[円形のステージ（round-stage）](#円形のステージround-stage)の「後の子が使う場所」）。観客のカード・ペンライト・ロープ・支柱の頂点は 0、上から見てこの範囲にかかる三角形も 0 |
| スロープの板との距離 | 上から見て支柱 1.625 m、ロープ 1.786 m、観客 1.627 m |

- **通り道:** 帯（r 25〜27 m）から、ロープの切れ目（端の支柱の台座の間、x = −3.125〜+3.125）を通り、スロープの両側を通って下端の前へ出られるように空けた。空いていることは数値と画像で確かめた。歩いて通れるかは試していない（下の「確かめていないこと（round-arena）」）
- **名前:** `Venue` の下の Slot `rope-barrier`（名前 `Rope barrier`）の中に、prototype `rope` を key `rope-barrier-mesh`（名前 `Rope barrier`、ObjectRoot `rope-barrier-mesh-root`）で 1 回置いた。その下に `RopeBarrierPosts`（支柱）と `RopeBarrierRopes`（ロープ）の 2 つの Slot があり、それぞれ `StaticMesh` と `MeshRenderer` を持つ。材質は、`KisarazuMegaStage` の直下の `rope-providers` の下にある `PBS_Metallic` 2 つ（宣言で上書きしていない）
- 観客の key（`crowd-<sector>-<g>`・`penlight-<sector>-<g>`・`penlight-material-<g>`・`crowd-unlit`）と組の分け方は、[近景の観客と下段スタンド](#近景の観客と下段スタンド)の「後の子が使う名前」のまま
- 衝突判定は、ロープにも支柱にも付けていない（見た目だけ。Issue #30 の対象外）

### 観客のカード（arena-crowd-v2）

`blender/crowd_cards.py` の、アリーナの行の作り方だけを変えた。下段スタンドのカードは v1 と同じ。

- **行:** 会場の中心を中心とする円の行。カードの中心は r 28.5 m から 1.0 m ごとに r 68.5 m まで 41 行。列は各行の円周に沿って 1.6 m ごと。行の始まりの角度を行ごとに黄金角ずつずらし、区画・組の境目に列がそろわないようにした
- **揺らし:** 沿う向き ±0.3 m、半径の向き ±0.25 m（v1 と同じ値）。カードの大きさ・倍率・中心への向けと ±6° の揺らし・左右反転・下の辺の沈み・アトラスのセルの選び方・ペンライトの置き方（確率 0.75、手の位置、0.04 m 手前）も v1 と同じ
- **空ける範囲:** 上から見て空ける範囲にかかるカードは、ペンライトごと置かない。カードは上から見ると下の辺の線分になるので、4 つの角が範囲の外でも、下の辺が範囲の角を横切れば外す。そのカードのペンライトの板が範囲にかかるときも外す
  - 判定は 2 回に分けている。角が範囲に入るカードは、アトラスのセルを選ぶ前に外す。下の辺とペンライトの判定は、セルとペンライトを決めた後に行う。この順を変えると、外したカードが引く乱数の数が変わり、それより後のアリーナのカードがすべて変わる
  - 外したのは 42 枚。41 枚は角が範囲に入るもの。残る 1 枚は、4 つの角は範囲の外にあるが、下の辺が範囲にかかり、ペンライトの板も範囲にかかっていた
- **乱数:** アリーナの行は、新しい種 20261204 の乱数の列から取る。下段スタンドは、元の種 20261203 の列を、v1 のアリーナの行（4,771 枚）が使うのと同じ回数・同じ順で進めてから使う（`advance_rng_past_v1_arena`。形は作らず、乱数だけを引く）。このため、下段スタンドのカードは v1 と同じになる（下の「数値の確かめ（round-arena）」）
  - 空の実行は、v1 のアリーナの行の値の写し（`V1_ARENA_*`）だけを読む。v2 のアリーナの行の値を変えても、下段スタンドは変わらない
  - 空の実行が数えたカードが 4,771 枚（`V1_ARENA_CARD_COUNT`）でなければ、スクリプトはエラーで止まる。乱数を引く順を守る検査は無い（下の「作り直し方（round-arena）」の注意）
- **変えていないもの:** object 名、材質の名前（`CrowdCards`・`Penlight0`〜`Penlight3`）、組の数 4、区画と組の分け方、原点（会場の中心）、collection `ArenaCrowd`。`fragment.json` の v1 との違いは、asset の `source` のパス 32 行だけ

| | v1 | v2 |
|---|---|---|
| カード（アリーナ） | 4,771 | 7,767 |
| カード（下段スタンド） | 15,499 | 15,499 |
| カード（合計） | 20,270 | 23,266 |
| ペンライト（アリーナ） | 3,170（合計から下段スタンドを引いた値） | 5,050 |
| ペンライト（下段スタンド） | 10,176 | 10,176 |
| ペンライト（合計） | 13,346 | 15,226 |

### ロープと支柱（rope-barrier-v1）

`blender/rope_barrier.py` が Blender の手続きで作る。

| 部分 | 形 |
|---|---|
| 台座 | 丸い重し。直径 0.33 m・厚さ 0.04 m で、上の縁を面取りした。24 角 |
| 柱 | 直径 0.05 m、y 0.04〜0.95。12 角 |
| 上の飾り | 直径 0.08 m の球、中心 y 0.97（上端 y 1.01）。12 × 6 |
| 支柱 1 本 | 三角形 288（上限 300） |
| ロープ | 断面は直径 0.035 m の 6 角。端は y 0.92（柱の中心）で、真ん中が 0.12 m 下がる放物線。1 本を 10 区間に分ける |

- **object:** 支柱 83 本を 1 つの object `RopeBarrierPosts`、ロープ 82 本を 1 つの object `RopeBarrierRopes` にまとめた（draw sections 2）。頂点は世界の座標で、宣言では `position` [0, 0, 0]・`rotation` [0, 0, 0, 1] で置く
- **材質:** 書き出しで `PBS_Metallic` になる
  - `StanchionChrome`: Blender で金属 1.0・粗さ 0.15・色 (0.8, 0.8, 0.82)。実機の値は AlbedoColor (0.906, 0.906, 0.916, 1)（sRGB）・Metallic 1・Smoothness 0.85
  - `BarrierRope`: 金属 0・粗さ 0.7・深い赤 (0.45, 0.04, 0.06)。実機の値は AlbedoColor (0.701, 0.221, 0.272, 1)（sRGB）・Metallic 0・Smoothness 0.3
- **Meshy を使わなかった理由:** Issue #30 は、支柱を Meshy と Blender のどちらで作るかをエージェントに任せていた。支柱は円柱・円板・球だけの形で、手続きで寸法どおりに作れる。83 本を 1 つの object にまとめられる（Meshy のモデルを prototype で 83 回置くと、MeshRenderer が 83 個になる）。クレジットも使わない

### 作り直し方（round-arena）

studio worktree の root で、次の順に実行する（`blender/local/` は Git の追跡外）。書き出し先は新しいディレクトリでなければならない。書き出し直すときは、古い bundle を `gomi` で消してから行う。

観客（`arena-crowd-v2`）:

1. `resoloop blender run blender/crowd_cards.py --arg=--output --arg=blender/local/arena-crowd.blend --json`
2. `resoloop blender export blender/local/arena-crowd.blend --output content/megastage/bundles/arena-crowd-v2 --name ArenaCrowd --parent KisarazuMegaStage --collection ArenaCrowd --preserve-hierarchy --json`
3. 断片にする（commit の前に必ず）。[近景の観客と下段スタンド](#近景の観客と下段スタンド)の「断片への変換」の `arena-crowd-v1` のコマンドの、パスだけを `content/megastage/bundles/arena-crowd-v2` にしたもの（`--name-key`・`--unmanaged-position`・`--unmanaged-rotation`・`--material`・`--relative-report` は同じ）
4. `resoloop validate content/megastage/bundles/arena-crowd-v2/model.apply.json --json` が `ok: true`。絶対パスの grep（「2D の層の試作」の「`report.json` の絶対パス」）と、50 MB を超えるファイルが無いことの確認

ロープと支柱（`rope-barrier-v1`）:

1. `resoloop blender run blender/rope_barrier.py --arg=--output --arg=blender/local/rope-barrier.blend --json`
2. `resoloop blender export blender/local/rope-barrier.blend --output content/megastage/bundles/rope-barrier-v1 --name RopeBarrier --parent KisarazuMegaStage --collection RopeBarrier --json`
3. 断片にする（commit の前に必ず）: `uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/rope-barrier-v1 --prefix rope --prototype --relative-report`
4. 観客と同じく、validate・絶対パスの grep・50 MB の確認

作り直すときの注意:

- **空ける範囲の値は 2 か所にある:** `blender/crowd_cards.py` と `blender/rope_barrier.py` が、それぞれ `EXCLUSION_X_MIN`・`EXCLUSION_X_MAX`・`EXCLUSION_Y_MIN`・`EXCLUSION_Y_MAX` と `is_in_exclusion_zone` を持つ（Blender の座標なので、`Y` は Resonite の z）。片方だけを変えると、観客とロープで空ける範囲がずれるが、どちらのスクリプトもエラーを出さない。変えるときは 2 つとも同じ値に直し、スロープの範囲（[円形のステージ（round-stage）](#円形のステージround-stage)の「後の子が使う場所」）と合わせる
- **空ける範囲の確かめは、2 つのスクリプトで違う:** `crowd_cards.py` は、空ける範囲に頂点があるときと、上から見て範囲にかかる三角形があるとき（`footprint_hits_exclusion_zone`。頂点が範囲の外でも、辺が範囲を横切るもの）に、エラーで止まる。`rope_barrier.py` が止めるのは、範囲に頂点があるときだけで、辺が範囲を横切るかは見ない。今の支柱とロープは、上から見て範囲にかかる三角形が 0（下の「数値の確かめ（round-arena）」）。支柱の位置・大きさ・本数を変えたときは、上から見て空ける範囲にかかる三角形が 0 であることを別に確かめる
- **下段スタンドのカードは、乱数の引き方の写しが守る:** 下段スタンドが v1 と同じになるのは、`advance_rng_past_v1_arena` が v1 のアリーナの行の乱数の引き方（順と回数）を写しているから
  - 空の実行は、v1 の値の写し（`V1_ARENA_SQUARE_HALF`・`V1_ARENA_FIRST_OFFSET`・`V1_ARENA_ROW_STEP`・`V1_ARENA_COL_STEP`・`V1_ARENA_JITTER_ALONG`・`V1_ARENA_JITTER_ACROSS`・`V1_ARENA_MIN_SQUARE_CHEB`・`V1_ARENA_MAX_RADIUS`）だけを読む。v2 のアリーナの行の値（`ARENA_ROW_STEP`・`ARENA_COL_STEP`・`ARENA_JITTER_ALONG`・`ARENA_JITTER_ACROSS`・`ARENA_MAX_RADIUS` など）を変えても、下段スタンドは変わらない。`V1_ARENA_*` は消した v1 の bundle の値で、調整しない
  - 空の実行が数えたカードが、v1 のアリーナのカードの数 4,771（`V1_ARENA_CARD_COUNT`）と違えば、スクリプトはエラーで止まる
  - 数が 4,771 のまま乱数を引く順や回数が変わったときは、止まらない。`advance_rng_past_v1_arena` の乱数の引き方や、アリーナと下段スタンドの両方のカードを作る `add_card_and_penlights` の乱数の引き方を変えると、エラーを出さずに下段スタンドのカードが変わることがある。変えたときは、下段スタンドのカード（中心から 70 m 以上の頂点）を v1 と比べ直す（比べ方は下の「数値の確かめ（round-arena）」。v1 の mesh は、`arena-crowd-v1` を消した commit より前の履歴から `git show` で読む）

### 数値の確かめ（round-arena）

bundle の mesh（`*.mesh.json`。頂点は Resonite の座標で、y が上）を宣言の位置と回転で置き、上から見た (x, z) で計算した（計算のスクリプトは Git に入れていない）。観客とロープは原点・回転なしで置くので、mesh の座標がそのまま世界の座標になる。距離は部品の凸包どうしの最小の距離で、支柱とロープは 1 本ずつ、観客はカード・ペンライトの板 1 枚ずつ、サブウーファーは `props.json` の 16 行の位置と回転で置いた mesh、スロープは板の箱の 8 隅で計算した。

| 確かめたこと | 結果 |
|---|---|
| 空ける範囲の頂点 | 支柱 0・ロープ 0・カード 0・ペンライト 0 |
| 空ける範囲に上から見てかかる三角形（頂点が外にあっても辺が横切るもの） | 支柱 0・ロープ 0・カード 0・ペンライト 0 |
| ロープ・支柱とサブウーファー | 支柱 1.186 m（φ 33.76° の支柱と `subwoofer-n-3`）、ロープ 1.311 m（φ 122.4°〜126.6° の間のロープと `subwoofer-e-3`）。0.5 m 以上の条件を満たす（替える前の `subwoofer-v1` の 16 台の値。[スピーカー（speakers）](#スピーカーspeakers)の後の値は、上の「後の子が使う値（round-arena）」の注記） |
| ロープ・支柱と観客 | カードと支柱 1.048 m、カードとロープ 1.182 m、ペンライトと支柱 1.058 m、ペンライトとロープ 1.188 m（中心から 31 m より内側に頂点のあるカード 333 枚・ペンライト 211 本を調べた） |
| スロープの板（上から見て x ±1.5、z −33.250〜−24.906） | 支柱 1.625 m（端の支柱）、ロープ 1.786 m、観客 1.627 m（スロープの近くの板 191 枚を調べた）。板の北の端が −24.906 なのは、板の厚さの下の縁が床の下に入る分 |
| 支柱の台座 | 中心から 26.835〜27.165 m（y ≤ 0.04 の頂点。全頂点でも同じ範囲） |
| 支柱の高さ | y 0〜1.010 |
| 支柱の数 | 角度で分けて 83。1 本あたり三角形 288 |
| 端の支柱 | 頂点の平均で (−3.288, −26.801)・φ 186.995° と (+3.293, −26.801)・φ 172.995° |
| 支柱の間隔 | 頂点の平均から求めた中心どうしの弧で 1.985〜1.991 m（設計値 1.988398 m。平均の取り方による差の範囲） |
| ロープ | 82 本。中心から 26.964〜27.017 m、y 0.785〜0.935。切れ目（φ 173.5°〜186.5°）の頂点 0 |
| 観客の最前列 | 頂点の最小はカード 28.181 m・ペンライト 28.191 m（28.0 m より外） |
| 観客の外側の縁 | アリーナのカードの頂点の最大 68.843 m（下段スタンドの前の壁 70 m より内側） |
| 下段スタンドのカードの v1 との一致 | 32 / 32 の mesh で一致。中心から 70 m 以上の頂点を 1e-5 m に丸めた集合と、重複を含めた数がどちらも同じ。頂点数は v1・v2 とも 102,700。座標で並べて比べた差の最大は 0.0 m |

### 反映と撮影（round-arena）

- `resoloop validate content/main.json` は `ok`（Slot 658・Component 986・参照 1017）、`./scripts/verify.sh </dev/null` は終了コード 0
- 反映の前に、`KisarazuMegaStage` の直下の子を hierarchy で確かめた（28）。新しい `rope-providers` は、モジュールの名前（`Init`・`Lighting`・`ScreenDrive`・`Crowd`）と重ならない。apply の後は 29（`rope-providers` が増えた）
- 反映前の diff（`studio_worktree.py run` の `--mode diff`）は、作成 50・更新 0・名前の変更 0・削除 0、変更なし 1811。すべて `KisarazuMegaStage` の下と asset で、`Root`・ユーザー・システムの Slot は出なかった
  - 作成: asset 34（観客の mesh 32・ロープと支柱 2）、Slot 8（`rope-providers` の下までの 4 と、`rope-barrier` の下までの 4）、Component 8（材質 2・ObjectRoot・自動で付く `AI_GeneratedContent`・`StaticMesh` 2・`MeshRenderer` 2）
  - 観客の mesh の asset は key が v1 と同じで、`source` のパスだけが `arena-crowd-v2` に変わったので、作成（取り込み直し）になった。観客の Slot（`crowd-<sector>-<g>`・`penlight-<sector>-<g>`）の作成・削除・作り直しは無く、ペンライトの材質・`crowd-unlit`・`crowd-drives` の変更も無かった
- apply（`--prune` なし。削除の候補が無かった）は、asset 34 を取り込み、Slot 8・Component 8 を作り、Component 32 を更新した。更新は、16 個の `crowd-<sector>-<g>` と 16 個の `penlight-<sector>-<g>` の `StaticMesh` の URL。diff には出ず、apply が取り込んだ後に書き換えた（[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の `truss-v2` と同じ形）。削除は 0。apply の後の diff は 0 件（変更なし 1861）
- `Crowd cards` の下の Slot 33 個（`Crowd cards`・`crowd-*` 16・`penlight-*` 16）の ID は、apply の前と後で同じだった（作り直されていない）
- inspect で、作った Component 8 個の `Enabled` がすべて true であることを確かめた。観客の `StaticMesh` と `MeshRenderer` の `Enabled` も true のまま
- state では、v1 と同じ key の観客の asset の記録が、v2 の `source` で上書きされた。v1 の mesh を指す Component は無い（32 個の URL はどれも新しい値）
- 一時的な照明は置いていない（照明の演出のライトが点いた状態で撮った）
- 撮影（プリセット 0、揺れあり）: `content/main.json` の `overhead`・`center`・`edge-*`・`corner-*`・`rig-view-arena-s` を `artifacts/round-arena-<カメラ>.jpg` に撮った。近くから・真上からの確かめは、追跡外の撮影用の文書 `artifacts/round-arena-cameras.json`（カメラだけを書いたもの）の次のカメラで撮った（`round-arena-tmp-<カメラ>.jpg`）。画像は Git の追跡外

| カメラ | 位置 → 狙い | 画角 |
|---|---|---|
| `overhead-600` | (0, 600, 0) → 原点（round-rig と同じ） | 6.6° |
| `overhead-close` | (0, 70, 0) → 原点 | 50° |
| `ramp-gap-oblique` | (0, 18, −46) → (0, 0, −30)（南のスロープの通り道を、南の斜め上から） | 60° |
| `ramp-gap-side` | (−12, 7, −36) → (0, 0.5, −29)（同じ所を、南西の斜め上から） | 60° |
| `rope-posts-close` | (25.36, 1.5, −2.67) → (26.99, 0.7, 0.655)（帯の中から、φ 88.6° の支柱まで約 3.7 m） | 60° |
| `rope-n-close` | (0, 2.6, 24.6) → (0, 0.6, 28.0)（北の縁から、φ 0° の支柱まで約 3.2 m） | 70° |
| `edge-n-down`・`edge-s-down` | `edge-n`・`edge-s` と同じ位置 (0, 3.4, ±24) → (0, 0.5, ±32)（狙いだけを下げた） | 75° |

撮影の所見:

- `overhead`: 観客が円形の床のまわりを円の輪で囲み、round-stage で目立った観客の内側の暗い正方形は無い。観客の輪の内側の縁と床の縁の間の暗い細い輪（帯とロープ）も円に見える。`overhead-close` でも同じ
- `overhead-600`（明るさを上げた画像と、東・南の縁の切り出し）: 床の縁のすぐ外に、赤い点線（ロープ）と白い点（支柱）の円が等間隔に並び、その外に観客の弧の行が並ぶ。南だけ点線が切れ、スロープの白い長方形の両側と先に、観客の無い暗い所が空く
- **宣言の `edge-*`・`corner-*`:** 8 枚とも、画面の下端に最前列の観客の足元が来て、ロープと支柱は画面の下の外にあり、写らない（下端を明るくした切り出しにも写らない）。カメラは中心から 24 m・高さ 3.4 m で水平に外を向き、縦の画角は 75°（視線から上下に 37.5°）。r 27 m の支柱の上端（y 1.01）は視線から約 38.5° 下で、画面の下の外になる。`edge-s` では、足元からスロープが下り、その両側と先の観客が空いている（ロープは写らない）。`content/main.json` はこの子の担当ファイルではないので、カメラは変えていない
- **追跡外の `edge-n-down`・`edge-s-down`（宣言の `edge-n`・`edge-s` と同じ位置から、狙いだけを下げた）:** `edge-n-down` では、手前に等間隔の支柱 5 本と、支柱の間でたるむ赤いロープが写り、その向こうに観客が写る。`edge-s-down` では、スロープの両側に端の支柱が 1 本ずつ立ち、その間（スロープの上）にはロープが無く、スロープの両側と先の観客が空いている
- **等間隔:** `rope-n-close`・`rope-posts-close`・`edge-n-down` で、支柱の間隔がそろって見え、ロープは支柱の間で真ん中が下がる
- **スロープの通り道:** `ramp-gap-oblique`・`ramp-gap-side`・`edge-s-down` で、ロープはスロープの両側で切れ、スロープの横と下端の前に観客もロープも無い。帯（台とロープの間）は、サブウーファーの外側からロープの内側まで空いて見える
- `center`: 円形の床の向こうの縁のすぐ外に、観客のペンライトの輪が見える。ロープと支柱は床の縁（y 1.8）に隠れて見えない
- `rig-view-arena-s`: カメラ (0, 1.6, −62) は今も観客の中にあり、手前のカードの顔が大きく写って、画素の粗さが目立つ。詰めたので、前の撮影より近くのカードが増えた
- `rope-posts-close`: 支柱（クロム、Metallic 1）は夜の暗い周りを映し、近くからは黒に近い紫に見える。ロープの赤ははっきり見える。材質は Spec の値のまま変えていない

### 確かめたこと（利用者の確認、round-arena）

利用者が 2026-12-03 に、完了条件の「`edge-*` の撮影で、手前にロープと支柱、その向こうに観客が写る」について、選択肢「満たしたとする（推奨）」を選んだ。

- 満たしたとする根拠は、宣言の `edge-n`・`edge-s` と同じ位置から狙いだけを下げた追跡外のカメラ `edge-n-down`・`edge-s-down` の画像と、`overhead` の画像（上の「反映と撮影（round-arena）」の撮影の所見）
- この子では、宣言の `edge-*` の狙いは変えない。宣言の `edge-*`・`corner-*` の画像にロープと支柱が写らないことは、上の撮影の所見のまま変わらない
- 利用者が答えたのは、この完了条件をこの根拠で満たしたとすることと、この子では狙いを変えないことだけ。後の子で宣言の `edge-*`・`corner-*` の狙いを下げるかは、決まっていない（下の「後の子に持ち越すこと（round-arena）」）

### 観客の動きの確かめ（round-arena）

観客の bundle を作り直した後も、観客の揺れとペンライトの色（[観客の動き（show-crowd）](#観客の動きshow-crowd)）が動くことを、実機で確かめた。台帳の裁定のとおり、`show-crowd-motion` と `show-preset` の `Value` だけを `resoloop component set` で一時的に書いた。Component の ID は observe の全文から取った。確かめの前の設定値は既定値（`show-preset` 0・`show-crowd-motion` true・`show-bpm` 120・`show-brightness` 1）で、宣言の diff は 0 件（変更なし 1861）だった。出力の名前（`B03` など）は、ワークスペースの作業ディレクトリの台帳の出力で、Git の追跡外。

揺れ（`resoloop inspect '$slot:crowd-cards' --depth 1` を 1 回読むと、16 個の観客の Slot の位置と回転が同じ時の値で返る）:

| `show-crowd-motion` | 2 回の inspect の間隔 | 16 個の Slot の値 |
|---|---|---|
| true（確かめの前。`B03`） | 約 16 秒 | 16 個とも 2 回で違う値。y は −0.0013〜−0.0587、x・z は 0。回転は Y 軸まわりだけで、角は最大 0.000435 rad。4 区画の同じ組は同じ値 |
| false（書いてから約 6 秒後から。`B05`） | 約 8 秒 | 16 個とも 2 回とも、位置 (0, 0, 0)・回転 [0, 0, 0, 1] |
| true に戻した後（約 6 秒後から。`B07`） | 約 7 秒 | 16 個とも 2 回で違う値。y は −0.0020〜−0.0580、角は最大 0.000433 rad。4 区画の同じ組は同じ値 |

- 動いている 4 回の inspect のどれでも、4 つの組の上下と左右の値は、[観客の動き（show-crowd）](#観客の動きshow-crowd)の「拍の位相と波」の式に、1 つの拍の数 b で合った（正規化した残差は 1.4e-5 以下で、b を探した刻みの大きさ）
- false の間、ペンライトの 4 つの材質の `TintColor` はどれも (3.4, 3.4, 3.2) で、プリセット 0 の色 × 4.0（波が止まった値）だった

ペンライトの色（`show-preset` を 1・2 にし、続けて observe で 4 つの材質の `TintColor` を読んだ。observe は 1 回に 6〜8 秒かかり、材質は設定値の後に読む。揺れあり）:

| プリセット | 組 0〜3 の `TintColor` を「表の色 × 4.0」で割った値 L |
|---|---|
| 0（確かめの前） | 0.917・0.906・0.692・0.540 |
| 0（`show-crowd-motion` を true に戻した後） | 0.265・0.204・0.289・0.587 |
| 1 | 0.248・0.496・0.624・0.916 |
| 2 | 0.700・0.203・0.603・0.994 |

- どのプリセットでも、4 組とも R・G・B から求めた 3 つの L が同じ（差は 1e-7 以下）で、L は 0.2〜1.0 の中だった。`TintColor` は、[観客の動き（show-crowd）](#観客の動きshow-crowd)の「ペンライトの色の表」の、そのプリセットの色 × 4.0 × L になった
- observe は値を 1 つずつ別の時に読むので、4 つの L を同じ時の値として比べる根拠にはしていない

撮影（`resoloop capture content/main.json --camera edge-n --output artifacts/round-arena-b-p<番号>-edge-n.jpg`。揺れあり。画像は Git の追跡外）。`edge-n` は北を向くので、画面の左右は主に区画 `n` の組 1（−22.5°〜0°）と組 2（0°〜22.5°）:

- プリセット 0: 左右とも白いペンライト。白い光の筋が観客の上に重なる
- プリセット 1: 左（組 1）が黄、右（組 2）が赤
- プリセット 2: 左が水色、右が紫
- 画面の左右の観客の帯（画像の y 380〜599）で、3 つの色のうち最も明るい値が 200 を超えた画素の平均の色は、プリセット 0 で左 (229, 212, 215)・右 (231, 212, 216)（光の筋の画素を含む）、1 で左 (235, 203, 118)・右 (221, 117, 125)、2 で左 (153, 218, 232)・右 (191, 143, 196)。組 1・組 2 の表の色の違いと同じ向きに変わった

設定値を戻した: `show-preset` を 0 に戻し（`show-crowd-motion` は true に戻した後のまま）、observe で 8 個の設定値がすべて既定値（`show-preset` 0・`show-brightness` 1・`show-screen-source` 0・`show-camera` 0・`show-url` 空の文字列・`show-mute` true・`show-crowd-motion` true・`show-bpm` 120）であること、ペンライトの色がプリセット 0 の色 × 4.0 × L であることを確かめた。その後の宣言の diff は 0 件（変更なし 1861）。撮影用の Slot（`ResoLoop_Test_Capture_*`）は、どの撮影でも capture が片付け、`Root` の下に残っていない

### プリセット 0 の光の筋と観客（round-arena）

[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「後の子に持ち越すこと（round-rig）」の確かめ。プリセット 0（客電）の光の筋の軸は、アリーナの床の中心から 38.65 m に当たる（round-rig の計算値）。観客を詰めた後は、この点が観客の中（最前列のカードの中心の行 r 28.5 m から 10 m ほど外の、r 38.5 m の行のあたり）になる。`Lighting.pg` は変えていない。

撮影（プリセット 0、揺れあり。追跡外の撮影用の文書 `artifacts/round-arena-b-cameras.json`。画像は `artifacts/round-arena-b-p0-tmp-<カメラ>.jpg`）:

| カメラ | 位置 → 狙い | 画角・大きさ |
|---|---|---|
| `overhead-600` | (0, 600, 0) → 原点 | 6.6°、1920 × 1080 |
| `beam-n-down` | (0, 10, 24) → (0, 0.5, 38.65)（北の縁の上から、光の筋の当たる所を見下ろす） | 60°、1920 × 1080 |
| `beam-n-high` | (0, 30, 72) → (0, 0, 36)（北のアリーナの外の上から、ステージの方を見下ろす） | 50°、1920 × 1080 |

- `overhead-600`: 32 本の白い光の筋が、リングから外へ放射状に伸びる。画像の中に先が収まる 18 本（東と西の側。北と南の側は画像の上下の端で切れる）について、明るい帯（輝度が 80 または 100 を超えた画素が、床の縁の外の 26 m から途切れずに続く所）の外の端を測ると、床の高さで中心から 40.03〜40.09 m だった（輝度 120 で測ると 37.28〜37.72 m。先の部分は暗い）。軸の当たる点（38.65 m）より外まで写るのは光の筋の先の太さ（円錐の先の半径 1.2 m）の分で、計算と食い違わない
- `beam-n-down`: 光の筋は、手前の最前列の上を越えて斜めに下り、画面の中ほどの観客の中で終わる
- `beam-n-high`: リングから外の下へ伸びる光の筋の先の丸い切り口が、最前列より外の観客の中に並ぶ
- 宣言の `edge-n`・`overhead`（`artifacts/round-arena-b-p0-edge-n.jpg`・`round-arena-b-p0-overhead.jpg`）でも、光の筋は観客の上に重なって写り、観客の輪の中で終わる
- 光の筋は加算の `UnlitMaterial` の円錐で、物を照らさない。光の筋が重なる所は明るく写るが、観客のカードが照らされるのではない。物を照らすのは実際のライト 6 灯（[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「実際のライト（round-rig）」）で、観客のカードの材質 `crowd-unlit` は `UnlitMaterial`
- 光の筋が観客の中に落ちる見え方でよいか（プリセット 0 の向きを変えるか）は、利用者に尋ねていない

### 資源（round-arena）

| 項目 | 値 |
|---|---|
| 観客とペンライト（`arena-crowd-v2`） | 三角形 76,984（カード 46,532・ペンライト 30,452）、頂点 153,968、mesh 32、draw sections 32、材質 5。v1 は三角形 67,232・頂点 134,464 |
| ロープと支柱（`rope-barrier-v1`） | 三角形 33,744（支柱 23,904 = 1 本 288、ロープ 9,840 = 82 本 × 10 区間 × 6 面 × 2）、頂点 30,994（支柱 24,680・ロープ 6,314）、mesh 2、draw sections 2、材質 2（`PBS_Metallic`）、テクスチャなし |
| 三角形の増分 | 観客 +9,752、ロープと支柱 +33,744、合わせて +43,496 |
| テクスチャ | 増えていない（観客は v1 と同じ `crowd-atlas`・`penlight-sprite` を使う） |
| Meshy | 使っていない。消費 0 |
| ファイル | どれも 50 MB 未満。いちばん大きいのは `rope-barrier-v1` の支柱の mesh（`mesh_RopeBarrierPosts_<8 桁>.mesh.json`）で 7,549,735 バイト（約 7.5 MB）。`arena-crowd-v2` でいちばん大きいのは 1,741,322 バイト（約 1.7 MB）。bundle の合計は `arena-crowd-v2` が 35 ファイルで約 46.6 MB、`rope-barrier-v1` が 5 ファイルで約 9.8 MB |

- `resoloop blender export` は、`arena-crowd-v2` に v1 と同じ目安の警告を 2 つ出す（三角形が 5 万を超える、draw sections が 16 を超える）。`rope-barrier-v1` の警告は 0

### 確かめていないこと（round-arena）

- **ロープと支柱を通り抜けられること:** 衝突判定を付けていないので、歩いて通り抜けられる見込み。宣言と bundle から読んだ結論で、実機では歩いて試していない
- **通り道を歩くこと:** 帯（r 25〜27 m）からロープの切れ目を通り、スロープの両側と下端の前へ歩いて出られるか。空いていることは数値と画像で確かめたが、歩いては試していない。round-stage で利用者が確かめた「南のスロープを上って、ステージの床に戻れる」は、ロープと支柱を置く前のこと
- **宣言の `edge-*`・`corner-*` でロープと支柱が写ること:** 今の狙いでは画面の下の外にあり、写らない（上の「反映と撮影（round-arena）」）。同じ位置から狙いを下げた追跡外のカメラでは写った。宣言のカメラの狙いを下げるかは決めていない（完了条件は、利用者がこの追跡外のカメラと `overhead` の画像で満たしたとした。上の「確かめたこと（利用者の確認、round-arena）」）
- **2 人以上での見え方:** 観客の揺れとペンライトの色は、1 人（このセッションのホスト）での値と撮影だけで確かめた
- **保存して開き直したとき:** 観客の新しい mesh とロープ・支柱の mesh の URL（今は `local://`）、開き直した後の宣言の diff が 0 件か
- **負荷:** カード 23,266 枚・ペンライト 15,226 本（1 より大きい色の加算のペンライト）と、三角形の増分 43,496 の描画の負荷は測っていない
- **近くからの見え方:** 観客の中を歩いたときや、ロープの近くに立ったときの、カードの重なりと画素の粗さ（`rig-view-arena-s` では粗さが目立つ）
- **アリーナの床の外:** 140 m 四方の外へ歩いたときに落ち続けること（round-stage の「落ちたときの扱い」）。この子では直しておらず、実機でも試していない（変わったこと: `finish`（#18）で外の床を足した。[アリーナの外の床（finish）](#アリーナの外の床finish)）

### 後の子に持ち越すこと（round-arena）

- **`speakers`（#32）:** ロープの円周・支柱の位置と間隔・帯・観客の最前列・空ける範囲は、上の「後の子が使う値（round-arena）」の表にある。アリーナの床にスピーカーを置くときや、サブウーファーを大きくする・増やすときは、支柱の台座（中心から 26.835〜27.165 m）・ロープ（26.964〜27.017 m）・空ける範囲に重ねない。今のサブウーファーは、上から見て支柱から 1.186 m、ロープから 1.311 m 離れる。ロープの外は、中心から 28.181 m より外に観客がいる（確かめたこと: `speakers` で、サブウーファー 24 台を帯に置き、支柱の台座の内側の縁まで 1.0816 m、ロープまで 1.2106 m（どちらも半径の向き）、空ける範囲から上から見て 0.3706 m、観客の最前列まで半径の向きに 2.4276 m 離した（計算値）。[スピーカー（speakers）](#スピーカーspeakers)）
- **`lighting-presets`（#33）:** プリセット 0 の光の筋は、観客を詰めた後は観客の中に落ちる（上の「プリセット 0 の光の筋と観客（round-arena）」）。プリセット 0 の向きを変えるときや、全体照明のプリセットを足すときは、観客の最前列（頂点の最小 28.181 m）と外側の縁（68.843 m）を使う（使ったこと・扱っていない: 全体照明は光の筋を明るさ 0 にし、今の実際のライトと同じ形の床のライトを足して作ったので、光の筋は観客に落ちない。床のライトが観客をどう照らすかは計算も撮影もしていない。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)）
- **`round-screens`（#31）:** ライブ映像のカメラ `cam-north`・`cam-east`・`cam-south`・`cam-west`（中心から 32.49 m、y 3.3）と、撮影用のカメラ `screens-view-stage-ne/sw`（中心から 33.94 m、y 3.4）は、詰めた後の観客の行（カードの中心が r 28.5〜68.5 m）の上の宙にある（直したこと: `round-screens` で、ライブ映像の 4 台を r 20.6 m・y 3.3、`screens-view-stage-ne/sw` を縁の r 24 m・y 3.4 へ動かし、どれも円形のステージの上に戻した。[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「カメラ（round-screens）」）
  - 縦の画角 30°、画面の横と縦の比 16:9（ライブ映像の `vision-live-texture` は 1920 × 1080）として、カメラから 12 m 以内の観客の頂点が視野に入るかを計算した。`cam-north` ではペンライトの頂点 6 個が画面の下の端に入る（いちばん高いもので画面の下から 4.5%、前方 4.2 m）。`cam-east` は 3 個（9.3%）、`cam-south` は 2 個（10.2%）、`cam-west` は 0。カードの本体は、どのカメラの視野にも入らない。上を向く `screens-view-stage-ne/sw` の視野には入らない。観客を詰める前（`arena-crowd-v1`）は、どのカメラも 0（確かめたこと: 動かした後の 4 台では、12 m 以内の観客の頂点は 4 台とも視野に入らない（計算値））
  - 詰めた後のライブ映像は撮っていない。カメラを中継カメラの新しい位置に合わせて直すときに、観客の行との位置の関係も確かめる（撮ったこと: `round-screens` で、動かした後の 5 台のライブ映像を撮った。横の 4 台は、ステージの向こうの看板を写す。映るものは「カメラ（round-screens）」）
- **`finish`:** 負荷（上の「確かめていないこと（round-arena）」）。観客とロープ・支柱で、三角形が 43,496 増えた
- **`show-sync`:** 2 人以上での見え方と、保存して開き直したとき（観客の新しい mesh とロープ・支柱を含む）（利用者の確認を待つ: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「利用者に確かめてほしいこと（show-sync）」）
- **直す子が決まっていないもの:**
  - `arena-ground` の衝突判定: round-stage からの持ち越しの「アリーナの床の衝突判定は 140 m 四方だけ」は、この子では直していない。Issue #30 が `arena-ground` の編集を禁止している。直し方の候補は、round-stage の「後の子に持ち越すこと（round-stage）」の `round-arena` の項目にある（変わったこと: 子キー `finish`（#18）で、`arena-ground` は変えずに、衝突判定だけの床 `arena-outer-floor`（1,400 m 四方、上面 y = 0）を足して直した。[アリーナの外の床（finish）](#アリーナの外の床finish)）
  - `rig-view-arena-s`: カメラ (0, 1.6, −62) は観客の中にあり、詰めた後は手前のカードがさらに近く写る。`content/main.json` はこの子の担当ファイルではないので、直していない
  - 宣言の `edge-*`・`corner-*` の狙い: 今の狙いではロープと支柱が写らない。同じ位置から狙いを (0, 0.5, ±32) へ下げた追跡外のカメラでは写ることを確かめた。狙いを下げるなら `content/main.json` の変更になる

## 円形のスクリーン（round-screens）

ビジョンを、正方形の箱の 4 面（1 面 11.2 × 6.3 m）から、会場の中心を囲む円に並べた、1 枚 44.8 × 25.2 m（16:9）の曲面のスクリーン 4 枚に作り直した（`blender/vision_frame.py`、bundle `vision-frame-v2`）。1 枚に内向き（ステージの側）と外向き（観客の側）の画像の面があり、画像の面は合わせて 8 面。8 面は 1 つの材質 `vision-material` を使い、同じ映像が 8 面に出る。宣言で変えたのは、`content/megastage/screens.json`（`include` の bundle の行、平面の画面の板 4 枚とその mesh・prototype の取り除き、ライブ映像のカメラ `cam-north`・`cam-east`・`cam-south`・`cam-west` の位置と回転）と、`content/main.json` の撮影用のカメラ（2 つを直し、3 つを足した）。`vision-frame-v1` は `git rm` で消した。材質と映すもの（`vision-live-texture`・`vision-video`・`vision-image`・`vision-pattern-texture`）、音の出口、`cam-top`、`flux/ScreenDrive.pg` は変えていない。Meshy は使っていない（消費 0）。角度 φ は北（+Z）から東（+X）へ測り、位置は (r sin φ, y, r cos φ)、回転は [x, y, z, w]。

### 後の子が使う値（round-screens）

子キー `drones`（#35）など、会場の上に物を置く・飛ばす子が使う。値は Blender のスクリプトの定数と、bundle の mesh から読んだ値（下の「数値の確かめ（round-screens）」）。

| 項目 | 値 |
|---|---|
| 枚数と形 | 曲面（円筒の一部）のスクリーン 4 枚。1 枚に内向きと外向きの画像の面があり、画像の面は合わせて 8 面 |
| 中心の方位 | φ_c = 0°（北）・90°（東）・180°（南）・270°（西） |
| 継ぎ目の方位 | φ = 45° + 90°k（北東・南東・南西・北西の 4 か所）（変わったこと: [上空のスクリーンの回転（screens-spin）](#上空のスクリーンの回転screens-spin)で、`vision` が回るようになった。継ぎ目と面の中心の方位は、ここの値に、時刻とともに増える角度 a(t)（1 周 300 秒、上から見て時計回り）を足した値になる） |
| 内向きの画像の面 | r 28.80 m。1 面の弧 44.80 m（角度 44.8 / 28.8 rad = 89.127°。φ_c ± 44.563°）。継ぎ目の幅は弧で 0.439 m |
| 外向きの画像の面 | r 29.40 m。1 面の弧 44.80 m（角度 44.8 / 29.4 rad = 87.308°。φ_c ± 43.654°）。継ぎ目の幅は弧で 1.382 m |
| 画像の高さ | y 27.50〜52.70（25.20 m）。内向きと外向きで同じ |
| 枠の外形（`drones` が避ける範囲） | r 28.70〜29.50 m（奥行き 0.80 m）、y 27.00〜53.20 の、360° つながったリング。枠と画像の面の頂点は、すべてこの中にある（変わったこと: [スクリーンの縁の虹色のリング（screens-rim）](#スクリーンの縁の虹色のリングscreens-rim)で、縁に虹色のリングを足した。枠・画像の面・リングを合わせた外形は r 28.68〜29.52 m・y 26.975〜53.20 で、ここの値より内と外に 0.02 m、下に 0.025 m 広い。下の「枠の無い所」の境も同じだけ変わる。その節の「後の子が使う値（screens-rim）」） |
| 枠の無い所 | 中心の側（r 28.70 より内側）と、y 53.20 より上、y 27.00 より下には、枠も画像の面も無い |

- 吊りのケーブルや支えは付けていない（v1 と同じく宙に浮く）。枠にも画像の面にも、衝突判定は無い（bundle の断片に Collider は無い）

### 画像の面と枠（round-screens）

`blender/vision_frame.py` が、collection `VisionFrame` に 2 つの object を作る。頂点は世界の座標で、原点は会場の中心。宣言では `position` [0, 0, 0]・`rotation` [0, 0, 0, 1] で置く（v1 と同じ）。

| object | 形 | 材質 |
|---|---|---|
| `VisionFrame`（枠） | r 28.70〜29.50、y 27.00〜53.20 の 360° のリング。内側のふち（r 28.70 の面）と外側のふち（r 29.50 の面）に、画像の上下の帯（0.50 m。y 27.00〜27.50・52.70〜53.20）と継ぎ目の縦の帯（内側 0.439 m・外側 1.382 m）がある。開口の奥行きは 0.10 m（内側はふち r 28.70 から画像の面 r 28.80 まで、外側は画像の面 r 29.40 からふち r 29.50 まで）。上下は y 53.20 と y 27.00 の円環でふさぐ。全周を 376 区間に分けた | `VisionFrame`（v1 と同じ値。Blender で base color (0.06, 0.06, 0.07)、metallic 0.5、roughness 0.45。実機では `PBS_Metallic` の AlbedoColor (0.2717, 0.2717, 0.2934)・Metallic 0.5・Smoothness 0.55） |
| `VisionScreen`（画像の面） | 内向きの 4 面（r 28.80）と外向きの 4 面（r 29.40）。1 面は方位で 90 区間に分けた曲面で、高さは y 27.50〜52.70 | 断片にするときに `vision-material` に差し替える（下の「宣言の構成（round-screens）」） |

- **開口の手前に枠の頂点を置かない:** 内向きの面の手前（r < 28.80）と外向きの面の手前（r > 29.40）の、開口の範囲（φ・y）の中に、枠の頂点は 0（開口の縁の上の頂点は除く。スクリプトと bundle の mesh で確かめた）
- **裏板:** v1 の裏板（材質 `VisionBack`）は使わない。スクリーンの裏にも画像の面があるため
- **曲面にした理由:** 平面の板で円形に並べると、6 枚では板の中心が半径 38.8 m 以上（観客の行の中ほどの上）になり、5 枚では五角形に見える。4 枚の曲面なら、半径約 28.5 m で円になる
- **半径を 28.80 m にした理由:** 4 枚の弧の合計 179.2 m が円周になる半径は 28.52 m。継ぎ目に枠を入れるため、少し大きくした。リングの外側の面（r 23.92 m）から 4.9 m 外で、観客の最前列（カードの頂点の最小 r 28.181 m）の上にある
- **外向きの面にも映す理由:** 8 面は 1 つの object・1 つの材質で、描く単位は 1 つ、三角形は 1,440。重い RenderTexture の描画は、カメラ 1 台のまま変わらない。外向きの面は、観客（アリーナ r 28.5〜69 m と下段スタンド）から見える。ただし、外向きの面が見えるのは、アリーナの後ろの方と下段スタンドから。アリーナの手前と中ほどからは、主に向こう側の内向きの面が、近い枠の下から見える（下の 2 つ。目の高さはアリーナの床から 1.6 m で、観客と会場の中心を通る面の上で計算した。計算値）
  - 近い外向きの面は、アリーナの手前と中ほどからはほぼ真上にある。r 35 から 78〜84°、r 40 から 68〜78° 見上げる。r 29.4 までは、枠の真下か外向きの面の内側になり、見えない。後ろの方の r 60 からは 40〜59° 見上げる
  - 向こう側の内向きの面は、近い枠とリングの下を通して、r 35 から 22〜39°、r 40 から 21〜37° 見上げる。線は向こう側のリングの上（y 25.2 以上）を通る。撮影の `screens-view-arena-ne`・`-sw` の「下の開口から、向こう側の内向きの面」と同じ見え方。r 60 からは 16〜30° 見上げ、r 約 57 より外からは、近いリングが面の上の方の一部の手前に来る（r 60 から y 約 49〜52、r 69 から y 約 44〜46。撮影では測っていない）

### 右の向きと UV（round-screens）

| 面 | 見る向き | 右の向き | u | 面の向き（表） |
|---|---|---|---|---|
| 内向き | 中心から外を向いて見る | φ が増える向き（北を向くと右は東） | u = (φ − (φ_c − θ_i/2)) / θ_i（左の端で 0、右の端で 1）。θ_i = 44.8 / 28.8 rad | 中心の側 |
| 外向き | 外から中心を向いて見る | φ が減る向き（北の外から南を向くと右は西） | u = ((φ_c + θ_o/2) − φ) / θ_o。θ_o = 44.8 / 29.4 rad | 外の側 |

- v = (y − 27.5) / 25.2（下で 0、上で 1）。内向きと外向きで同じ
- 根拠: `blender/panorama.py` の円筒（内向き、u は方位とともに増え、v は下で 0）は、撮影で左右が正しく写った。同じ書き出しの決まりを使った
- 三角形の巻き方向は、内向きの面は中心の側、外向きの面は外の側が表。`vision-material` は `Sidedness` Front で、表だけを描く。撮影で、8 面とも表が見えた
- `blender/vision_frame.py` は、面ごとに u の向き（内向きは φ とともに増え、外向きは減る）と u・v の範囲を確かめ、違えばエラーで止まる。実機で左右が反転しないことは、書き出しの UV の決まりによるので、撮影で確かめる

撮影で確かめた 8 面（画像は看板のテクスチャ。下の「反映と撮影（round-screens）」）。左右は「木更津メガステージ」「KISARAZU MEGA STAGE」が左から右へ読めるか、上下は日本語の行が上で英語の行が下か（面の上端の側に日本語があるか）で見た。面の左右は、カメラの右の向き（上 × 前）と面の中心の位置から決めた。

| 面 | 確かめた画像（`image-sign-...`） | 左右 | 上下 |
|---|---|---|---|
| 内向きの北 | `screens-view-center-n`（中央）・`screens-view-stage-sw`（左）・`screens-view-arena-sw`（下の開口から） | 左から右へ読める | 正しい |
| 内向きの東 | `screens-view-stage-sw`（右）・`screens-view-center-n`（右の一部）・`screens-view-arena-sw`（下の開口から） | 左から右へ読める | 正しい |
| 内向きの南 | `screens-view-stage-ne`（左）・`screens-view-arena-ne`（下の開口から） | 左から右へ読める | 正しい |
| 内向きの西 | `screens-view-stage-ne`（右）・`screens-view-center-n`（左の一部）・`screens-view-arena-ne`（下の開口から） | 左から右へ読める | 正しい |
| 外向きの北 | `screens-view-arena-ne`（右。面の左に「木更津メガ」「KISARAZU MEGA」） | 左から右へ読める | 正しい |
| 外向きの東 | `screens-view-arena-ne`（左。面の右に「ガステージ」「MEGA STAGE」） | 左から右へ読める | 正しい |
| 外向きの南 | `screens-view-arena-sw`（右） | 左から右へ読める | 正しい |
| 外向きの西 | `screens-view-arena-sw`（左） | 左から右へ読める | 正しい |

- ライブ映像（既定）でも、`screens-view-stage-ne`・`screens-view-arena-ne/sw` の画像で、映像の中の看板の文字が左から右へ読め、空と観客席が上・床が下だった
- 外向きの面は、外から見て 1 面が画像の全体（u 0〜1）を 87.3° に広げて映す。斜めから見ると、文字は面の曲がりに沿って細く写る

### 高さの決め方（round-screens）

ステージの中心から見上げたときに、リング（[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「リングと支柱」）が画像に重ならない高さにした。

- ステージの中心の目 (0, h, 0) から `truss-v2` の頂点を通る線が r 28.80 に届く高さの最大は、h 3.0 で y 26.929、3.4 で 26.830、3.6 で 26.781（高い目ほど低く届く）。いちばん高く届くのは、リングの内側の上の弦の上面の頂点（r 23.084、y 22.18）
- 画像の下端を y 27.50 にし、目の高さ 3.0〜3.6 で 0.571〜0.719 m の余裕を取った。ムービングライト（既定の向き）とラインアレイを通る線は、目の高さ 3.0 で y 25.741 と 25.685 まで。ステージの中心からは、リング・ムービングライト・ラインアレイが、画像の手前に写らない（計算値。下の「数値の確かめ（round-screens）」）（変わったこと: [スピーカー（speakers）](#スピーカーspeakers)の後のラインアレイを通る線は、目の高さ 3.0 で y 25.268 まで。隠れる画像の面積は 0（計算値））
- 縁（r 24 m）から向こう側の面を見るときは、線が向こう側のリングの上を通る。リングの内側の上の弦の上面を通る線が r 28.80 に届く高さは、目の高さ 3.0〜3.6 で y 24.44〜24.51 で、画像の下端より下（計算値）
- 縁から斜めの面を見るときは、リングの向こう側の部分が、画像の一部の手前に来る。リングは画像の円の内側にあり、斜めの線は目から離れた所でリングの円を横切る。横切る点が目に近いほど、その点でリングに重なる画像の高さが上がり、横切る点は見る向きで連続に変わるので、画像の高さを変えても無くせない。目安として、縁（r 24、目の高さ 3.4）から、リングの内側の上の弦（r 23.084、y 22.18）・中心線（r 23.5、y 21.8）・外側の下の弦（r 23.924、y 21.42）の 3 つの円で計算すると、リングが画像に重なるのは、自分の方位から約 45°〜90° 離れた方位の画像（中心の向こう側の、それより離れた方位の画像には重ならない）。撮影の画像で、隠れる範囲は測っていない
- 仰角（目の高さ 3.4、計算値）: ステージの中心から内向きの画像を見上げると 39.9°〜59.7°。縁から向こう側の面（水平の距離 52.8 m）は 24.5°〜43.0°
- 画面の解像度: RenderTexture（`vision-live-texture`）は 1920 × 1080 のまま。ステージの中心から 1 面（横 89.1°）を見ると、横に 1 度あたり約 21.5 画素（方位の幅 89.1° で 1920 を割った、少なめの見積もり。目の高さ 3.4 の中心からは面を 40〜60° 見上げるので、左右の端を見る向きの間の見かけの角度は、画像の下端で 65.1°、中ほどで 51.3°、上端で 41.5°。この角度で割ると、横は 1 度あたり約 29〜46 画素。1 行に沿って測った見かけの長さ（下端で 68.4°、上端で 45.0°。目は円の軸の上にあるので、1 行の中の画素は同じ大きさに見える）で割ると、約 28〜43 画素。縦は 19.8° に 1080 画素で、平均で約 55 画素。どれも計算値）。VR の表示（1 度あたり約 20〜25 画素）と同じ程度と見て、上げていない（見かけの角度で数えると、VR の表示の 1 度あたりの画素より多い）。上げると、各ユーザーの手元のカメラの描画の量が増える

### 宣言の構成（round-screens）

- **取り除いたもの（`screens.json`）:** prototype `vision-screen`、`vision-display` の下の Slot `vision-screen-n`・`-e`・`-s`・`-w`（とその MeshRenderer）、`vision-assets` の `vision-screen-mesh`（`QuadMesh`）。どれも Issue #31 の共有インターフェースの「変えない」の一覧（`screens`・`vision`・`vision-material`・`cam-*` の key）に入っておらず、参照は `screens.json` の中だけだった（`git grep` で確かめた）
- **bundle の行:** `include` を `bundles/vision-frame-v1/fragment.json` から `bundles/vision-frame-v2/fragment.json` にした。ビジョンの行（prototype `vision-frame`、key `vision`、名前 `Center hung vision`、`position` [0, 0, 0]、`rotation` [0, 0, 0, 1]）は変えていない。v2 の prototype の名前と `$with` の引数（`key`・`name`・`position`・`rotation`）は v1 と同じ
- **画像の面:** bundle の object `VisionScreen` が、`vision` の下の Slot `VisionScreen`（key `vision-object_VisionScreen_56ceba20`）になる。`StaticMesh`（`vision-mesh_VisionScreen_56ceba20`）と `MeshRenderer`（`vision-renderer_VisionScreen_56ceba20`）を持ち、`MeshRenderer` の `Materials` は `vision-material` の 1 つだけ。断片にするときに、`scripts/bundle_fragment.py` の `--material VisionScreen=vision-material` で、Blender の材質 `VisionScreen` を `screens.json` の `vision-material` に差し替えた（`VisionScreen` の材質の provider は断片に無い）。mesh の asset は `vision-frame-mesh_VisionScreen_56ceba20`
- **枠:** Slot `VisionFrame`（key `vision-object_VisionFrame_efa80967`）と、その `StaticMesh`・`MeshRenderer` の key は v1 と同じ。`MeshRenderer` の `Materials` は、v1 の 2 つ（`VisionFrame`・`VisionBack`）から `VisionFrame` の 1 つになった。材質は `vision-frame-providers` の下の `vision-frame-mat_material_VisionFrame_d6152624`（key と値は v1 と同じ）で、`VisionBack` の provider の Slot は無くなった。mesh の asset の key（`vision-frame-mesh_VisionFrame_efa80967`）は v1 と同じで、`source` のパスだけが `vision-frame-v2` に変わった
- **画像の面の形を Blender で作った理由:** `QuadMesh` は平面だけ。`CurvedPlaneMesh` は Reflection にあるが、`Curvature` の意味（角度か曲率か、弧か弦か、曲がる向き）を確かめる資料が無く、枠と cm の精度で合わせられない。映すもの・材質・カメラは `screens.json` に残した
- **変えないもの:** `vision-material`・`vision-texture-select`・`vision-live-texture`（`Size` 1920 × 1080）・`vision-image`・`vision-pattern-texture`・`vision-video`・`vision-audio` の key・型・値。`vision-video-slot` の位置 (0, 26.8, 0)（音の出口。会場の音響はこの子の対象外）。`cam-top`。`flux/ScreenDrive.pg` と、manifest（`flux/resoloop.flux.json`）の `screens` の行
- **`ScreenDrive` を変えない理由:** `ScreenDrive` が駆動するのは、材質（`vision-material.TintColor`）・選択（`vision-texture-select.Index`）・カメラの `Enabled`・URL・音量で、画面の板を参照しない。板の枚数と形が変わっても、直す所が無い。Issue #31 の `flux/Screens.pg`・manifest の `Screens` の行は、今の `flux/ScreenDrive.pg`（module `ScreenDrive`、manifest の行 `screens`）のこと（[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「ProtoFlux の事故と復旧」で名前を変えた）

### カメラ（round-screens）

ライブ映像の横の 4 台を、中継カメラの機材（`broadcast-camera-<n・e・s・w>`、r 21.5 m、φ = 15°・105°・195°・285°。[円形のステージ（round-stage）](#円形のステージround-stage)の「機材の置き直し」）から会場の中心の側へ 0.9 m の r 20.6 m、同じ φ、y 3.3（床から 1.5 m）に置き直した。狙いはステージの中心の (0, 3.3, 0)。`FieldOfView` 30 と `Enabled` の初期値は変えていない。

| key | φ | 位置 | 回転 |
|---|---|---|---|
| `cam-north` | 15° | (5.3317, 3.3, 19.8981) | [0, 0.99144486, 0, −0.13052619] |
| `cam-east` | 105° | (19.8981, 3.3, −5.3317) | [0, 0.60876143, 0, −0.79335334] |
| `cam-south` | 195° | (−5.3317, 3.3, −19.8981) | [0, −0.13052619, 0, −0.99144486] |
| `cam-west` | 285° | (−19.8981, 3.3, 5.3317) | [0, −0.79335334, 0, −0.60876143] |

- 回転は、Slot の +Z を中心へ向ける yaw ψ = φ + 180° で、[0, sin(ψ/2), 0, cos(ψ/2)]（小数 8 桁）。ψ を (−180°, 180°] に直さずに計算したので、4 つとも w < 0 になった。符号を変えた値（show-screens までの w ≥ 0 の書き方）と同じ回転で、apply の後の diff は 0 件だった
- 位置は小数 4 桁に丸めた（式の値との差 3.9e-5 m）。Slot の +Z と狙いへの向きの差は 1e-6 以内
- 機材のレンズは −Z の端にあり、カメラはレンズの約 0.2 m 先（自分の中継カメラの mesh の頂点まで 0.265 m）で、機材の中に入らない（show-screens と同じ間の取り方）
- 計算（縦の画角 30°、16:9。下の「数値の確かめ（round-screens）」）: 4 台とも、視野に枠と画像の面の頂点は無い（画面の中に画面が写り込まない）。2 m 以内の視野に機材の頂点は無く、12 m 以内の視野に観客の頂点は無い。カメラは観客の行の上の宙から、円形のステージの上に戻った
- 映るもの（撮影）: `cam-north`（`show-camera` 0）は、下が明るい床、上が南の観客席と光の筋で、看板「木更津メガステージ／KISARAZU MEGA STAGE」が写る。1（`cam-east`）は西の看板「N◎VA」と観客、2（`cam-south`）は北の看板と、手前に大きくホログラム投影機（8.5 m 先。show-screens の位置では約 20 m 先）、3（`cam-west`）は東の看板「N◎VA」、4（`cam-top`）は真上からの床とスポーンの円（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)で、スポーンの円は `cam-top` の範囲の外（z −19.5〜−14.5）へ動いた見込み（計算値）。撮り直していない）。どれも文字は反転していない
- **`cam-top`:** 変えていない。(0, 21.0, 0) から真下。中心の上には、トラスもスクリーンも無い（枠の下面の円環 y 27.00 は r 28.70〜29.50 にある）

撮影用のカメラ（`content/main.json` の `cameras`。ビジョンを撮る行だけを直し、足した。`width` 1280・`height` 720。`fieldOfView` は縦の画角とみなした値）:

| 名前 | 位置 | 狙い | `fieldOfView` | 写る面（撮影で確かめた） |
|---|---|---|---|---|
| `screens-view-stage-ne`（直した） | (16.971, 3.4, 16.971)（縁 r 24、φ 45°） | (−20.36, 39.0, −20.36) | 60 | 内向きの南（左）と西（右） |
| `screens-view-stage-sw`（直した） | (−16.971, 3.4, −16.971) | (20.36, 39.0, 20.36) | 60 | 内向きの北（左）と東（右） |
| `screens-view-center-n`（足した） | (0, 3.4, 0) | (0, 40.1, 28.8) | 90 | 内向きの北（中央）、西（左）・東（右）の一部（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)で、この位置はドラムセットの外接する箱の中になった。mesh の頂点まで 0.555 m（計算値）。ドラムセットが写り込むかは撮り直して確かめていない。計算値では、このカメラの視野（縦の画角 90°、16:9）にドラムセットの頂点が約 990 個入り、最も近い頂点まで 0.74 m なので、写り込む見込み） |
| `screens-view-arena-ne`（足した） | (42.43, 8.0, 42.43)（r 60、φ 45°、観客の上） | (0, 40.1, 0) | 60 | 外向きの東（左）と北（右）。下の開口から内向きの南・西 |
| `screens-view-arena-sw`（足した） | (−42.43, 8.0, −42.43) | (0, 40.1, 0) | 60 | 外向きの西（左）と南（右）。下の開口から内向きの北・東 |

- 計算（錐台の中で表を向く頂点の割合。遮りは考えない）でも同じ面を示した。写すものが外れていなかったので、狙いと画角は初めに決めた値のまま直していない
- `screens-view-arena-ne` と `-sw` の画像は、ほぼ同じ絵になる（会場が 180° の回転でほぼ同じ形のため。写る面は計算でも別）
- ほかのカメラの行は変えていない

### 作り直し方（round-screens）

studio worktree の root で、次の順に実行する（`blender/local/` は Git の追跡外）。書き出し先は新しいディレクトリでなければならない。書き出し直すときは、古い bundle を `gomi` で消してから行う。

1. `resoloop blender run blender/vision_frame.py --arg=--output --arg=blender/local/vision_frame.blend --json`
2. `resoloop blender export blender/local/vision_frame.blend --output content/megastage/bundles/vision-frame-v2 --name VisionFrame --parent KisarazuMegaStage --collection VisionFrame --json`
3. 断片にして、`report.json` の絶対パスを相対パスに直す（commit の前に必ず）: `uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/vision-frame-v2 --prefix vision-frame --prototype --material VisionScreen=vision-material --relative-report`（変わったこと: [上空のスクリーンの回転（screens-spin）](#上空のスクリーンの回転screens-spin)の後は、`vision` の回転を ProtoFlux が駆動するので、`--root-unmanaged rotation` も付ける。付けないと root の回転を宣言が管理する形に戻り、diff に毎回 `vision` の更新が出る見込み。その節の「断片の作り直し方（screens-spin）」）
4. `resoloop validate content/megastage/bundles/vision-frame-v2/model.apply.json --json` が `ok: true`。絶対パスの grep（「2D の層の試作」の「`report.json` の絶対パス」）と、50 MB を超えるファイルが無いことの確認

作り直すときの注意:

- **`--material VisionScreen=vision-material` を付け忘れない:** 付けないと、断片は Blender の材質 `VisionScreen`（灰色の仮の材質）の provider を持ち、画像の面は `vision-material` を使わないので、映像を映さない。`bundle_fragment.py` は、`--material` を渡さなければ差し替えないだけで、エラーを出さない（名前が材質 1 つに合わないときは、エラーで止まる）。スクリプトを読んだ結論で、付け忘れて試してはいない。断片にした後に、`fragment.json` の `VisionScreen` の `MeshRenderer` の `Materials` が `$component:vision-material` だけを指し、`VisionScreen` の材質の provider が無いことを確かめる
- **スクリプトが確かめること:** `blender/vision_frame.py` は、画像の面の半径・高さ・方位の範囲・弧（90 区間の弦の合計と 44.80 m の差が 0.01 m 以内）・u と v の範囲と向き・面の向き、枠の半径と高さの範囲、開口の手前の枠の頂点と面が 0 であることを確かめ、違えばエラーで止まる。比べる相手はスクリプトの定数（`R_FRAME_IN`・`R_SCREEN_IN`・`R_SCREEN_OUT`・`R_FRAME_OUT`・`Z_FRAME_MIN`・`Z_SCREEN_MIN`・`Z_SCREEN_MAX`・`Z_FRAME_MAX`・`SCREEN_ARC_M`・`SCREEN_SEGMENTS`・`SEAM_SEGMENTS`）で、トラス・照明・カメラとの間は見ない。定数を変えたときは、下の「数値の確かめ（round-screens）」を計算し直す（計算のスクリプトは Git に入れていない）
- **左右反転が写ったとき:** 8 面は 1 つの mesh と 1 つの材質を共有するので、宣言（`screens.json`）の Slot の回転では、面ごとに直せない。スクリプトの UV の向きを直して書き出し直す

### 数値の確かめ（round-screens）

bundle の mesh の頂点（Resonite の座標。`report.json` の `coordinateMapping`）を、宣言の位置で置いて計算した（計算のスクリプトは Git に入れていない）。置いた Slot の親（`rig`・`props`・`screens`・`vision-display`・`vision-cameras`）と、bundle の object の Slot は、どれも単位の変換。ムービングライトは round-rig と同じ形（Yoke・Head の位置、光の筋は `beam` の Slot の +Y）で置いた。

画像の面（`mesh_VisionScreen_56ceba20`）:

| 面 | 半径 | 角度 | 弧（半径 × 角度） | 90 区間の弦の合計 | 高さ | u の向き |
|---|---|---|---|---|---|---|
| 内向きの 4 面 | 28.800000 ± 1.1e-6 m | 89.12677° | 44.80000 m | 44.79944 m | y 27.50〜52.70（25.2000 m） | φ とともに増える |
| 外向きの 4 面 | 29.400000 ± 1.3e-6 m | 87.30785° | 44.80000 m | 44.79946 m | y 27.50〜52.70（25.2000 m） | φ とともに減る |

- 面ごとに頂点 182・三角形 180（合計で頂点 1,456・三角形 1,440）。どの面にも分けられない頂点は 0。UV と上の式の差の最大は u 3.8e-8、v 3.0e-8
- 枠（`mesh_VisionFrame_efa80967`）は頂点 10,550、r 28.700〜29.500、y 27.00〜53.20（枠と画像の面を合わせた外形も同じ）。開口の手前の枠の頂点は、内向き 0・外向き 0

重ならないこと（「外形まで」は、点から枠の外形（r 28.70〜29.50、y 27.00〜53.20 の中の詰まった円環）までの距離。枠と画像の面はこの外形の中にあるので、実際の距離はこの値以上）:

| 確かめたこと | 結果 |
|---|---|
| トラス（`truss-v2`。リングと支柱 4 本） | 頂点どうしの最小 6.787 m、外形まで 6.786 m。トラスの頂点の y の最大は 22.18 で、枠の下面 y 27.00 まで高さだけで 4.82 m |
| ムービングライト 32 台 | 外形まで 7.497 m（既定の向きと、プリセット 0〜5 の向き。プリセット 2・3 は m を 20° 刻み）。root から部品の頂点までは最大 1.064 m で、どの向きでも 6.563 m 以上 |
| ラインアレイ 4 台（`line-array-v1`） | 頂点どうし・外形まで 7.386 m（[スピーカー（speakers）](#スピーカーspeakers)の後の 8 台（`line-array-large-v1`）は、外形まで 7.3666 m（計算値）） |
| 実際のライト 6 灯（`rig.json` の位置。mesh は無い） | 外形まで 8.273 m |
| 光の筋（プリセット 0〜5、32 台すべて。プリセット 2・3 は m を 2° 刻みで 1 周、プリセット 1 は β = ±25°） | 外形との最小のすき間は、プリセット 0 で 8.12 m、1 で 8.40 m、2 で 8.19 m、3 で 8.36 m、4 で 8.32 m、5 で 8.41 m（どれもレンズの位置）。円錐はレンズから長さ 26.5 m、半径 0.09 m から 1.2 m（`beam-mesh`）で、軸を 0.05 m 刻みで取り、刻みの半分を余裕として引いた。プリセット 2 の円錐の上端は y 29.43 まで届くが、中心の近く（r の小さい所）にあり、枠には入らない |
| ステージの中心からの見通し | 目の高さ 3.0・3.4・3.6 で、トラスの頂点を通る線が r 28.80 に届く高さの最大は y 26.929・26.830・26.781（画像の下端 27.50 まで 0.571・0.670・0.719 m）。ムービングライト（既定の向き）は 25.741・25.647・25.600、ラインアレイは 25.685・25.584・25.533（speakers の後の 8 台は 25.268・25.184・25.142） |
| ライブ映像のカメラ 4 台（縦 30°・16:9） | 4 台とも、視野の中の枠・画像の面の頂点は 0（いちばん低い頂点でも視線から 25.32° 上。縦の半分の画角は 15°）。2 m 以内の視野の中の機材の頂点は 0（いちばん近いのは `cam-south` から `holo-projector` の 8.55 m）。12 m 以内の視野の中の観客の頂点は 0。自分の中継カメラの mesh まで 0.265 m |

### 反映と撮影（round-screens）

- `resoloop validate content/main.json` は `ok`（Slot 654・Component 982・参照 1011）、`./scripts/verify.sh </dev/null` は終了コード 0
- 反映の前に、`KisarazuMegaStage` の直下の子を hierarchy で確かめた（29）。名前はモジュールの名前（`Init`・`Lighting`・`ScreenDrive`・`Crowd`）と重ならない。v2 の bundle の provider の Slot の名前は `vision-frame-providers`（v1 と同じ）で、直下に新しい Slot は足されない
- 反映前の diff（`studio_worktree.py run` の `--mode diff`。削除も見るため `--prune --yes` を付けた）は、作成 5・更新 5・名前の変更 0・削除 6、変更なし 1844、警告なし。すべて `Root/KisarazuMegaStage` の下と asset で、`Root`・ユーザー・システムの Slot は出なかった
  - 作成: asset 2（新しい `vision-frame-mesh_VisionScreen_56ceba20` と、key が v1 と同じで `source` が `vision-frame-v2` に変わった `vision-frame-mesh_VisionFrame_efa80967`）、Slot 1（`Center hung vision/VisionScreen`）、Component 2（`VisionScreen` の `StaticMesh`・`MeshRenderer`）
  - 更新: Slot 4（`Live cameras` の `Camera N`・`E`・`S`・`W`。理由は「one or more managed transforms differ」）と、Component の作り直し 1（`VisionFrame` の `MeshRenderer`。`Materials` が 2 要素から 1 要素に減り、ResoniteLink はリストの要素を消せないので、apply は Component を作り直す）
  - 削除: Component 1（`Vision assets` の `vision-screen-mesh`）と Slot 5（`Vision display` の `Screen N`・`E`・`S`・`W` と、`vision-frame-providers` の下の `VisionBack` の材質の Slot。どれも中の Component 1 つを含む）
  - `vision-material` などの映すものの Component、`cam-*-camera`、`Screens`・`vision`・`vision-display`・`vision-cameras` の Slot の変更は無かった。作り直した `VisionFrame` の `MeshRenderer` を参照する宣言と Flux は無い
- apply（`--prune --yes`）は、asset 2 を取り込み、Slot 1 を作り、Slot 4 を更新し、Component 3（`VisionScreen` の 2 つと、作り直した `VisionFrame` の `MeshRenderer`）を作り、Component 1（`VisionFrame` の `StaticMesh` の URL。diff には出ず、apply が取り込んだ後に書き換えた。[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の `truss-v2` と同じ形）を更新し、Component 2・Slot 5 を消した。apply の後の diff は 0 件（変更なし 1854）
- inspect で、作った 3 つの Component の `Enabled` が true であることを確かめた。`VisionScreen` の `MeshRenderer` の `Materials` は 1 要素で、`vision-material` の Component（`UnlitMaterial`、`BlendMode` Opaque・`Sidedness` Front）を指す（ID が一致した）。`VisionFrame` の材質は v1 と同じ値。2 つの `MeshRenderer` の `ShadowCastMode` は On（型の既定。断片が書かない。v1 の画面の板は Off だった。下の「確かめていないこと（round-screens）」）
- 一時的な照明は置いていない（夜の環境光のまま。画面は Unlit で光る）
- 撮影は `resoloop capture content/main.json --camera <カメラ> --output artifacts/round-screens-<段階>-<カメラ>.jpg`（画像は Git の追跡外）。書き込みは、台帳の裁定のとおり `show-screen-source`・`show-camera`・`show-url`・`show-mute`・`show-preset` の `Value` の `resoloop component set` だけ（パネルの操作の代わり。Component の ID は observe の全文から取った）。外部の URL は使っていない（看板の `local://` の URL と、`.invalid` のドメインの URL だけ）。書いた後は 3〜15 秒おいてから observe・撮影した

| 設定 | 画像（`artifacts/round-screens-...`） | 見たこと・observe |
|---|---|---|
| 既定（ライブ映像、`cam-north`） | `default-<カメラ>`（`overhead`・`screens-view-center-n`・`-stage-ne`・`-stage-sw`・`-arena-ne`・`-arena-sw`） | `overhead`: ステージを囲む円に、内向きの面と継ぎ目 4 か所が並ぶ。`center-n`・`stage-*`: 見上げると 4 枚の曲面が切れ目なく円をなし、`cam-north` の映像が各面に映る（看板の文字は左から右へ読め、日本語が上）。`arena-*`: 外から、外向きの 2 面に同じ映像（上が観客と光の筋、下が床）。下の開口から、向こう側の内向きの面も見える |
| 画像（看板の `local://` の URL、`show-screen-source` 2） | `image-sign-<カメラ>`（5 つの `screens-view-*`） | 上の「右の向きと UV（round-screens）」の 8 面の表。observe で `Index` 2、カメラ 5 台 false、`TintColor` 白 |
| 模様（3） | `pattern-screens-view-stage-ne` | 白と灰色の柔らかい斑の模様（show-screens と同じ）。`TintColor` はプリセット 0 の色 × 波 |
| 画像、`.invalid` の URL・パスに日本語を含む `.invalid` の URL（2） | `image-invalid-...`・`image-invalid-ja-...` | 暗い市松の模様（ほぼ黒。画面の部分の平均の明るさ 7.3/255）。直前の模様は残らない。`TintColor` 白。日本語は `vision-image.URL` にそのまま入る |
| 動画、`.invalid` の URL・パスに日本語を含む `.invalid` の URL（1） | `video-invalid-...`・`video-invalid-ja-...`（約 30 秒後）・`video-invalid-ja-late-...`（約 70 秒後） | **8 面とも白一色**（平均の明るさ 185.9/255・211.0/255）。show-screens の撮影（暗い市松の模様）と違う。observe で `Index` 1、`vision-video.URL` にその URL、`vision-image.URL` は値なし、`TintColor` 白、`Playback` は play true・loop true・position 0。inspect で `vision-video` の `Enabled` は true、`VideoTitle`・`CurrentPlaybackEngine` は値なし（下の「確かめていないこと（round-screens）」） |
| 消音（`show-mute` false → true） | （observe だけ） | `vision-audio.Volume` が 1 → 0 |
| 読み込めない URL の後のライブ映像とカメラ（`show-screen-source` 0、`show-camera` 1〜4） | `live-camera-<n>-screens-view-center-n` | 上の「カメラ（round-screens）」の映るもの。番号ごとに映像が変わる。observe で、`Enabled` が true のカメラは毎回その番号の 1 台だけ |
| 読み込めない URL の後の照明（`show-preset` 1） | `preset-1-after-invalid-rig-view-stage` | 琥珀の光の筋が交差する。`stage-light-color` は (1.0, 0.55, 0.2) |
| 戻した後（既定値） | `final-screens-view-stage-sw` | `cam-north` のライブ映像 |

- 読み込めない画像・動画の URL（日本語を含むもの）を入れた後も、ライブ映像に戻り、カメラの切り替えと `show-preset` が効いた。グラフは止まらなかった
- 撮った後に、5 つの設定値を既定値（`show-screen-source` 0・`show-camera` 0・`show-url` 空の文字列・`show-mute` true・`show-preset` 0）に戻し、observe で受け口が初期の状態（`Index` 0、`cam-north` だけ true、URL 2 つは値なし、`Volume` 0、`TintColor` 白）であることを確かめた。戻した後の宣言の diff は 0 件（変更なし 1854）
- `vision-video` の `Playback` は、作業の前は play true・loop true で position が進んでいた。読み込めない動画の URL の後は position 0 のまま（play true・loop true）。[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)のとおり宣言では決められず、戻していない

### 資源（round-screens）

| 項目 | 値 |
|---|---|
| ビジョン（`vision-frame-v2`） | 三角形 8,928（`VisionFrame` 7,488・`VisionScreen` 1,440）、頂点 12,006（書き出し後）、mesh 2、draw sections 2、材質 2（書き出しのとき。断片では `VisionFrame` の材質 1 つと `vision-material`）、テクスチャなし、警告 0（`report.json`） |
| v1 との差 | v1 は枠 116 と画面の板 4 枚（`QuadMesh`、計 8）で、三角形 124。差は +8,804。描く単位（draw section）は、v1 の 6（枠 2・板 4）から 2 になった |
| テクスチャ | 増えていない。RenderTexture（`vision-live-texture`）は 1920 × 1080 のまま |
| Meshy | 使っていない。消費 0 |
| ファイル | どれも 50 MB 未満。`mesh_VisionFrame_efa80967.mesh.json` は 2,999,329 バイト（約 3.0 MB）、`mesh_VisionScreen_56ceba20.mesh.json` は 424,880 バイト |

### 確かめていないこと（round-screens）

- **実際の動画の URL での再生:** 外部の URL を使えないので、実際の動画は映していない。動画は、画像と同じ材質の同じテクスチャの差し替え（`vision-texture-select`）で映り、この子は板の形と UV だけを変えたので、向きは画像と同じになる見込み。子キー `show-sync`（#17）で確かめる（扱っていない: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)では、外部の URL を読み込ませないため扱っていない。同じ節の利用者の一覧の任意の動画の項目に、8 面の向きを入れた）
- **読み込めない動画の URL で白一色になる原因:** 2026-12-03 に、`.invalid` の動画の URL（ASCII と、パスに日本語を含むもの）で、8 面が白一色になった（上の「反映と撮影（round-screens）」）。[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の撮影では、同じ入力で暗い市松の模様だった。画像の読み込めない URL は、今も暗い市松の模様（ほぼ黒）
  - この子は、動画の provider・材質・`ScreenDrive` を変えていない。同じ材質の画像・模様・ライブ映像は、新しい面でも show-screens と同じに映るので、白は面の作り直しから来ていない見込み
  - show-screens の後に、利用者が実際の動画を読み込んでいる（「反映と撮影（show-screens の ProtoFlux）」の利用者の確認）。show-screens で「読み込めた動画から読み込めない URL に変えたときの見え方は、動画では見ていない」とした経路での観測になる。この経路と、Resonite の版の違いが見込みで、原因は調べていない
  - 白は `show-screen-source` を戻せば消える。ほかの操作は止まらない。読み込めない URL でスクリーンを黒か直前の表示にすることは、画像では満たし（ほぼ黒の暗い市松の模様）、動画では満たしていない（下の「後の子に持ち越すこと（round-screens）」の `show-sync`）（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)では扱っていない。黒にする修正は残る）
- **`ShadowCastMode`:** `VisionScreen` と `VisionFrame` の `MeshRenderer` は、型の既定の On（断片が書かない）。v1 の画面の板は Off だった。照明の Light は `ShadowType` None で、影を落とす光が無いので、見た目は変わらない見込み。見て確かめてはいない。直すには、bundle の断片の出力を変える
- **縁から斜めの面を見たときに、リングが隠す範囲:** 上の「高さの決め方（round-screens）」の目安の計算だけで、撮影では測っていない
- **光の筋とスクリーンの見え方:** 重ならないことは計算で確かめた（上の「数値の確かめ（round-screens）」）。撮影は、既定（プリセット 0）と、`rig-view-stage` のプリセット 1 だけ。プリセット 2 の光の筋（中心の上の空へ伸びる）が、ステージから見て画像の手前に重なって写るかは見ていない
- **近くからの見え方と解像度:** ステージの中心から、1920 × 1080 の映像が 1 度あたり約 21.5 画素に写る（計算値。方位の幅で割った少なめの見積もり。見かけの角度では左右 41〜65° で、横に 1 度あたり約 29〜46 画素（1 行に沿って測ると約 28〜43 画素）、縦に平均で約 55 画素。上の「高さの決め方（round-screens）」）。VR で見て粗いかは確かめていない
- **2 人以上での見え方:** 1 人（このセッションのホスト）での撮影だけ
- **保存して開き直したとき:** 新しい mesh の URL（今は `local://`）と、開き直した後の宣言の diff が 0 件か
- **負荷:** 三角形の増分 8,804 と、各ユーザーの手元の 1920 × 1080 の描画の負荷は測っていない

### 後の子に持ち越すこと（round-screens）

後の子が使う値は、上の「後の子が使う値（round-screens）」の表にある。

- **`drones`（#35）:** 会場の上を飛ばすときは、枠の外形（r 28.70〜29.50 m、y 27.00〜53.20 の 360° のリング）に入らない。スクリーンの円の内側（r 28.70 より内側）では、ステージから内向きの画像を見上げる線（ステージの中心の目の高さ 3.4 からは、仰角 39.9°〜59.7° の向き）にかかる所を飛ぶと、画像の手前に写る。アリーナ（r 35〜60 m、目の高さはアリーナの床から 1.6 m）の観客から向こう側の内向きの画像を見る線は、ステージの中心の上の y 約 16〜36 m を通るので（計算値。上の「画像の面と枠（round-screens）」の「外向きの面にも映す理由」）、この高さでステージの上を飛ぶと、観客の大半から見て画像の手前に写る。外側（r 29.50 より外）でも、観客から外向きの画像を見る線にかかる所を飛ぶと、画像の手前に写る。ライブ映像の横の 4 台（r 20.6 m・y 3.3 から中心を向く、縦の画角 30°）の視野に入ると、ライブ映像に写る。トラス・照明などの避けるものは、[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「後の子に持ち越すこと（round-rig）」の `drones` の項目（扱ったこと: [警備ドローン（drones）](#警備ドローンdrones)は枠の外形の外（中心から 38 m より外）を飛び、枠と画像の面の mesh から 13.9466 m 以上離れる（計算値）。観客から見て画像の手前に写ることは受け入れ、飛ぶ範囲を狭めていない。`rig-view-arena-s` の撮影で、台 10 が画面の手前に写った。ライブ映像の 4 台の視野に入るかは確かめていない。その節の「決めたこと（drones）」「確かめていないこと（drones）」）
- **`show-sync`（#17）:**
  - 実際の動画の URL での再生と、そのときの 8 面の左右・上下の向き（扱っていない: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)では、外部の URL を読み込ませないため扱っていない。同じ節の利用者の一覧の任意の動画の項目に、8 面の向きを入れた）
  - 読み込めない動画の URL で、8 面が白一色になる（上の「確かめていないこと（round-screens）」）。黒にする。直すには `ScreenDrive` の Flux の変更が要る。候補は、[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「ProtoFlux（show-screens）」の「黒にしたいと言われたときの候補」（動画は、`Playback` を `IPlayable` にした値の `PlaybackState`・`ClipLengthFloat`。読み込めていない動画は長さが 0 になる見込みなので、0 なら `TintColor` を黒にする）。実際の動画で、読み込めた動画が黒にならないことも確かめる（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)では扱っていない。この子は宣言と `flux/` を変えず、外部の URL も読み込ませないため。黒にする修正は残る）
  - 2 人以上での見え方と、保存して開き直したとき（新しい mesh を含む）（利用者の確認を待つ: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「利用者に確かめてほしいこと（show-sync）」）
- **`finish`:** 負荷（三角形の増分 8,804。描く単位は 6 から 2 に減った）。RenderTexture の解像度を上げるかは、撮影や実機で粗いと言われたときに決める（上げると、各ユーザーの手元のカメラの描画の量が増える）
- **`lighting-presets`（#33）:** 光の筋の向きを変えるときやプリセットを足すときは、枠の外形に入らないことを、上の「数値の確かめ（round-screens）」の光の筋と同じ数え方で確かめる（今はどのプリセットでも 8.12 m 以上離れる）（確かめたこと: lighting-presets の 6・7 の光の筋は明るさ 0 で見えず、向きはプリセット 5 と同じ既定の向きなので、上の数え方の結果に含まれる。足したライト 8 灯は mesh を持たず、灯の位置から枠の外形まで、床のライトは 8.27 m、マイクスポットは 8.86 m（計算値）。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)）。ライブ映像は照明の光の筋を映すので、照明の速さを変えるときは、その変化が 8 面に大きく映ることも考える（[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「ProtoFlux（show-screens）」の「明滅の回数」）
- **`speakers`（#32）:** ラインアレイを大きくする・増やすときは、枠の外形（y 27.00 より上、r 28.70〜29.50）に重ねない。今は外形まで 7.386 m 離れる（確かめたこと: `speakers` の 8 台は、枠の外形まで 7.3666 m。ステージの中心の目（y 3.0・3.4・3.6）から画像の面を見上げる線で、隠れる画像の面積は 0（計算値）。[スピーカー（speakers）](#スピーカーspeakers)）
- **直す子が決まっていないもの:**
  - `ShadowCastMode` On: 影を落とす光を足すときに、`VisionScreen`・`VisionFrame` の `MeshRenderer` を Off にする（bundle の断片の出力の変更）
  - 音の出口 `vision-video-slot` は (0, 26.8, 0) のまま。画像の面（y 27.50〜52.70）の円の中心の軸の上で、画像の下端より 0.7 m 下にある。会場の音響を決めるときに位置を見直す
  - `cam-south` の映像の手前に、ホログラム投影機（`holo-projector`、8.5 m 先）が大きく写る。見え方がよいかは利用者に尋ねていない（変わったこと: `finish`（#18）の利用者の確認 5 で、ライブ映像のカメラ「南」で、ホログラム投影機が大きく写りすぎていないとの答えだったので、カメラは変えていない。[仕上げの確認（finish）](#仕上げの確認finish)）

## スピーカー（speakers）

吊り下げ式のスピーカー（ラインアレイ）を 4 台から 8 台に、近距離用のスピーカー（サブウーファー）を 16 台から 24 台に増やし、どちらも Meshy で新しく作った大きいモデルに替えた。1 台の外形（bundle の mesh）は、吊り下げ式が 1.386 × 3.600 × 0.930 m（`line-array-v1`）から 2.005 × 7.000 × 1.648 m（`line-array-large-v1`）に、近距離用が 0.955 × 0.600 × 0.599 m（`subwoofer-v1`）から 2.027 × 1.320 × 0.687 m（`subwoofer-large-v1`）になった。吊り下げ式は、円形のトラスの外側の下の弦の真下に φ = 41.25° + 45°k で吊り、網を外へ向けた。近距離用は、ステージの台とロープの間のアリーナの床に、南のスロープの両側 10° を空けて等間隔に並べ、ウーファーを外へ向けた。

- **宣言で変えたもの:** `content/megastage/props.json`（`include` の bundle の 2 行を替え、`line-array-n/e/s/w`・`subwoofer-<辺>-<0〜3>` の 20 行を消し、`line-array-<0〜7>`・`subwoofer-<0〜23>` の 32 行を足した）と、`content/main.json` の `cameras`（3 つ足した）。`assets/meshy/models.json` に spec を 2 つ（`line-array-large`・`subwoofer-large`）足した。台帳 `assets/meshy/ledger.jsonl` は `scripts/meshy.py` が追記した
- **消したもの:** bundle `line-array-v1`・`subwoofer-v1`（`git rm`）。消したファイルは `main` の `b212150` までの履歴で辿れる。実機では、`Props` の下の旧 20 台と、provider の Slot `line-array-providers`・`subwoofer-providers` が消えた
- **変えていないもの:** `models.json` の既存の `line-array`・`subwoofer` の要素（bundle は消したので、ワールドでは使っていない）、`props.json` のほかの機材の行、`rig.json`・`stage.json`・`venue.json`・`screens.json`・`show.json`、`flux/`、既存のカメラ、`limits`
- スピーカーに衝突判定は付けていない（v1 の bundle にも無い）。音は出さない（会場の音響はこの子の対象外）
- Meshy の消費は 4 試行で 120 クレジット
- 角度 φ は北（+Z）から東（+X）へ測り、位置は (r sin φ, y, r cos φ)、回転は [x, y, z, w]

### 後の子が使う値（speakers）

子キー `drones`（#35）・`lighting-presets`（#33）など、スピーカーのまわりに物や光の筋を置く子が使う。値は bundle の mesh と宣言の値、下の「数値の確かめ（speakers）」から読んだ値。

| 項目 | 吊り下げ式 | 近距離用 |
|---|---|---|
| prototype（含める断片） | `line-array-large`（`bundles/line-array-large-v1/fragment.json`） | `subwoofer-large`（`bundles/subwoofer-large-v1/fragment.json`） |
| key・名前 | `line-array-<番号>`・`Line array <番号>`（番号 0〜7） | `subwoofer-<番号>`・`Subwoofer <番号>`（番号 0〜23） |
| 番号の付け方 | φ の小さい順（北から時計回り） | φ を 0°〜360° で数えた小さい順（北から時計回り） |
| 台数 | 8 | 24 |
| 1 台の外形 x × y × z（root の `rotation` が 0 のとき） | 2.005 × 7.000 × 1.648 m（x が前後、y が高さ、z が幅）。z の 1.648 m は上の吊り枠の幅で、箱の列の幅は約 1.315 m | 2.027 × 1.320 × 0.687 m（x が幅、y が高さ、z が奥行き） |
| 原点 | 底面の中心（x・z の範囲の中心が 0、一番低い点が y = 0） | 同じ |
| 正面（局所） | +X（網の面） | −Z（ウーファー 6 つの面）。+Z は平らな背板 |
| φ | 41.25° + 45°k（k = 0〜7） | 190° + j × 340° / 23（j = 0〜23、360° で割った余り。刻み 14.7826087°） |
| yaw | φ − 90°（網を外へ向ける） | φ + 180°（ウーファーを外へ向ける） |
| root の位置 | y 14.42。上端の吊り具の中心（局所 (0.628034, 7.0, 0.006134)）が、外側の下の弦の中心（中心から 23.855 m）の真下で y 21.42 に来る（8 台とも r 23.85496〜23.85498） | y 0。原点は中心から 25.393297 m（台の側の面が r 25.05） |
| 置いた後の範囲 | 中心から 22.227〜24.243 m、y 14.42〜21.42 | 中心から 25.050〜25.753 m、y 0〜1.32 |
| スロープのまわり | 空ける範囲とスロープに、上から見てかかる頂点・三角形は 0。いちばん近い `line-array-3` は、上から見て空ける範囲から 0.720 m で、高さは y 14.42〜21.42 | φ = 180° ± Δ0（Δ0 = 10.0°）には置かない。スロープをはさむ `subwoofer-11`（170°）と `subwoofer-12`（190°）の間は、上から見て 6.7264 m |
| provider の Slot（`KisarazuMegaStage` の直下） | `line-array-large-providers` | `subwoofer-large-providers` |
| mesh の Slot の名前 | `LineArrayLarge` | `SubwooferLarge` |

- 行の形: `$prototype` に prototype の名前を書き、`$with` に `key`・`name`・`position`・`rotation` を渡す（[後の子が使う名前と値](#後の子が使う名前と値)と同じ形）。台ごとの値は下の「配置（speakers）」の表と `props.json` にある
- 吊り下げ式の root は、吊り具の局所の位置の分だけ吊り具より内側にあり、中心から約 23.227 m、角度は吊り具より約 0.015° 大きい（`line-array-0` は 41.265°。宣言の位置から求めた計算値）。吊り具の角度は φ = 41.25° + 45°k
- 吊り下げ式の 14 箱の列は J の字に曲がり、下端は吊り具より最大約 1.6 m 後ろ（局所の −X）に寄る。網を外へ向けたので、下端はステージの中心の側へ寄る
- 吊り下げ式も近距離用も、衝突判定は無い

### モデル（speakers）

| id | 用途 | 採った試行 | 試行の数 | 消費（クレジット） | `target_polycount` | `size_m`（x, y, z） |
|---|---|---|---|---|---|---|
| `line-array-large` | 円形のトラスに吊る、背の高いラインアレイ（14 箱前後の J の字の列と上の吊り枠） | a1 | 1 | 30 | 10000 | [2.0, 7.0, 1.4] |
| `subwoofer-large` | ステージの台のまわりに並べるサブウーファーの組（1 台として扱う） | a3 | 3 | 90 | 6000（a1・a2 は 4000） | [2.0, 1.32, 0.69]（a1 は [2.4, 1.2, 0.9]、a2 は [2.0, 1.3, 0.76]） |
| 合計 | | | 4 | 120 | | |

- どちらも `ai_model` `meshy-7.1`、`texture_resolution` `2k`、`in_world` true。プロンプトは英語で、実在の名称を入れていない。全文は `assets/meshy/models.json` の要素にある（`line-array-large` は a1、`subwoofer-large` は a3 のプロンプト）。`subwoofer-large` の a1・a2 のプロンプトは、この子の branch の commit `6fd4bda`（a1）と `799e1ef`（a2）の `assets/meshy/models.json` にある
- 1 回の試行は preview 20 + refine 10 = 30 クレジット。4 試行とも preview と refine が `SUCCEEDED` になり、`fetch` は 4 試行とも終了コード 0 で終わった
- 照合: 生成のたびに `plan` と `balance` を読み、1 試行ごとに累計が 30 増えて `balance` が 30 減ったことを確かめた。累計（`plan`）は 420 から 540 になり、`balance` は 2,200 から 2,080 に 120 減った（4 試行の消費の合計と一致）。この子の上限は 920（着手時の累計 420 + 500）。親 #2 の目標 1,500 の内に収まる

**新しく作った理由:**

- v1 のモデルを `--size` で大きく取り込み直すと、ラインアレイは 8 箱のまま 1 箱が約 0.9 m の高さになり、横 1.6 m に対して箱が厚すぎて、大きな会場の吊りに見えない。サブウーファーは 2.1 倍にすると、ウーファーの縁の巻き方向が逆の面（67 本の辺。「ステージの機材（Meshy、`<id>-v1`）」の[見た目の所見](#見た目の所見)）も 2.1 倍に目立つ
- 三角形も減らせる。v1 のラインアレイは 1 台 19,522 で、8 台に増やすと 156,176 になる。新しい spec は 1 台 1 万前後を目標にした

**採る基準（Blender の描画で見る）:** 吊り下げ式は、縦に並ぶ箱の列・上の吊り枠・前面の網が分かり、崩れ（とげ状の凹凸、穴、浮いた欠片）が目立たない。近距離用は、箱の組とウーファーの円が分かり、底面が平らで床に置ける。どちらも、テクスチャに会社名・機種名に読める文字や印が無い（あれば塗って消す。`mixing-console` と同じ手順）。3 回の試行で採れる形にならなければ、v1 を `--size` で大きく取り込み直す決まりにしたが、使わなかった。

**試行と採った理由:**

- `line-array-large` a1: 採った。14 箱の列・吊り枠・吊り具（シャックル 2 つ）・前面の網が分かり、とげ状の凹凸・穴・浮いた欠片は見えない。溶接すると巻き方向が逆の辺は 0 で、符号付きの体積は正。前から後ろへ 5 mm 間隔で光線を当てると、抜けたのは下端の縁の 1 本だけだった
- `subwoofer-large` a1（2 × 2 に積んだ組）: 採らなかった。幅と高さがほぼ同じ形で、高さ 1.2 m で取り込むと幅は 1.188 m。幅 2 m には高さ 2.020 m が要り、ステージの床の上面（y 1.8）を超える（高さは床の上面より低くする決まり）
- `subwoofer-large` a2（プロンプトを 3 台 × 2 段の横長の組に直した）: 採らなかった。2.019 × 1.300 × 0.761 m で寸法は満たすが、ウーファーのコーンの中が平らな多角形の寄せ集めで、網の四隅にとげ状の欠片がある（崩れの基準）
- `subwoofer-large` a3（コーンを滑らかにする指定を足し、`target_polycount` を 6000 にした。3 回目で最後の試行）: 採った。コーンは丸く滑らかで、センターキャップもあり、とげ状の欠片は無い。溶接すると閉じた形（開いた辺・3 面以上の辺・巻き方向が逆の辺がすべて 0）。底面は平らで、床から 3〜9 mm（縁で約 1 cm）浮く。取り込みの寸法の警告は無い

**テクスチャの文字・印:** Meshy の元の 2048 × 2048 の base color を 512 px ごとに 2 倍に拡大して全体を見て、normal も全体を見た。会社名・機種名に読める文字は、2 つとも無い。どちらも塗っていない。

- `line-array-large`: 網の板の角に小さな印（四角い輪や「S」に似た曲線。元の画像で約 10 px、縮小後の 1024 で約 5 px）がある。描画では箱の角の小さな四角いバッジに見え、8 倍に拡大しても文字や名称とは読めない
- `subwoofer-large`（a3）: 右上の箱のウーファーの縁のゴムの輪の右上に、字のような形が 1 列に並ぶ崩れた模様（元の画像で約 100 × 5 px）がある。読めず、縮小したテクスチャで 1 m の近さから描いても見えなかった

**採った形の所見（Blender の描画。実機では見ていない）:**

- `line-array-large`: 上から 3 箱目の前面に、対角の線で明るさが変わる所がある（面の向きの描画では赤くならないので裏返りではない。原因は確かめていない）。頂点の normal が面と逆の角が 460（三角形 409 個・面積 0.59 m²、全体の 0.74%）あるが、描画では目立たない
- `subwoofer-large`: センターキャップは 8 角ほどの角ばった丸で、網の四隅の平らな所にしわ（細い折れ目）がある。背板（+Z。ステージの側を向く）には、テクスチャにウーファーの円の薄い模様がある。右の列の間（局所の x ≈ +0.34）に、前から後ろへ幅 2.2〜7.6 mm（中央値 2.6 mm）のすき間が全高で抜け、左の列の間にもとびとびに 0.2〜2.0 mm（最大 8.2 mm）のすき間がある。頂点の normal が面と逆の角が 468（三角形 392 個・面積 0.0372 m²、全体の 0.25%）あるが、描画では目立たない
- 描画は Git の追跡外の `artifacts/speakers-orient-line-array-large-*.png`・`speakers-orient-subwoofer-large-a3-*.png`（8 枚ずつ）。`-a3` の付かない `speakers-orient-subwoofer-large-*.png` は a2 の描画。描画・測定のスクリプト（`blender/local/speakers-*.py`）は Git に入れていない

### 作り直し方（speakers）

studio worktree の root で実行する。「ステージの機材（Meshy、`<id>-v1`）」の「作り方」の手順 1（縮小）と手順 3（取り込み・書き出し・validate・断片）と同じコードで、対象のディレクトリと行だけを替えた。Meshy の元のファイル（`assets/local/meshy/<id>/a<n>/` の 5 つ）、縮小した PNG（`assets/local/meshy/<id>/a<n>/1024/`）、`.blend`（`blender/local/<id>-v1.blend`）は Git の追跡外。

```bash
(
set -euo pipefail

# 1. テクスチャを 1024 × 1024 に縮小する
uv run --no-project --with pillow==12.3.0 python -I -c '
import sys
from pathlib import Path
from PIL import Image
for d in map(Path, sys.argv[1:]):
    (d / "1024").mkdir(exist_ok=True)
    for n in ("base_color", "metallic", "roughness", "normal"):
        Image.open(d / f"{n}.png").resize((1024, 1024), Image.Resampling.LANCZOS).save(d / "1024" / f"{n}.png")
' assets/local/meshy/line-array-large/a1 assets/local/meshy/subwoofer-large/a3

# 2. 取り込み・書き出し・validate・断片（列は id、採った試行、テクスチャのディレクトリ、size_m、名前）
while read -r id att tex size name; do
  resoloop blender run blender/meshy_import.py \
      --arg=--glb --arg=assets/local/meshy/$id/$att/model.glb \
      --arg=--textures --arg=assets/local/meshy/$id/$att/$tex \
      --arg=--size --arg=$size \
      --arg=--output --arg=blender/local/$id-v1.blend \
      --arg=--name --arg=$name --json
  resoloop blender export blender/local/$id-v1.blend \
      --output content/megastage/bundles/$id-v1 \
      --name $name --parent KisarazuMegaStage --pack-pbr --json
  resoloop validate content/megastage/bundles/$id-v1/model.apply.json --json
  uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/$id-v1 \
      --prefix $id --prototype --relative-report
done <<'EOF'
line-array-large a1 1024 2.0,7.0,1.4 LineArrayLarge
subwoofer-large a3 1024 2.0,1.32,0.69 SubwooferLarge
EOF
)
```

- この子では、`line-array-large` の行と `subwoofer-large` の行を別々の回に実行した（`subwoofer-large` の bundle は a1・a2・a3 の順に 3 回書き出し、最後が上の行）。2 つの行をまとめて実行して確かめてはいない
- 書き出し直すときは、ブロックの前に、書き出し直す bundle を `git rm -r -q content/megastage/bundles/<id>-v1`（`-f` は付けない）で消し、`blender/local/<id>-v1.blend` を `gomi` で消してから、その機材の行だけで実行する（`subwoofer-large-v1` を書き出し直した 2 回とも、この順で行った）。ファイル名は mesh と材質の名前から決まり、試行を替えても変わらなかった。`fragment.json` と `model.apply.json` もバイト単位で同じで、prototype の名前・asset の key・provider の Slot は変わらなかった
- 取り込みの警告: `line-array-large` は、z が 1.64822 m で目標の 1.4 m より 17.7% 大きいという警告が出て、そのまま受け入れた（高さから全体の倍率 3.680955 を決めたため。z は上の吊り枠の幅）。`subwoofer-large` の a3 は警告なし（実寸 2.02673 × 1.32 × 0.68659 m、倍率 1.064328）
- 色空間（base color は sRGB、metallic・roughness・normal は Non-Color）は、取り込みの summary と、開き直した .blend の両方で確かめた。書き出しの `report.json` の `warnings` は 2 つとも空。`resoloop validate` は 2 つとも `ok: true`（slots 7・components 6・references 9）
- 絶対パスの grep（「2D の層の試作」の「`report.json` の絶対パス」）は、2 つの bundle の JSON のどれにも一致しなかった。50 MB を超えるファイルは無い
- prototype の名前と asset の prefix は id と同じ（`--prefix <id> --prototype`）。provider の Slot は `<id>-providers`

### 配置（speakers）

位置は (r sin φ, y, r cos φ)、回転は Y 軸まわりの yaw で [0, sin(yaw/2), 0, cos(yaw/2)]（w ≥ 0 にそろえた）。yaw > 0 は +Z を +X の側へ回す（[機材の置き直し](#機材の置き直し)と同じ向き）ので、局所の +X の面は yaw + 90°、−Z の面は yaw + 180° の向きを指す。位置は小数 4 桁、回転は 8 桁に丸めた。値は `props.json` の行にあり、宣言から読み戻した値は下の表と同じ。

**吊り下げ式（`line-array-large`）:**

| key | φ（°） | 位置 | 回転 | 網と外向きの内積 |
|---|---|---|---|---|
| `line-array-0` | 41.25 | (15.3192, 14.42, 17.4589) | [0, −0.41270703, 0, 0.91086382] | 0.999999962 |
| `line-array-1` | 86.25 | (23.1776, 14.42, 1.513) | [0, −0.03271908, 0, 0.99946459] | 0.999999965 |
| `line-array-2` | 131.25 | (17.4589, 14.42, −15.3192) | [0, 0.35225005, 0, 0.93590593] | 0.999999967 |
| `line-array-3` | 176.25 | (1.513, 14.42, −23.1776) | [0, 0.6835923, 0, 0.72986407] | 0.999999959 |
| `line-array-4` | 221.25 | (−15.3192, 14.42, −17.4589) | [0, 0.91086382, 0, 0.41270703] | 0.999999951 |
| `line-array-5` | 266.25 | (−23.1776, 14.42, −1.513) | [0, 0.99946459, 0, 0.03271908] | 0.999999975 |
| `line-array-6` | 311.25 | (−17.4589, 14.42, 15.3192) | [0, −0.93590593, 0, 0.35225005] | 0.999999978 |
| `line-array-7` | 356.25 | (−1.513, 14.42, 23.1776) | [0, −0.72986407, 0, 0.6835923] | 0.999999958 |

- **向きの決め方:** yaw = φ − 90° で、網の面（局所の +X）を半径の外向きにした（正方形のときからの「網の面が外向き」と同じ決まり）。向けた後の網の面の向きと半径の外向きの内積は、上の表の右の列（8 台とも 0.99999995 以上）。回転は yaw だけ
- **吊り方:** 上端の吊り具の中心（y が最大から 0.05 m 以内の頂点の範囲の中心。局所 (0.628034, 7.0, 0.006134)）が、外側の下の弦の中心（中心から 23.855 m）の真下で、下の弦の下面（y 21.42）に来るように root を置いた。root の y は 14.42（= 21.42 − 7.0）。8 台とも、吊り具の中心は r 23.85496〜23.85498・y 21.42
- **φ の候補:**
  - ムービングライト（φ = 1.875° + 11.25° i）の隣り合う 2 台のちょうど中間（φ = 7.5° + 11.25° i）で 45° 間隔に並べる方法は 4 通り（起点 7.5°・18.75°・30°・41.25°）。7.5° は実際のライト（37.5° + 60°k）に、30°（v1 の 75° + 90°k を含む）は支柱（30° + 90°k）に重なる。残る 2 つを候補にした。候補 A は φ = 41.25° + 45°k、候補 B は φ = 18.75° + 45°k で、どちらも支柱から 11.25°、実際のライトから 3.75° 以上離れる
  - 中間でない起点（0° など）なら実際のライトから 7.5° 離せるが、ムービングライトから 1.875°（r 23.5 m の弧で 0.77 m）しか離れないので、候補にしなかった
  - 決まり: 下の「数値の確かめ（speakers）」の条件をすべて満たす方を採り、両方が満たすなら A（南の `rig-view-arena-s` の正面の φ = 176.25° に 1 台来る）
- **選んだ結果:** A・B とも条件をすべて満たしたので、決まりのとおり A を採った。差は小さく、違いが出たのは次の 3 つ
  - 支柱まで: A 3.4086 m・B 3.3969 m
  - 実際のライトまで: A 0.9373 m・B 0.9308 m
  - 上から見た空ける範囲（x = −3〜+3、z = −36.25〜−24.95）まで: A 0.720 m・B 4.384 m
- **A の `line-array-3`:** φ 176.25° で南のスロープのほぼ真上にあり、上から見て空ける範囲から 0.720 m。高さは y 14.42〜21.42 で、空ける範囲とスロープに上から見てかかる頂点・三角形は 0（条件を満たす）。下を通るスロープはふさがない（撮影でも確かめた。下の「反映と撮影（speakers）」の `speakers-view-ramp`）。上から見た空ける範囲との間を広く取るなら、B の方が余裕がある（4.384 m）。司令塔の裁定で A のままにした。B の位置と数値は、ワークスペースの作業ディレクトリの出力（`B1-numeric-check-candidates.json`。Git の追跡外）にある

**近距離用（`subwoofer-large`）:**

| key | φ（°） | 位置 | 回転 |
|---|---|---|---|
| `subwoofer-0` | 7.3913 | (3.2667, 0, 25.1823) | [0, −0.99792051, 0, 0.06445658] |
| `subwoofer-1` | 22.1739 | (9.5839, 0, 23.5153) | [0, −0.98133647, 0, 0.19229857] |
| `subwoofer-2` | 36.9565 | (15.2667, 0, 20.2916) | [0, −0.94844398, 0, 0.31694482] |
| `subwoofer-3` | 51.7391 | (19.9388, 0, 15.7246) | [0, −0.89978968, 0, 0.43632389] |
| `subwoofer-4` | 66.5217 | (23.291, 0, 10.1167) | [0, −0.83618212, 0, 0.54845187] |
| `subwoofer-5` | 81.3043 | (25.1014, 0, 3.8391) | [0, −0.75867839, 0, 0.65146534] |
| `subwoofer-6` | 96.0870 | (25.2501, 0, −2.6926) | [0, −0.66856649, 0, 0.74365237] |
| `subwoofer-7` | 110.8696 | (23.7273, 0, −9.0462) | [0, −0.56734394, 0, 0.82348094] |
| `subwoofer-8` | 125.6522 | (20.6338, 0, −14.8008) | [0, −0.45669293, 0, 0.8896244] |
| `subwoofer-9` | 140.4348 | (16.1744, 0, −19.5757) | [0, −0.33845231, 0, 0.94098354] |
| `subwoofer-10` | 155.2174 | (10.6443, 0, −23.0547) | [0, −0.2145871, 0, 0.97670486] |
| `subwoofer-11` | 170.0000 | (4.4095, 0, −25.0075) | [0, −0.08715574, 0, 0.9961947] |
| `subwoofer-12` | 190.0000 | (−4.4095, 0, −25.0075) | [0, 0.08715574, 0, 0.9961947] |
| `subwoofer-13` | 204.7826 | (−10.6443, 0, −23.0547) | [0, 0.2145871, 0, 0.97670486] |
| `subwoofer-14` | 219.5652 | (−16.1744, 0, −19.5757) | [0, 0.33845231, 0, 0.94098354] |
| `subwoofer-15` | 234.3478 | (−20.6338, 0, −14.8008) | [0, 0.45669293, 0, 0.8896244] |
| `subwoofer-16` | 249.1304 | (−23.7273, 0, −9.0462) | [0, 0.56734394, 0, 0.82348094] |
| `subwoofer-17` | 263.9130 | (−25.2501, 0, −2.6926) | [0, 0.66856649, 0, 0.74365237] |
| `subwoofer-18` | 278.6957 | (−25.1014, 0, 3.8391) | [0, 0.75867839, 0, 0.65146534] |
| `subwoofer-19` | 293.4783 | (−23.291, 0, 10.1167) | [0, 0.83618212, 0, 0.54845187] |
| `subwoofer-20` | 308.2609 | (−19.9388, 0, 15.7246) | [0, 0.89978968, 0, 0.43632389] |
| `subwoofer-21` | 323.0435 | (−15.2667, 0, 20.2916) | [0, 0.94844398, 0, 0.31694482] |
| `subwoofer-22` | 337.8261 | (−9.5839, 0, 23.5153) | [0, 0.98133647, 0, 0.19229857] |
| `subwoofer-23` | 352.6087 | (−3.2667, 0, 25.1823) | [0, 0.99792051, 0, 0.06445658] |

- **半径と高さ:** 台の側の面（背面、局所の +Z）を中心から 25.05 m にした（台の側面 r 25.0 との間は 5 cm で、[円形のステージ（round-stage）](#円形のステージround-stage)の 16 台と同じ間）。原点から背面までは 0.3432971 m なので、原点は r 25.393297 m。y は 0（一番低い点が y = 0）で、高さ 1.32 m はステージの床の上面（y 1.8）より低い
- **向きの決め方:** yaw = φ + 180° で、正面（ウーファー、局所の −Z）を半径の外向きにした（round-stage の 16 台と同じ「前面が外へ」）。正面と半径の外向きの内積は、24 台の最小で 0.99999999
- **Δ0（スロープの両側の空き）:** φ = 180° ± Δ0 には置かず、残りの 360° − 2Δ0 の弧に、両端を含めて 24 台を等間隔に並べた（φ_j = 180° + Δ0 + j × (360° − 2Δ0) / 23、j = 0〜23）。Δ0 は、上から見た形が空ける範囲（x = −3〜+3、z = −36.25〜−24.95。[円形のステージ（round-stage）](#円形のステージround-stage)の「後の子が使う場所」）から 0.3 m 以上離れる最小の角度を bundle の mesh から求め、0.5° 単位に切り上げた
  - 最小の角度は 9.838917°（このときの距離 0.3000 m）。切り上げて Δ0 = 10.0°（距離 0.37063 m）
  - 10°〜180° を 0.01° 刻みで調べ、それより大きい角度でもすべて 0.3 m 以上だった
- **番号:** 刻みは (360° − 20°) / 23 = 14.7826087°。φ_j = 190° + j × 14.7826087° を 0°〜360° に直し、φ の小さい順に番号を振った（`subwoofer-12` が j = 0 の 190°、`subwoofer-11` が j = 23 の 170°）

### 数値の確かめ（speakers）

bundle の mesh の頂点と三角形を、丸めた宣言の値（`props.json` から読み戻した 32 行）で置いて計算した（計算のスクリプトは Git に入れていない）。ムービングライトは 32 台の `movinghead-v2`（Base・Yoke・Head）を、今の宣言の向きと、プリセット 0〜5 の向き（2 と 3 は 2° ごとに 1 周。1 台あたり宣言の向きを含めて 365 の向き）で置いた。光の筋は `beam-mesh` の円錐（`Height` 26.5、`RadiusBase` 0.09、`RadiusTop` 1.2）。距離は 3 次元の距離で、「上から見て」「半径の向き」と書いたものだけが (x, z) の距離。どれも計算値。

吊り下げ式（すべての条件を満たした）:

| 確かめたこと（条件） | 最小の値 | 組 |
|---|---|---|
| ムービングライトから 0.3 m 以上（宣言の向き） | 1.1753 m（三角形どうしの距離） | `line-array-5` と `movinghead-24` の Yoke |
| ムービングライトから 0.3 m 以上（プリセット 0〜5） | 1.1644 m（プリセット 1・3） | `line-array-3` と `movinghead-16` の Yoke |
| ムービングライト（どの向きでも成り立つ下限） | 頂点で 1.0143 m。面を 5 cm 以内の点で埋めた下限は 0.9636 m | `line-array-5` と `movinghead-24` の Head |
| 光の筋に入らない（円錐の面から 0.1 m 以上。プリセット 0〜5） | 0.6143 m（プリセット 3。0.05 m ごとの点から詰めた値） | `line-array-5` と `movinghead-23` の光の筋 |
| 光の筋（プリセット 3 以外） | 1.001〜1.012 m | — |
| スクリーンの枠の外形（r 28.70〜29.50、y 27.00〜53.20）に入らない | 外形まで 7.3666 m | — |
| ステージの中心の目から画像の面を見上げる線（記録だけ。条件にしていない） | 目の高さ 3.0・3.4・3.6 m から見て、吊り下げ式を通る線が r 28.8 に届く高さの最大は y 25.268・25.184・25.142。画像の下端 27.50 まで 2.23〜2.36 m の余裕があり、隠れる画像の面積は 0 | — |
| 支柱から 0.5 m 以上 | 3.4086 m（面を埋めた下限は 3.3035 m） | `line-array-6` |
| トラスの下面より 2 cm を超えて上に入らない | いちばん高い点は y 21.42。各台で 3 頂点がトラスの下面に接し、吊り具の上端とトラスの距離は 1.2〜7.8 cm | 8 台とも |
| 実際のライト 6 灯から 0.3 m 以上で、灯の位置が mesh の中に無い | 0.9373 m。どの灯も mesh の中に無い | `line-array-0` と `stage-light-1`、`line-array-4` と `stage-light-4` |
| 空ける範囲・スロープに、上から見てかかる頂点・三角形が無い | 頂点 0・三角形 0。上から見た空ける範囲までの距離は 0.7204 m | `line-array-3` |
| 観客の最前列（頂点の最小 r 28.181 m） | 半径の向きに 3.9383 m | — |
| ほかの機材（上から見た距離。高さは違う） | 0.6763 m | `line-array-5` と `spark-machine-w-0` |

近距離用（すべての条件を満たした）:

| 確かめたこと（条件） | 最小の値 | 組 |
|---|---|---|
| ステージの台の側面（r 25.0）に食い込まない | 上から見た形の内側の最小の r は 25.05022。食い込みなし | `subwoofer-8` |
| 支柱の台座の内側の縁（r 26.835）から 0.3 m 以上 | 半径の向きに 1.0816 m（外側の最大の r は 25.7534） | `subwoofer-2` |
| ロープ（r 26.964）から 0.3 m 以上 | 半径の向きに 1.2106 m。上から見たロープと支柱の mesh（`rope-barrier-v1`）までは、頂点どうしで 1.0950 m（`subwoofer-5`） | — |
| 空ける範囲から 0.3 m 以上 | 上から見て 0.3706 m | `subwoofer-12` |
| スロープの板 | 上から見て 1.8655 m。空ける範囲とスロープに、上から見てかかる頂点・三角形は 0 | `subwoofer-12` |
| 隣どうし 0.3 m 以上 | 上から見て 4.4575 m（いちばん広いのは、スロープをはさむ `subwoofer-11` と `subwoofer-12` の間の 6.7264 m） | `subwoofer-7` と `subwoofer-8` |
| 一番低い点が y = 0 | y 0.0。いちばん高い点は y 1.32（ステージの床の上面 1.8 より低い） | — |
| 観客の最前列（頂点の最小 r 28.181 m） | 半径の向きに 2.4276 m | — |
| ほかの機材（上から見た距離。41 台と比べた） | 0.5662 m | `subwoofer-22` と `co2-jet-n-0` |

- **帯の通り道:** 近距離用の外側の面（最大 r 25.7534）から支柱の台座の内側の縁（r 26.835）までの 1.0816 m が全周に残り、隣り合う台の間は上から見て 4.4575 m 以上ある。歩いて通れるかは試していない
- **どの向きでも成り立つ下限:** ムービングライトは、宣言の向きとプリセット 0〜5 の向きのほかに、Yoke と Head が回れる範囲のどの向きでも成り立つ下限（0.9636 m）も求めた。どちらも 0.3 m 以上
- **支柱の距離の求め方:** 近いもの（2 m 以内）は三角形どうしの距離、遠いものは頂点どうしの距離で求め、面を埋めた下限（3.30 m）でも確かめた
- 計算の結果は、ワークスペースの作業ディレクトリの出力（`B1-numeric-check.json`。Git の追跡外）にある。そこの吊り下げ式の `basic.phi` は root の位置の角度（41.265° など）で、吊り具の角度は `hanger_phi`（41.25° など）

### カメラ（speakers）

`content/main.json` の `cameras` に 3 つ足した。3 つとも `fieldOfView` 60、`width` 1280・`height` 720。

| 名前 | 位置 | 狙い | 撮るもの | 最も近い mesh まで |
|---|---|---|---|---|
| `speakers-view-line-array` | (−6.5986, 5.0, −37.4227)（r 38、φ 190°。南の外） | (1.5501, 17.9, −23.6493)（`line-array-3`） | 吊り下げ式 1 台（`line-array-3`）を、外の斜め下から見上げる（見上げる角 38.87°。計算値） | 2.917 m（観客のペンライト） |
| `speakers-view-subwoofers` | (25.9355, 1.6, 9.4398)（r 27.6、φ 70°。ロープのすぐ外で、観客との間） | (23.7273, 0.7, −9.0462)（`subwoofer-7`） | 近距離用の並びを、アリーナの目の高さ（床から 1.6 m）から南へ見る | 0.800 m（観客のカード `crowd-e-0`） |
| `speakers-view-ramp` | (0, 9.0, −44.0) | (0, 0.5, −27.0) | 南の上から、スロープとそのまわりが空いていることを見下ろす（見下ろす角 26.57°。計算値） | 6.787 m（観客のペンライト） |

- 3 つとも、どの mesh の中にも無い。外接する箱（AABB）の中にある mesh（4 つ・2 つ・6 つ）も、光線の交差の回数 0 で外にあると確かめた。ステージの円柱・地面の箱・スロープの板の中にも無い（計算値）
- `overhead`・`rig-view-arena-s`・`rig-view-stage` など、既存のカメラは変えていない

### 反映と撮影（speakers）

- `resoloop validate content/main.json --json` は `ok`（Slot 678・Component 1018・参照 1047。`limits.expandedNodes` は 20000 のままで足りた）、`./scripts/verify.sh </dev/null` は終了コード 0
- 反映前の diff（`studio_worktree.py run` の `--mode diff`。削除も見るため `--prune --yes` を付けた）は、変更 242 件、警告 0。すべて `Root/KisarazuMegaStage/` の下か asset で、ほかの機材・`Props` 自身・ほかの子の Slot への変更は無かった
  - 作成 220: asset 8（新しい bundle 2 つの mesh 2・テクスチャ 6）、Slot 76（32 台 × 2 = 64 と、`line-array-large-providers`・`subwoofer-large-providers` とその下の `Blender_Providers` と provider の Slot の 12）、Component 136（32 台 × 4 種（`ObjectRoot`・`AI_GeneratedContent`・`StaticMesh`・`MeshRenderer`）= 128 と、`StaticTexture2D` 6・`PBS_Metallic` 2）
  - 削除 22: `Props` の下の旧 20 台と、`line-array-providers`・`subwoofer-providers`（それぞれ Slot 6 と Component 4 を含む）
  - 更新 0、名前の変更 0
- apply（`--prune --yes`）は終了コード 0 で、Slot 76・Component 136 を作り、Slot 22 を消し、asset 8 を取り込んだ（更新 0）。apply の後の diff は 0 件（変更なし 1926、警告 0）
- inspect（位置・回転の差は宣言との差）:

| 台 | 位置（差） | 回転（差） | `StaticMesh.Enabled` | `MeshRenderer.Enabled` | 材質 |
|---|---|---|---|---|---|
| `line-array-0` | (15.3192, 14.42, 17.4589)（0） | [0, −0.41270703, 0, 0.9108638]（2e-8） | true | true | `line-array-large-providers` の `PBS_Metallic` |
| `line-array-3` | (1.513, 14.42, −23.1776)（0） | [0, 0.6835923, 0, 0.72986406]（1e-8） | true | true | 同じ |
| `subwoofer-11` | (4.4095, 0, −25.0075)（0） | [0, −0.08715574, 0, 0.9961947]（0） | true | true | `subwoofer-large-providers` の `PBS_Metallic` |
| `subwoofer-12` | (−4.4095, 0, −25.0075)（0） | [0, 0.08715574, 0, 0.9961947]（0） | true | true | 同じ |

- 材質の Component の ID は、provider の inspect の全文から取って照らした。provider の `StaticTexture2D` 6 つと 2 つの `PBS_Metallic` の `Enabled` は true。`MeshRenderer.Mesh` は同じ Slot の `StaticMesh` を指す。root の `ObjectRoot`・`AI_GeneratedContent` も `Enabled` true で、Slot は active。子の Slot（`LineArrayLarge`・`SubwooferLarge`）の位置は 0、回転は単位（近距離用は y に ±7.45e-9 の float の誤差があり、diff は 0）
- `KisarazuMegaStage` の直下の子は 29 個。同じ名前の子は無く、新しい provider の名前はモジュールの名前（`Init`・`Lighting`・`ScreenDrive`・`Crowd`）と重ならない
- **v1 の asset の記録:** diff・apply に asset の削除は出なかった（0 件）。ワールドの中の v1 の provider（`StaticTexture2D`・`PBS_Metallic`）と、v1 の mesh を使う `StaticMesh` は Slot ごと消えたが、state の `assets` には v1 の 8 件（`line-array-*`・`subwoofer-*`）の記録が残る。`--prune` は、state にある asset の記録を消さない。[近景の観客と下段スタンド](#近景の観客と下段スタンド)・[遠景のパノラマ・看板・夜空](#遠景のパノラマ看板夜空)・[ムービングライトの部品（movinghead-v2）](#ムービングライトの部品movinghead-v2)の「反映と撮影」と同じ挙動で、この子の apply（`--prune --yes`）の後の state にも v1 の 8 件が残った（前の子の試作の記録 8 件も残っている）。規則どおり state は手で書き換えていない（下の「後の子に持ち越すこと（speakers）」）
- 撮影: studio worktree の root で `resoloop capture content/main.json --camera <カメラ> --output artifacts/speakers-<カメラ>.jpg`（反映の前は `speakers-before-<カメラ>.jpg`）。`overhead`・`rig-view-stage`・`rig-view-arena-s` と、足した 3 つのカメラ。画像は Git の追跡外。`show-preset` は 0 のままで、一時的な書き込みと一時的な照明は使っていない

撮影の所見:

- `overhead`: 反映の前と後でほとんど変わらない。カメラが高く、吊り下げ式はスクリーンの輪とトラスの陰、近距離用はステージの縁の陰になり、見分けられない。南の縁のスロープ（白い板）は前後とも見え、ふさがれていない。司令塔は、反映の前と後の差分の画像で、リングの外周に 8 台が出ることを見た
- `rig-view-stage`（ステージの中心から北を見る）: 反映の前は、小さな箱形の旧ラインアレイが 3〜4 台写る。反映の後は、トラスの下に、縦長で J の字に曲がった黒い列が 5 台見える。左手前・右手前・奥の 3 台で、向きと高さは等しい。手前の台は、高さがムービングライトの間隔の数倍あり、前より明らかに大きい。列はトラスから真下に吊られ、スクリーンの輪の内側にある
- `rig-view-arena-s`: 手前の観客で画面の下半分が隠れる。反映の後は、スクリーンの輪の下の中央に縦長の列（北側の台）が見える。反映の前は小さな箱だった
- `speakers-view-line-array`: 中央の `line-array-3` は夜の暗さで黒い縦長の列に見え、網の模様までは見えない。左端の `line-array-4` は光の筋に照らされ、14 段の箱と網が外を向いているのが分かる。下の段に、ほかの台が等間隔に 5 台見える
- `speakers-view-subwoofers`: 反映の前は小さな箱 1 台。反映の後は、3 台 × 2 段の組がステージの側面に沿って置かれ、コーンは外（観客・ロープの側）を向く。高さは手すりより高く、ステージの床より低い。奥に次の台が並び、上に吊り下げ式の下端が見える
- `speakers-view-ramp`: スロープの両側に `subwoofer-11`・`subwoofer-12` があり、その外に `subwoofer-10`・`subwoofer-13` がある。どれも同じ大きさと向き。スロープの板と前の通路には何も無く、空いている。旧配置（x ±4.95 の小さな箱）より、少しスロープから離れて大きくなった
- 網の向きは、画像では外からの網の模様が見えないので、数値（上の「配置（speakers）」の内積）で確かめた

### 資源（speakers）

1 台の三角形・頂点は `report.json` の値で、合計は 1 台の値 × 台数の計算値。ファイルの大きさは 1 MB = 10^6 B。

| 種類 | 台数 | 1 台の三角形 | 合計の三角形 | 1 台の頂点 | 合計の頂点 | 材質・draw section（1 台） | テクスチャ | mesh のファイル | bundle 全体 |
|---|---|---|---|---|---|---|---|---|---|
| `line-array`（v1。消した） | 4 | 19,522 | 78,088 | 39,212 | 156,848 | 1・1 | 3 枚、各 1024 × 1024、16.0 MiB（共有） | 13.59 MB | 16.97 MB |
| `subwoofer`（v1。消した） | 16 | 2,902 | 46,432 | 5,952 | 95,232 | 1・1 | 3 枚、各 1024 × 1024、16.0 MiB（共有） | 2.07 MB | 5.48 MB |
| `line-array-large` | 8 | 9,828 | 78,624 | 14,794 | 118,352 | 1・1 | 3 枚、各 1024 × 1024、16.0 MiB（共有） | 5.14 MB | 8.77 MB |
| `subwoofer-large` | 24 | 6,000 | 144,000 | 8,664 | 207,936 | 1・1 | 3 枚、各 1024 × 1024、16.0 MiB（共有） | 3.03 MB | 6.12 MB |

- **三角形:** 前の 20 台の 124,520 から、今の 32 台の 222,624 になった（+98,104）。増分のほぼすべてが近距離用（+97,568）で、吊り下げ式は 1 台の三角形が半分になったので +536
- **頂点:** 前の 252,080 から 326,288 になった（+74,208。表の値から求めた計算値）
- **テクスチャ:** 種類ごとに base color・ORM・normal の 3 枚（推定メモリ 16,777,218 B）で、同じ種類の台が共有する。種類は 2 つのままなので、合計（2 × 16.0 MiB。計算値）は変わらない
- **描く単位:** 1 台に draw section 1 つで、20 から 32 になった
- 書き出しの警告は 2 つとも無い。どのファイルも 50 MB 未満（いちばん大きいのは `line-array-large-v1` の mesh の 5,135,487 B）
- 同じ機材を増やすと、1 台ごとに Slot 2 つ（root と mesh）・Component 4 つ（`ObjectRoot`・`AI_GeneratedContent`・`StaticMesh`・`MeshRenderer`。`AI_GeneratedContent` は自動で付く）と、描画する三角形が増える

### 確かめていないこと（speakers）

- **実機での近くからの見え方:** 形と面の所見は Blender の描画だけ（上の「モデル（speakers）」）。近距離用の右の列の間のすき間（2.2〜7.6 mm。後ろは台の側面）、頂点の normal が面と逆の角（吊り下げ式 460・近距離用 468）が Resonite の光の当たり方で暗い点に見えないか、近距離用の底面の 3〜9 mm の浮き、テクスチャの小さな印と崩れた字の模様は、実機の照明の下では見ていない（変わったこと: 実在の名称と読める文字が無いことは、`finish`（#18）の利用者の確認 6 で確かめた。すき間・暗い点・浮きは、確認の項目に入れていない。[仕上げの確認（finish）](#仕上げの確認finish)）
- **網の模様:** 撮影は夜の照明（プリセット 0）で暗く、外からの画像では吊り下げ式の網の模様が見えない（光の筋に照らされた `line-array-4` だけ、網が外を向くのが分かる）。一時的な書き込み（`show-preset` を 1 にする）は、司令塔の裁定でしなかった
- **`overhead` の見え方:** そのままの `overhead` では、吊り下げ式も近距離用も陰になって見分けられない。吊り下げ式が 8 台出ることは、司令塔が差分の画像で見た。近距離用の 24 台を真上から数えた画像は無い
- **ムービングライトの途中の向き:** 宣言の向きとプリセット 0〜5 の向きのほかは、どの向きでも成り立つ下限（0.9636 m）だけで確かめた
- **通り道を歩くこと:** 帯（r 25〜27 m）を近距離用の外側を通り、ロープの切れ目とスロープの両側へ歩いて出られるか。空いていることは数値と `speakers-view-ramp` の画像で確かめたが、歩いては試していない
- **衝突判定:** スピーカーに衝突判定は無いので、歩いて通り抜けられる見込み。宣言と bundle から読んだ結論で、実機では試していない
- **2 人以上での見え方と、保存して開き直したとき:** 新しい mesh の URL（今は `local://`）と、開き直した後の宣言の diff が 0 件か
- **負荷:** 三角形の増分 98,104 の描画の負荷は測っていない

### 後の子に持ち越すこと（speakers）

後の子が使う値は、上の「後の子が使う値（speakers）」の表にある。

- **`show-sync`（#17）:** 2 人以上での見え方と、保存して開き直したとき（新しい mesh を含む）。実機の照明の下での近くからの見え方（上の「確かめていないこと（speakers）」の、すき間・normal・底面の浮き・テクスチャの印）も、ここで見る（利用者の確認を待つ: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「利用者に確かめてほしいこと（show-sync）」）
- **`finish`（#18）:** 三角形は、スピーカーの分で 124,520 から 222,624 になった（+98,104）。増分のほぼすべて（+97,568）は近距離用の 24 台（1 台 6,000）。負荷を測って減らすときの候補になる
- **`drones`（#35）:** 会場の上を飛ばすときは、吊り下げ式の範囲（φ = 41.25° + 45°k の 8 台。中心から 22.227〜24.243 m、y 14.42〜21.42）に入らない。下端は吊り具よりステージの中心の側へ最大約 1.6 m 寄る。近距離用はアリーナの床の上（中心から 25.050〜25.753 m、y 0〜1.32）。スピーカーに衝突判定は無い（扱ったこと: [警備ドローン（drones）](#警備ドローンdrones)の経路（中心から 38〜58 m、y 11.5〜23.5）は、吊り下げ式と近距離用の範囲の外。mesh までの最小は、ラインアレイ 14.3295 m、近距離用を含むほかの機材 15.9384 m（`subwoofer-0`）（計算値。その節の「数値の確かめ（drones）」））
- **`lighting-presets`（#33）:** 光の筋の向きを変えるときやプリセットを足すときは、吊り下げ式に入らないことを、上の「数値の確かめ（speakers）」の光の筋と同じ数え方（円錐の面から mesh まで 0.1 m 以上）で確かめる。今の最小は、プリセット 3 で 0.6143 m（`line-array-5` と `movinghead-23`）、ほかのプリセットは 1.0 m 以上。ムービングライトの部品は、どの向きでも吊り下げ式から 0.9636 m 以上離れる（計算値）（確かめたこと: lighting-presets の 6・7 の光の筋は明るさ 0 で、向きはプリセット 5 と同じ既定の向きなので、上の結果に含まれる。足したライト 8 灯は mesh を持たず、灯の位置から吊り下げ式の mesh まで、床のライトは 0.937 m 以上、マイクスポットは 3.91 m 以上（計算値）。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)）
- **観客の配置を変える子:** `speakers-view-subwoofers`（r 27.6）は、観客のカード（`crowd-e-0`）の mesh まで 0.80 m。観客の中ではないが、観客の配置を変えるときはカメラの位置を確かめ直す
- **直す子が決まっていないもの:**
  - v1 の asset の記録: state の `assets` に、消した v1 の 8 件の記録が残る（上の「反映と撮影（speakers）」）。司令塔の裁定で、直さずに記録して進めた（規則で state は手で書き換えない）。v1 の mesh とテクスチャを使う Component はワールドに無い。後の子の diff に v1 の asset が出たら、その時に報告する。前の子と同じく、記録は残したまま扱う。前の子の試作の記録 8 件（`crowd-atlas-proto`・`crowd-proto-mesh_CrowdProtoN_6a6294ac`、試作のパノラマと夜空の 5 件、`movinghead-mesh_MovingHead_4c6e4fb7`）も state に残り、apply の後の diff は 0 件のまま。消した bundle の asset の記録を消すように resoloop の挙動を変えたいときは、別の Issue にする候補になる
  - `line-array-3` と空ける範囲: 上から見て 0.720 m（高さは y 14.42〜21.42）。空ける範囲を上から見ても広く空けたいと決まったときは、候補 B（4.384 m）へ置き直す（上の「配置（speakers）」）
  - テクスチャの印と崩れた字の模様（上の「モデル（speakers）」）: 実機の照明の下で文字や名称と読めるものが見つかれば、テクスチャを描き直す（Meshy は使わない）（変わったこと: `finish`（#18）の利用者の確認 6 で、スピーカーや機材を近くで見て、実在の会社名・商品名と読める文字は描かれていないとの答えだったので、描き直していない。[仕上げの確認（finish）](#仕上げの確認finish)）

## 全体照明とマイクスポット（lighting-presets）

照明のプリセットに 6「全体照明」と 7「マイクスポット」を足し、マイクスタンドをつかんで動かせるようにし、操作パネルに 2 つの選択肢を足した。全体照明は、今の実際のライト 6 灯を白にし、床を照らすライト 6 灯（`wash-light-<n>`）を足して点ける。マイクスポットは、今の 6 灯を暗くし、ステージの北の上からマイクスタンドへ向く狭いスポット 2 灯（`mic-spot-<n>`）を点ける。スポットの向きは native の `FrooxEngine.LookAt` が駆動し、ProtoFlux（`Lighting.pg`）は足したライトの色だけを駆動する。どちらのプリセットも止まっていて、時間で変わる値を使わない。

- **宣言で変えたもの:** `content/megastage/rig.json`（受け口 2 つとライト 8 灯）、`content/megastage/show.json`（選択肢 `preset-6`・`preset-7` と強調表示）、`content/megastage/bundles/mic-stand-v1/fragment.json`（`scripts/bundle_fragment.py` に足した引数で作り直した）、`content/main.json` の `cameras`（3 つ足した）
- **ProtoFlux で変えたもの:** `flux/Lighting.pg`（6・7 の値、出力 2 つ、範囲）、`flux/Init.pg`（範囲）、`flux/ScreenDrive.pg`（範囲と代表の色 6・7）、`flux/resoloop.flux.json`（`lighting` の binding 2 行）
- **変えていないもの:** プリセット 0〜5 の中身（`Lighting.pg` の `ValueMultiplex` の表の 0〜5 の値と、位相 0〜7 の 8 つのブロック）、`flux/Crowd.pg`、`content/megastage/props.json`（`mic-stand` の行を含む）、`stage.json`・`venue.json`・`screens.json`、`mic-stand-v1` の mesh・テクスチャ・`model.apply.json`・`report.json`、`show.json` の設定値の key・型とプリセットのほかの行、既存のカメラ、`limits`
- 角度 φ は北（+Z）から東（+X）へ測り、位置は (r sin φ, y, r cos φ)、回転は [x, y, z, w]（[スピーカー（speakers）](#スピーカーspeakers)と同じ）

### 後の子が使う値（lighting-presets）

子キー `portable-panel`（#34）・`show-sync`（#17）・`finish`（#18）などが使う。

| 項目 | 値 |
|---|---|
| `show-preset` の範囲 | 0〜7（`[FrooxEngine]FrooxEngine.ValueField<int>`。key と型は変えていない）。0 客電・1 暖色・2 寒色・3 虹色の追いかけ・4 ゆっくりした明滅・5 暗転・6 全体照明・7 マイクスポット。範囲外はプリセット 0 として表示する（下の「範囲と範囲外（lighting-presets）」） |
| パネルの選択肢 | `choice` × 8（`preset-0`〜`preset-7`）を 1 行に並べる。6 のラベルは「全体照明」、7 は「マイク／スポット」（改行を入れて 2 行） |
| 足した受け口 | `$member:wash-light-color.Value`（床のライトの色）・`$member:mic-spot-color.Value`（マイクスポットの色）。どちらも `ValueMultiDriver<colorX>` で、`Lighting` だけが駆動する |
| 足したライト | Slot `wash-light-0`〜`5`（Light の Component は `wash-light-<n>-light`）、Slot `mic-spot-0`・`1`（Light は `mic-spot-<n>-light`、向ける Component は `mic-spot-<n>-look`） |
| マイクスタンド | key `mic-stand`（`$slot:mic-stand`。名前 `Mic stand`、`Props` の下）。つかむ Component `mic-stand-grabbable`（`FrooxEngine.Grabbable`）、判定 `mic-stand-collider`（`FrooxEngine.BoxCollider`）。位置と回転は apply の管理の外 |
| 代表の色 | 6 = (1.0, 1.0, 1.0)、7 = (1.0, 0.85, 0.55)（Linear の RGB） |
| カメラ | `lighting-view-mic`・`lighting-view-mic-wide`・`lighting-view-mic-front`（下の「カメラ（lighting-presets）」） |
| マイクスポットの位置 | `mic-spot-0` (−5.694, 21.2, 21.2504)（φ 345°）・`mic-spot-1` (5.694, 21.2, 21.2504)（φ 15°）。ステージの北（歌う人が向く観客の側）の上から照らす（下の「マイクスポットの決め方」） |

### プリセット 6・7（lighting-presets）

値は `flux/Lighting.pg` の `ValueMultiplex` の表の 7 番目と 8 番目（入力は 8 個）。向きの値と俯角の読み方は[照明の演出（show-lighting）](#照明の演出show-lighting)の「プリセット」と同じ（β > 0 は上から見て反時計回り、φ > 0 はレンズを下げ、レンズの俯角は 13.9° + φ）。

| 番号 | 名前 | ムービングライトの向きと動き | 光の筋の色と明るさ | 今の実際のライト 6 灯の色（`stage-light-color`） | 足したライト |
|---|---|---|---|---|---|
| 6 | 全体照明 | β = 0°、φ = +31°（既定の向き、俯角 44.9°）。止まっている | 色は (1.0, 0.97, 0.92)、明るさ 0（光の筋は見えない） | (1.0, 0.97, 0.92)（白） | 床のライト 6 灯が (1.0, 0.97, 0.92)。マイクスポットは黒（消灯） |
| 7 | マイクスポット | 同じ | 0（光の筋は見えない） | (0.06, 0.058, 0.055)（白の約 6%） | マイクスポット 2 灯が (1.0, 0.9, 0.7)（暖かい白）。床のライトは黒 |

- 色はどれも Linear の colorX で、`show-brightness`（0〜1 に丸めた値）を掛ける。0〜5 では、床のライトとマイクスポットはどちらも黒
- 表の値: `_betaCentre`・`_betaFan`・`_betaSway`・`_phiSway`・`_moveSpeed`・`_levelBase`・`_levelWave`・`_levelSpeed`・`_levelStep`・`_rainbow` は 6・7 とも 0、`_phiCentre` は 31.0。光の筋の色 `_beamR`・`_beamG`・`_beamB` は 6 が 1.0・0.97・0.92、7 が 0。今の 6 灯の色 `_stageR`・`_stageG`・`_stageB` は 6 が 1.0・0.97・0.92、7 が 0.06・0.058・0.055。足した表 `_washLevel`（6 だけ 1）・`_micLevel`（7 だけ 1）から、出力 `WashLightColor` = (1, 0.97, 0.92) × `_washLevel` × 明るさ、`MicSpotColor` = (1, 0.9, 0.7) × `_micLevel` × 明るさ を作る
- 6 の光の筋の色は、明るさ（`_levelBase`）が 0 なので画面に出ない。表の形をそろえた値で、光の筋を点けるときの下地になる。明るさは最初 0.1 にしたが、光の筋が床と画面全体に放射状の白い筋を重ね、床の測定と見え方を乱したので 0 にした（下の「反映と撮影（lighting-presets）」の「調整の記録」）
- 明滅しない: 6・7 は、時間で変わる値（首振りの速さ・明るさの波・虹色・揺れ）をどれも 0 にした。実機の observe でも、ムービングライトの受け口は止まった値（ヨーク (0, 0, 0, 1)、ヘッド (0.26724, 0, 0, 0.96363) = φ 31°）だった。光の筋は明るさ 0 なので、目を横切る回数は 0（模擬はしていない）。光が動くのは、7 でマイクスタンドを動かしたときだけ
- 6・7 のムービングライトの向きは、プリセット 5 と同じ既定の向き。前の子の距離の計算（ムービングライトの部品と光の筋の、宣言の向きとプリセット 0〜5 の向き）は、この向きを含む（計算はし直していない）
- ペンライト: `Crowd.pg` は変えていない（Issue #33 が編集を禁じている）。`Crowd.pg` は `show-preset` が 5 より大きいとプリセット 0 として扱うので、6・7 ではペンライトはプリセット 0 の色と動きになる（[観客の動き（show-crowd）](#観客の動きshow-crowd)）
- プリセット 0・1 の受け口の値（`light-yoke-0`・`light-head-0` の `Value`、`beam-material.TintColor`、`stage-light-color.Value`）は、反映の前と後で同じだった（observe）

### 足したライトと受け口（lighting-presets）

宣言は `content/megastage/rig.json` の `Rig` の下（`KisarazuMegaStage` の直下には足していない）。`FrooxEngine.Light` の型とメンバー・enum の値は Reflection で確かめた（`LightType` は Point・Directional・Spot、`ShadowType` は None・Hard・Soft）。今の 6 灯と同じメンバーを使った。

受け口:

| key（Slot） | 型 | 既定値（`initialFields`） | `Drives`（`fields`） |
|---|---|---|---|
| `wash-light-color`（Slot `wash-lights`、名前 `Wash lights`） | `[FrooxEngine]FrooxEngine.ValueMultiDriver<colorX>` | `Value` (0, 0, 0, 1)（黒） | `$member:wash-light-0-light.Color`〜`wash-light-5-light.Color`（6 件） |
| `mic-spot-color`（Slot `mic-spots`、名前 `Mic spots`） | 同じ | 同じ | `$member:mic-spot-0-light.Color`・`mic-spot-1-light.Color`（2 件） |

- `Lighting` の出力 `WashLightColor`・`MicSpotColor` が、`flux/resoloop.flux.json` の binding（`mode: drive`）で 2 つの `Value` を駆動する。`Lighting` が駆動する member は 25 から 27 になった（manifest の port は入力 2・出力 27 の 29）

ライト（どれも `FrooxEngine.Light`、`LightType` Spot、`ShadowType` None、mesh なし）:

| key | 数 | `Intensity` | `Range` | `SpotAngle` | 向き |
|---|---|---|---|---|---|
| `wash-light-<n>`（`n` は 0〜5。名前 `Wash light <n>`） | 6 | 6.0 | 55 | 80 | 宣言の回転（apply が管理する） |
| `mic-spot-<n>`（`n` は 0・1。名前 `Mic spot <n>`） | 2 | 5.5 | 80 | 10 | `LookAt` が駆動する（Slot の `managedFields` は `position`・`scale`） |

床のライト（狙う点は、同じ φ の中心から 17.5 m の床の点）:

| key | φ | 位置 | 狙う床の点 | 回転 |
|---|---|---|---|---|
| `wash-light-0` | 7.5° | (2.976, 21.2, 22.6049) | (2.2842, 1.8, 17.3503) | [0.03968908, −0.7931363, 0.60552209, 0.0519863] |
| `wash-light-1` | 67.5° | (21.0645, 21.2, 8.7252) | (16.1679, 1.8, 6.697) | [0.33713271, −0.66088335, 0.50455113, 0.44159131] |
| `wash-light-2` | 127.5° | (18.0885, 21.2, −13.8798) | (13.8837, 1.8, −10.6533) | [0.54424046, −0.35154638, 0.26838749, 0.71287139] |
| `wash-light-3` | 187.5° | (−2.976, 21.2, −22.6049) | (−2.2842, 1.8, −17.3503) | [0.60552209, 0.0519863, −0.03968908, 0.7931363] |
| `wash-light-4` | 247.5° | (−21.0645, 21.2, −8.7252) | (−16.1679, 1.8, −6.697) | [0.50455113, 0.44159131, −0.33713271, 0.66088335] |
| `wash-light-5` | 307.5° | (−18.0885, 21.2, 13.8798) | (−13.8837, 1.8, 10.6533) | [0.26838749, 0.71287139, −0.54424046, 0.35154638] |

マイクスポット:

| key | φ | 位置 | 宣言の回転（作るときの初期値） | 向ける Component |
|---|---|---|---|---|
| `mic-spot-0` | 345° | (−5.694, 21.2, 21.2504) | [0.07510735, 0.89188144, −0.41588827, 0.16106935] | `mic-spot-0-look`（`FrooxEngine.LookAt`、`Target` は `$slot:mic-stand`） |
| `mic-spot-1` | 15° | (5.694, 21.2, 21.2504) | [0.07510735, −0.89188144, 0.41588827, 0.16106935] | `mic-spot-1-look`（同じ） |

- **`fields` と `initialFields`:** 宣言が管理する値（ライトの `LightType`・`ShadowType`・`Intensity`・`Range`・`SpotAngle`、受け口の `Drives`、`LookAt` の `Target`）は `fields`、駆動される値（受け口の `Value`、ライトの `Color`（黒））は `initialFields` に置いた。`Intensity`・`Range`・`SpotAngle` は駆動しない（[照明の演出（show-lighting）](#照明の演出show-lighting)の「駆動と宣言の管理」の衝突を避ける）
- **回転を管理から外したもの:** マイクスポットの Slot は、`LookAt` が回転を駆動するので、`managedFields` を `position`・`scale` にした（ムービングライトの `Yoke`・`Head` と同じ形）。宣言の回転は、宣言の位置のマイクスタンドの原点を向く値で、新しく作るときの初期値になる。床のライトの回転は宣言が管理する
- **`LookAt`（`[FrooxEngine]FrooxEngine.LookAt`、カテゴリ `Transform/Drivers`）:** Reflection で確かめたメンバーは `Target`（Slot の参照）・`TargetPoint`（float3）・`TargetPointSpace`・`Up`・`RotationOffset`・`SwingReference`・`TwistReference`・`MaxSwing`・`MaxTwist`・`_target`（`FieldDrive<floatQ>`）。`_target` が付けた Slot の `Rotation` を駆動し、Slot の +Z（ライトの照らす向き）を `Target` の Slot の原点へ向ける。宣言したのは `Target` だけで、ほかは型の既定値（実機で `Up` (0, 1, 0)、`RotationOffset` (0, 0, 0, 1)、`MaxSwing`・`MaxTwist` 360）。マイクスタンドを動かすと、次の inspect（1 秒以内）で回転が新しい位置を向いていた
- **狙う点はマイクスタンドの原点（床）:** `LookAt` は `Target` の原点しか狙えない。狙う範囲（原点から上 0〜1.6 m）の内で、`SpotAngle` 10（全角として半角 5°）に対し、宣言の位置（灯から 25.33 m）ではマイクの先端（頭の網の球）は軸から、中心で 2.66°、上端で 2.73° 離れ、円錐の内に入る（計算値）。この値は宣言の位置だけのもので、ステージの床のどこに置いても約 2.7° 以内になる（下の「確かめていないこと（lighting-presets）」の「マイクの先端と円錐の縁」）。先端を狙うには、マイクスタンドに子の Slot を足して `Target` にするか、Flux で向ける必要がある
- **確かめたこと（`TargetPoint`）:** `TargetPoint` は、`Target` があると効かない。(0, 1, 0) を入れて試すと、駆動された向きは原点への角度 0.000°、原点の 1 m 上への角度 1.499° だった。このため宣言から `TargetPoint` を外した。最初の apply で入れた (0, 1, 0) は実機に残っているが、宣言の管理の外で diff に出ず、`Target` があるあいだは効かない。新しく作り直すと型の既定値になり、見え方は変わらない
- **inspect:** `wash-light-color` の `Drives` 6 件と `mic-spot-color` の 2 件が、それぞれのライトの `Color` を指す。6 灯とも `Intensity` 6・`Range` 55・`SpotAngle` 80。宣言の位置のマイクスタンドで、`mic-spot-<n>` の駆動された回転の +Z と、灯から原点への向きの角度は 0.000°。足した Component はすべて `Enabled` true

床のライトの決め方:

- プリセット 0（足したライトは黒）で床を測ると、今の 6 灯（φ = 37.5° + 60°k、r 22.8 m、y 21.2）だけで、最小 ÷ 最大は 0.84 だった（下の「反映と撮影（lighting-presets）」の「床のむら」）。この子では「今の 6 灯だけでは床の縁と中央でむらが出る見込み」として床のライトを足す計画だったが、測定はそれと違い、6 灯だけで基準（0.5 以上）を満たしていた。このため床のライトは、むらを埋めるものではなく、全体照明を明るくするものになった（司令塔の裁定）
- 今の 6 灯の並びで均一に照らせると分かったので、同じ形を φ で 30° 回して重ねた（φ = 7.5° + 60°k）。半径 22.8 m・高さ y 21.2・狙う点（同じ φ の中心から 17.5 m の床の点）・`SpotAngle` 80・`Range` 55 は今の 6 灯と同じ。回転は、Slot の +Z を狙う点へ向け、上を +Y にした LookRotation で計算した（同じ計算で `stage-light-0` の宣言の回転が出ることを確かめた）
- 置く場所は、円形のトラスのライトと同じ高さ・中心から 22.8 m の内。bundle の mesh の頂点から計算した距離（計算値）: いちばん近い mesh はトラスで 0.407 m、ムービングライトは振りの範囲のどの向きでも 0.646 m、吊り下げ式スピーカーは 0.937 m、スクリーンの枠は 8.27 m
- `Intensity` は計算で 10 にし、撮影で 6 に下げた（「調整の記録」）。今の 6 灯の `Intensity`（3）・`SpotAngle`（80）は変えていない。`SpotAngle` を変えると 0〜5 の見え方が変わり、宣言の `fields` を駆動すると衝突が戻るため

マイクスポットの決め方:

- トラスの高さで、r 22.0 m・y 21.2 の φ 345°・15°（北の左右 15°）に 2 灯を置いた。宣言の位置のマイクスタンドの原点までは 25.33 m で、マイクスタンドから見た灯の仰角は 50°
- **北に置いた理由（最後の全体レビューの後に、南から移した）:**
  - 最初は、計画の「ステージの南（観客の正面の側）寄り」に合わせて、φ 165°・195°（(±5.694, 21.2, −21.2504)、原点まで 33.93 m、仰角 34.9°）に置いた
  - この文書の決めた向きでは、マイクスタンドの頭（−X）は南を向き、歌う人はマイクの南に立って北を向く（[ステージの機材（Meshy、`<id>-v1`）](#ステージの機材meshyid-v1)の「後の子が使う名前と値」と、[配置の表](#配置の表)）。北の中央には上段スタンドと看板「木更津メガステージ」があり、歌う人の正面の観客は北の側にいる
  - 南の灯は歌う人の背中の側から当たり、北を向いた面（顔・体の前）には直接当たらない。南の撮影でも、光が当たっていたのはモニターの南の斜面とマイクスタンドの南の側だった
  - 最後の全体レビューの指摘を受け、司令塔の裁定で、2 灯を中心のまわりに 180° 回した北へ移した。`flux/` は変えていない
  - 北の灯で、歌う人の顔の位置（マイクの頭の中心の 0.3 m 南、同じ高さ）は軸から 3.16° で、半角 5° の円錐に入る。顔の面（法線 +Z）への入射角は 50° で、南の灯（145°。裏から当たる）と違い、顔に光が当たる（計算値）
- mesh からの距離（計算値。北の位置で計算し直した）: いちばん近い mesh は、φ 345° でトラスの 1.242 m、φ 15° でトラスの 1.157 m。ムービングライトは振りの範囲のどの向きでも 2.254 m・1.259 m、吊り下げ式スピーカーは 3.910 m・6.743 m、スクリーンの枠はどちらも 8.862 m。ムービングライト・吊り下げ式スピーカー・支柱・スクリーンは中心のまわりに 180° 回しても重なる並びなので、南の φ 165°・195° と同じ値になった。r 22.8 m の候補はトラスまで 0.43〜0.63 m で、ムービングライトに近いので外した（南で調べた結果。北でも同じ並びなので同じ見込み）
- `Intensity`・`SpotAngle` は計算で 20・14 にし、撮影で 8・10 にした（「調整の記録」）。北へ移すと灯が近くなり（33.93 m → 25.33 m）、光の当たる角度も立つので、`Intensity` 8 では床の光の楕円が白く飛んだ。撮影で 8 → 4 → 5.5 にした（「調整の記録」の「北へ移した後」）
- 向け方は native の Component（`LookAt`）にした。ムービングライトの受け口は位相ごとに 4 台をまとめて動かすので 1 点に向けられず、Component で足りるときは Component を使う決まり（同梱スキル `resonite-flux`）による

### 範囲と範囲外（lighting-presets）

- `show-preset` の範囲は 0〜7。`Lighting.pg` と `ScreenDrive.pg` は `if Preset < 0 or Preset > 7 then 0 else Preset` で番号を決め、範囲外（0 未満・7 より大きい）をプリセット 0 として表示する。`ValueClamp<int>` は使っていない（[照明の演出（show-lighting）](#照明の演出show-lighting)の「ProtoFlux」の件）
- `Init.pg` は `if Preset < 0 or Preset > 7 then Preset <- 0;` で、範囲外の `show-preset` を 0 に直す（ほかの 4 つの確かめは変えていない）。`Init` の入口は `OnStart`（`OnlyHost` = true）で、ホストでグラフが始まるときだけ動く
- 実機で確かめたこと: `show-preset` に 8 と −1 を書くと、observe した 17 の値のうち `show-preset` 以外がすべて、プリセット 0 のときと同じになった。スクリーンの模様（`show-screen-source` を一時的に 3 にした）も、8・−1 でプリセット 0 の色の比（G/R 0.95・B/R 0.85）になった。−1 のときの `center` の撮影も 0 と同じ見え方
- 確かめていないこと: `show-preset` の値そのものは 8・−1 のまま残った。`Init` の書き戻し（範囲外を 0 に直す）は、グラフが始まるときにだけ動くので、この確かめでは動いていない（下の「後の子に持ち越すこと（lighting-presets）」の `show-sync`）（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)でも、9 を書いた後に書く前の 7 へ戻したので、`Init` の書き戻しは動いていない。保存して開き直す確認と一緒に行う（利用者の確認を待つ））
- `Crowd.pg` は `> 5` のまま。6・7 ではペンライトはプリセット 0 の色と動きになる（上の「プリセット 6・7（lighting-presets）」）

### スクリーンの代表の色（lighting-presets）

`flux/ScreenDrive.pg` の色の表（[照明の演出（show-lighting）](#照明の演出show-lighting)の「番号ごとの代表の色」と同じ並び）に 6・7 を足した。ほかの番号の値は変えていない。

| 番号 | 代表の色 | 決め方 |
|---|---|---|
| 6 | (1.0, 1.0, 1.0) | 全体照明の白 |
| 7 | (1.0, 0.85, 0.55) | マイクスポットの暖かい白 |

- 確かめたこと: `show-screen-source` を一時的に 3（照明と連動する模様）にして、`vision-material.TintColor` を observe し、色の比を読んだ（明るさは時刻で 0.8〜1.0 倍に変わるので比で見た）。6 は G/R 1.0・B/R 1.0、7 は G/R 0.85・B/R 0.55。その後 `show-screen-source` を 0 に戻した

### つかめるマイクスタンド（lighting-presets）

マイクスタンド（`props.json` の `mic-stand`、prototype `mic-stand`、bundle `mic-stand-v1`。1 台のまま）を、ステージにいる人がつかんで動かせるようにした。prototype の root（key `mic-stand`、名前 `Mic stand`、`ObjectRoot` の付いた Slot）に、つかむ Component と判定（collider）を足し、root の位置と回転を apply の管理から外した。mesh の Slot（`MicStand`）には付けていない。

| key | 型 | 宣言した値 | 宣言していない主な値（作った直後の inspect） |
|---|---|---|---|
| `mic-stand-grabbable` | `FrooxEngine.Grabbable`（カテゴリ `Transform/Interaction`） | `ReparentOnRelease` true、`Scalable` false | `AllowSteal` false、`DropOnDisable` true、`ActiveUserFilter` `Disabled`、`EditModeOnly` false、`AllowOnlyPhysicalGrab` false、`Receivable` true、`GrabPriority` 0 |
| `mic-stand-collider` | `FrooxEngine.BoxCollider`（カテゴリ `Physics/Colliders`） | `Type` `NoCollision`、`CharacterCollider` false、`Size` (0.429, 1.6, 0.413)、`Offset` (0, 0.8, 0) | `IgnoreRaycasts` false、`Mass` 1 |

- 型・メンバー・enum の値は Reflection（`type describe`・`type search`）で確かめた。`ColliderType` は `NoCollision` 0・`Static` 1・`Trigger` 2 など 11 個（0〜10）、`ActiveUserHandling` は `Disabled`・`OnlyActiveUser`・`ActiveUserWhenPresent`・`ExcludeActiveUser`。既定値は Reflection からは取れないので、作った直後の inspect で読んだ
- **大きさを変えられない:** `Scalable` false
- **離したときの親:** `ReparentOnRelease` true。つかんだときの親が `_lastParent` に入り、離すとそこ（`Props`）へ戻す仕組みと読んだ。メンバー名と、同じセッションの既存のアイテムの値からの判断で、実機でつかんで離してはいない
- **collider:** アバターがぶつからない `NoCollision`。大きさは mesh の頂点の範囲（root の局所座標で x −0.2144〜0.2144、y 0〜1.6000、z −0.2063〜0.2063）に合わせた。`Grabbable` と `ObjectRoot` には形・大きさのメンバーが無く、手やレーザーが当たる物を決めるのは collider と読んだので、collider を足した。`NoCollision` でもつかめると判断した根拠は、同じセッションにある Resonite の画像のアイテムが、同じ Slot に `Grabbable` と `BoxCollider`（`Type` `NoCollision`・`CharacterCollider` false・`IgnoreRaycasts` false）を持つことと、レーザーの当たりを外すメンバーが `Type` とは別の `IgnoreRaycasts` であること。`IgnoreRaycasts` は既定の false のままにした。ほかの collider の型（`CapsuleCollider`・`CylinderCollider`・`MeshCollider` など）から、外形に合わせやすく計算の軽い `BoxCollider` を選んだ
- **root に付けた理由:** つかむと `Grabbable` の Slot が手の側へ移るので、root に付ければ root と mesh が一緒に動き、アイテムの境目（`ObjectRoot` と key `mic-stand`）と実際に動くものがそろう。Resonite のアイテムの普通の形（同じ Slot に `ObjectRoot` と `Grabbable`）とも同じ。`ObjectRoot` のメンバーは `persistent`・`UpdateOrder`・`Enabled` だけで、`Grabbable` との参照は無い。resoloop が付ける `AI_GeneratedContent` は root にすでにあり、増えなかった。マイクスポットの `LookAt` の `Target` を、決まった key `mic-stand` にできる（mesh の Slot の key は書き出しが決めた 16 進数を含み、書き出し直すと変わりうる）
- **管理から外した値:** root の Slot の `managedFields` を `scale` だけにした。apply は位置と回転を書かない。宣言の `${position}`・`${rotation}`（`props.json` の [0, 1.8, 6.0]・[0, −0.70710678, 0, 0.70710678]）は断片に残り、新しく作るときの値になる見込み（新しく作って確かめてはいない）。root は `scale` を宣言していないが、`managedFields` が `scale` でも validate（`--strict` も）が通り、diff に `scale` の変更は出なかった
- **確かめたこと（管理の外）:** `resoloop slot set` でマイクスタンドの位置を (2, 1.8, 4)、回転を yaw −70° にした後、diff は 0 件で、apply しても位置と回転は戻らなかった。その後、宣言の位置と回転に書き戻した（diff 0 件）
- **元の位置へ戻す操作は足していない:** apply し直しても宣言の位置へ戻らない設計で、戻すときは人がつかんで動かせば足りるため（司令塔の裁定。要るなら後の子で足す）
- **権限:** `Root/Roles` の設定では、Non-builder の `GrabbablePermissions` はタグ `Developer` の物を除く（マイクスタンドにタグは無い）。Spectator の許可リストは空なので、観戦の役割の人はつかめない見込み
- **原点と高さの目安（mesh の頂点から求めた計算値。root の局所座標）:** 原点は台座の底面の中心（床の高さ）。全体の高さ 1.600 m。マイクは水平で y 1.51〜1.60 m にあり、頭（網の球）の中心はおよそ (−0.17, 1.557, 0)。宣言の向きでは、頭の中心は世界でおよそ (0, 3.36, 5.83)

`scripts/bundle_fragment.py` に足した引数（既存の引数と出力の形は変えていない。付けないときの出力も変わらない）:

- `--root-unmanaged FIELD`（繰り返し可、`--prototype` が要る。FIELD は `position` か `rotation`）: prototype の root（名前が `${name}` の Slot。既存の `--unmanaged-position`・`--unmanaged-rotation` は名前で Slot を選ぶので、root を選べない）に、`position`・`rotation`・`scale` のうち渡さなかったものを `managedFields` として付ける。2 つとも渡すと `scale` だけになる。宣言の `${position}`・`${rotation}` は断片に残る
- `--root-component KEY=TYPE`（繰り返し可、`--prototype` が要る）: root の `components` の、`ObjectRoot` と書き出しの root の Component の後ろに、渡した順で TYPE の Component を足す。key は `${key}-KEY`（`$prototype` の行ごとに別の key になる）。KEY は `--rotation-param` の PARAM と同じ規則
- `--root-field KEY.MEMBER=JSON`（繰り返し可）: `--root-component` の KEY の Component の `fields` の MEMBER に、JSON の値をそのまま入れる（中の参照に prefix は付けない）。スクリプトは TYPE・MEMBER・値を Resonite に照らさないので、Reflection で調べて validate で確かめる
- 入力の誤り（FIELD の重複、`position`・`rotation` 以外の FIELD、`--prototype` なし、KEY の形の誤り・重複、`${key}-KEY` が prototype のほかの key と同じ、`--root-component` に無い KEY への `--root-field`、同じ KEY の MEMBER の重複、JSON でない値）は、何も書かずに 0 以外で終わる（14 件を実行して確かめた）
- 足した後の script で、今ある 19 の bundle を文書に記録されたコマンドで作り直し、`fragment.json`・`report.json` がどれもバイト単位で変わらないことを確かめた

断片の作り直し方（studio worktree の root で実行する。`mic-stand-v1` を書き出し直したときは、[ステージの機材（Meshy、`<id>-v1`）](#ステージの機材meshyid-v1)の「作り方」の手順 3 の後に、このコマンドで断片を作り直す）:

```bash
uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/mic-stand-v1 \
    --prefix mic-stand --prototype --relative-report \
    --root-unmanaged position --root-unmanaged rotation \
    --root-component grabbable=FrooxEngine.Grabbable \
    --root-field grabbable.ReparentOnRelease=true --root-field grabbable.Scalable=false \
    --root-component collider=FrooxEngine.BoxCollider \
    --root-field 'collider.Type="NoCollision"' --root-field collider.CharacterCollider=false \
    --root-field 'collider.Size=[0.429, 1.6, 0.413]' --root-field 'collider.Offset=[0, 0.8, 0]'
```

- 引数なしの断片（この子の前の `fragment.json`）との差は、root の `managedFields` と、root の `components` の `${key}-grabbable`・`${key}-collider` だけ。`report.json` は書き直されるが、作り直しの前と同じバイト列だった。mesh・テクスチャ・`model.apply.json` は変わらない
- マイクスタンドに宣言の Component を足すときは、`fragment.json` を手で書き換えず、このコマンドに引数を足して作り直す

### パネル（lighting-presets）

`content/megastage/show.json` の `row-preset` に `preset-6`・`preset-7` を足した。`preset-5` と同じ形（recipe `choice`、`valueType` int、`state` は `$member:show-preset.Value`、`option` 6・7。面の Image `preset-<n>-face`、`preset-<n>-size`（LayoutElement）、子 Slot `preset-<n>-label` の `preset-<n>-label-rect`・`preset-<n>-label-text`（`Size` 22、白、中央））。`panel-logic-preset` の下に、強調表示の recipe `boolean-state`（key `preset-6`・`preset-7`、色はほかの選択肢と同じ）を足した。

- **形: 1 行に 8 つ。** 2 段に分ける形は、canvas の高さ（800）に入らないので採らなかった。`panel-content` の高さ 752 のうち、今の 12 行の高さと間隔で 738 を使い、余りは 14。2 段目の行を足すと、1 行の文字（`Size` 22）と上下の余白に要る 28 以上が取れない（計算値）
- **ラベル:** 6 は「全体照明」（1 行）、7 は「マイク／スポット」（`Content` に改行を入れて 2 行）。8 つにすると、1 つの面の幅は 113.25、ラベルの内側は 101.25（Canvas の単位）。撮影で測ると、どちらのラベルも面の内側に収まる（「全体照明」の 4 文字は約 84 単位）
- **「ゆっくりした明滅」（`preset-4`）の折り返し:** 面の幅が 154 から 113 に狭まり、1 行目の「ゆっくりした」（約 127 単位）が内側に収まらなくなった。UIX の Text は、収まらない日本語を文字の単位で折り返し、表示は「ゆっくり／した／明滅」の 3 行になった（撮影で確かめた）。3 行とも描かれて読めるが、文字の範囲が面の上下に約 2 px（約 2.4 単位）はみ出す。下の明るさの行とは間隔 10 があり、重ならない。Issue #33 が、プリセットのほかの行の編集を禁じているので、直していない。直すなら、`preset-4-label-text` の `Content` の改行の位置を変えて「ゆっくり／した明滅」にする 1 値の変更（各行 4 文字で約 85 単位になり、内側に収まる計算）。見え方は、利用者の実機の確認で尋ねる
- **確かめたこと:** 反映の後の diff は 0 件。`resoloop uix audit '$slot:panel' --state .resoloop/state/world-kisarazu-megastage.json --strict` は指摘 0（観測した Slot 101、`truncated` false。`structuralOnly` true・`verification` partial）。足した Component 20 個は `Enabled` true。`uix-choice--preset-6-choice`（`ValueRadio<int>`）の `OptionValue` は 6、`TargetValue` は `show-preset` の `Value`（7 も同じ形）。`show-preset` を 0・6・7 にすると、その番号の面だけが青になり、ほかの 7 つは灰色だった（observe）
- **撮り方:** パネル用のカメラは足していない。`resoloop capture content/main.json --frame '$slot:panel' --view front --output artifacts/lighting-presets-panel-front-<状態>.jpg` で撮った（capture が Canvas の正面にカメラを置く。[演出の設定値と操作パネル（show-panel）](#演出の設定値と操作パネルshow-panel)・[円形のステージ（round-stage）](#円形のステージround-stage)と同じ撮り方）。画像は Git の追跡外
  - `before`（反映の前）: 6 つの選択肢。「ゆっくりした／明滅」は 2 行で面の内側
  - `a-p0`（反映の後、`show-preset` 0）: 1 行に 8 つ（客電・暖色・寒色・虹色の／追いかけ・ゆっくり／した／明滅・暗転・全体照明・マイク／スポット）。客電が青。8 つとも読め、文字は切れていない。ほかの行（明るさ・スクリーン・カメラ・URL・消音・観客・BPM）は反映の前と同じ位置で、BPM の行まで canvas に収まる
  - `a-p6`・`a-p7`: 全体照明・マイク／スポットがそれぞれ青。パネルの外の床が、6 では白く明るく、7 では暗い

### カメラ（lighting-presets）

`content/main.json` の `cameras` に 3 つ足した（`fieldOfView` 60、1280 × 720）。既存のカメラは変えていない。

| 名前 | 位置 | 狙い | 撮るもの | 最も近い物まで |
|---|---|---|---|---|
| `lighting-view-mic` | (2.4, 3.2, 2.6) | (0, 2.5, 6.0) | マイクスタンドとモニターを南東の近くから（歌う人の背中の側） | マイクスタンド 3.99 m（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)の後は、ギター 1 のアンプ `band-gtr1-amp` の 0.491 m（計算値。物の外接する箱には入らない）。撮り直していない） |
| `lighting-view-mic-wide` | (13.2715, 14.0, −26.9036) | (0, 1.8, 0) | ステージ全体を南東の上から（マイクスポットを南に置いていたときの、光の来る側） | 吊り下げ式スピーカー 11.69 m（トラスまで 9.63 m） |
| `lighting-view-mic-front` | (−1.2, 3.1, 10.0) | (0, 2.4, 5.8) | マイクスタンドとモニターを北の近くから（歌う人の正面の観客の側。マイクスポットが北を向いた面に当たるかを見る） | モニター W 2.68 m（トラスまで 15.98 m） |

- どれも、どの物の外接する箱（AABB）の中にも無い（計算値）
- `lighting-view-mic-front` は、最後の全体レビューの後にマイクスポットを北へ移したときに足した。ほかの 2 つは南の側から撮るので、北を向いた面が写らない

### 反映と撮影（lighting-presets）

手順: 宣言を先に apply して受け口（`rig.json`）を作り、その後に Flux を deploy する（binding の target が解決できるように）。

1. 宣言: `studio_worktree.py run` の `--mode diff` で期待どおりかを見て、`--mode apply` で反映し、もう一度 `--mode diff` で 0 件を確かめる（`--prune` なし）
2. Flux: studio worktree の root で `resoloop flux validate-manifest flux/resoloop.flux.json --json`、変えたモジュールごとに `resoloop flux check flux/<Module>.pg --project flux --json`、`resoloop flux deploy-manifest flux/resoloop.flux.json --url <URL> --json`

宣言の diff と apply（すべて `Root/KisarazuMegaStage` の下。期待の外の変更は出なかった）:

| 変更 | apply の前の diff | apply | apply の後の diff |
|---|---|---|---|
| マイクスタンド（`fragment.json`） | 作成 2（`Props/Mic stand` の `@mic-stand-grabbable`・`@mic-stand-collider`）。更新・名前の変更・削除 0 | Component 2 を作った | 0 件 |
| ライトと受け口（`rig.json`） | 作成 22（Slot 10・Component 12。すべて `Rig` の下）。更新・名前の変更・削除 0 | Slot 10・Component 12 を作った | 0 件 |
| 調整 1 回目（`rig.json`） | 更新 8（床のライト 6 灯の `Intensity`、マイクスポット 2 灯の `Intensity`・`SpotAngle`）だけ | 更新した | 0 件 |
| パネル（`show.json`） | 作成 26（Slot 6・Component 20。すべて `Show/Panel` の下）。更新・名前の変更・削除 0 | Slot 6・Component 20 を作った | 0 件 |
| マイクスポットを北へ（`rig.json`、最後の全体レビューの後） | 更新 2（`Rig/Mic spots/Mic spot 0`・`1` の Slot。理由は「管理する変形が違う」で、`managedFields` の `position` だけが違う。回転は管理の外なので出ない）。作成・名前の変更・削除 0 | Slot 2 を更新した | 0 件 |
| マイクスポットの `Intensity`（`rig.json`、北へ移した後） | 更新 2（`mic-spot-0・1-light` の `Intensity`）だけ。8 → 4 と 4 → 5.5 の 2 回 | 更新した | 0 件 |

- `resoloop validate content/main.json --json` は ok（Slot 694・Component 1052・参照 1067、issues 0。`limits.expandedNodes` は 20000 のままで足りた）。`--strict` も ok
- `flux validate-manifest` は ok（`lighting` の port 29・binding 29。`init` 5・5、`screens` 17・17、`crowd` 15・15）。`flux check` は `Lighting`・`Init`・`ScreenDrive` とも診断 0。`flux build` のノードは `Lighting` 755 → 823、`ScreenDrive` 197 → 203、`Init` 50 のまま
- `flux deploy-manifest`: 1 回目は `init`・`lighting`・`screens` が `update`、`crowd` が `no-op`。2 回目（調整 2 回目）は `lighting` だけが `update`。モジュールの名前は `KisarazuMegaStage` の直下の子と重ならないことを hierarchy で確かめた。deploy の後の宣言の diff は 0 件
- 作った Component はすべて `Enabled` true（inspect）。`KisarazuMegaStage` の下の `FrooxEngine.Light` は 14（今の 6・床のライト 6・マイクスポット 2）

調整の記録（3 回までと決め、2 回で終えた。最後の行は、最後の全体レビューの後の修正の分）:

| 回 | 変えたもの | 理由 | 結果 |
|---|---|---|---|
| 最初の案 | 床のライト `Intensity` 10、マイクスポット `Intensity` 20・`SpotAngle` 14、6 の光の筋の明るさ 0.1 | 計算で決めた | 6 の床が白く飛んだ（半径 6・12 m の点が 253 で頭打ちで、比 0.92 は飽和した値）。`lighting-view-mic` も白く飛んだ。7 は光の楕円が白く飛び、まわりの床まで明るい |
| 1 回目（`rig.json`、apply） | 床のライト `Intensity` 10 → 6、マイクスポット `Intensity` 20 → 8・`SpotAngle` 14 → 10 | 飽和を避け、マイクスポットの円を絞る | 7 は楕円がマイクスタンドとモニターのまわりに収まった。6 は飽和しなくなったが、光の筋 0.1 が床と画面全体に放射状の白い筋を重ね、筋が床の測定の点にかかった |
| 2 回目（`Lighting.pg`、deploy） | 6 の `_levelBase` 0.1 → 0 | 光の筋が床の測定と見え方を乱す（光の筋は 0 にしてもよいと決めてあった） | 床の比 0.87。光の筋は消え、床は均一 |
| 北へ移した後（`rig.json`、apply） | マイクスポットの位置を北へ（上の「マイクスポットの決め方」）。`Intensity` 8 → 4 → 5.5 | 灯が近くなり（33.93 m → 25.33 m）、当たる角度も立った | `Intensity` 8 では、`lighting-view-mic` の床の光の楕円が 251〜253（頭打ち）で白く飛んだ。4 では 129〜155 で、南のとき（178〜184）より暗い。5.5 では 178〜214 で、南のときに近い（9 × 9 画素の中央値の明るさ。同じ 4 点）。5.5 にした（8・4 の画像は、同じ名前 `p7-north` で撮り直したので残っていない） |

撮影: studio worktree の root で `resoloop capture content/main.json --camera <カメラ> --output artifacts/lighting-presets-<カメラ>-<状態>.jpg`（画像は Git の追跡外）。プリセットは、`show-preset` の `Value` を `resoloop component set` で書き換えて切り替えた（パネルの操作の代わり）。カメラは `overhead`・`center`・`rig-view-stage`・`lighting-view-mic`・`lighting-view-mic-wide`（北へ移した後は `lighting-view-mic-front` も）。`p7`・`p7-mic-*`・`p0-mic-outside`・`p7-try1`・`p7-try2` は、マイクスポットを南（φ 165°・195°）に置いていたときの撮影で、`*-north` は北へ移した後の撮影。

| 状態 | 見えたこと |
|---|---|
| `p0`（反映の後）・`p0-final`（すべての後） | 反映の前と同じ見え方。足したライトは光らない |
| `p6` | 床の全体が白っぽく均一に明るい。光の筋は無い。`center`・`lighting-view-mic` で、マイクスタンドとモニターがはっきり見える。`rig-view-stage` で、スクリーンの輪の下面が白く照らされる（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)の後の `center` の撮影では、マイクスタンドと `stage-monitor-w/e` がドラムセットの陰で見えない。`lighting-view-mic` は撮り直していない） |
| `p7`（南のとき。マイクスタンドは宣言の位置） | 床は暗く、マイクスタンドのまわり（直径 4〜5 m 程度）だけが暖かい白の楕円で照らされる。`lighting-view-mic` で、マイクの先端とモニター 2 台が光の中に入る。光が当たっていたのは、モニターの南の斜面とマイクスタンドの南の側。`rig-view-stage` では、今の 6 灯（6%）がスクリーンの輪の下面をかすかに照らす |
| `p7-north`（北へ移した後、`Intensity` 5.5。マイクスタンドは宣言の位置） | 床の光の楕円は、マイクスタンドの原点を中心に南北に伸び、歌う人が立つマイクの南の床と、北のモニター 2 台も入る。`lighting-view-mic-front`（北から）では、マイクスタンドの北の側とモニター 2 台の背（北の面）が明るく照らされる。`lighting-view-mic`・`center`（南から）では、モニターの南の斜面は暗く（明るさ 36・148。南のときは 142・243）、光が北から来ていることが分かる。`rig-view-stage` では、今の 6 灯（6%）がスクリーンの輪の下面をかすかに照らす |
| `p7-mic-centre`・`p7-mic-south`・`p7-mic-outside`・`p7-mic-centre-north` | 下の「マイクスタンドの位置ごとの結果」 |
| `p0-north` | 北へ移した後、`show-preset` 0・マイクスタンドを宣言の位置に戻した後の `lighting-view-mic-front`・`lighting-view-mic`。足したライトは光らない |
| `p0-mic-outside` | マイクスタンドが外にあるまま 0 に戻すと、0 の見え方に戻る |
| `preset-1`（`show-preset` −1） | `center` で 0 と同じ見え方 |
| `p6-try2`・`p7-try1`・`p7-try2` | 調整の途中（上の「調整の記録」）。最初の案の 6 の画像は、同じ名前で撮り直したので残っていない |

床のむら（6 の確かめ）:

- 測り方: `overhead`（(0, 120, 0) から真下、縦の画角 75°、1280 × 720）の画像で、床（y 1.8）の 33 点（中心と、半径 6・12・18・23 m × 8 方位（φ 0°・45°・…・315°））を画素の位置に直し、各点のまわり 5 × 5 画素の明るさ（8 bit の sRGB の値に Rec.709 の重みを掛けた和）の中央値を取った。基準は最小 ÷ 最大 ≥ 0.5。測定のスクリプトは Git に入れていない
- 物の上にかかる 2 点を、近くの床の点に替えた: 半径 6 m・φ 0°（(0, 6)。マイクスタンド）→ 半径 6 m・φ 20°（マイクスタンドから 2.1 m、モニターから 2.0 m）。半径 12 m・φ 180°（(0, −12)。上面が光るホログラム投影機）→ 半径 12 m・φ 165°（投影機の中心から 3.1 m。mesh は ±1.07 m）（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)で、中心の点はライザーとドラムセットの上になり、半径 6 m の点のうち φ 45°・90°・135°・225°・315° の 5 点は、楽器と機材の mesh の頂点から 0.22〜0.49 m になった（計算値）。測り直すときは、物にかかる点を替える）
- 結果（プリセット 6、最終。* は替えた点）:

| 半径 | φ 0° | 45° | 90° | 135° | 180° | 225° | 270° | 315° |
|---|---|---|---|---|---|---|---|---|
| 0（中心） | 156.1 | | | | | | | |
| 6 m | 159.1* | 158.1 | 158.1 | 159.1 | 160.1 | 158.1 | 158.1 | 159.1 |
| 12 m | 166.1 | 164.1 | 164.1 | 166.1 | 166.1* | 164.1 | 164.1 | 166.1 |
| 18 m | 157.1 | 169.1 | 169.1 | 159.1 | 158.1 | 169.1 | 169.1 | 159.1 |
| 23 m | 147.1 | 150.8 | 150.1 | 150.1 | 150.1 | 149.9 | 148.1 | 149.1 |

- 最小 147.1（半径 23 m・φ 0°）、最大 169.1（半径 18 m・φ 45°）、**最小 ÷ 最大 = 0.87**（基準を満たす）
- 替えない値のままでは、最大がホログラム投影機の 252.9 になり、比は 0.58
- 同じ替え方のプリセット 0（足したライトは黒。今の 6 灯だけ）: 最小 63.1・最大 75.1・比 0.84。6 の床は 0 の約 2.2 倍明るい（最大どうし 2.25、最小どうし 2.33。sRGB の画素の値の比で、光の量の比ではない）
- 半径 18 m で 157〜169 の周期的な差が出る（φ 45°・90°・225°・270° が明るい）。8 方位と 12 灯（今の灯と足した灯）の位置の関係が方位ごとに違うことによる見込みで、原因は調べていない。基準の内

マイクスタンドの位置ごとの結果（7）:

マイクスタンドの回転は宣言の値のまま、位置だけを `resoloop slot set` で書き換えた。各位置で inspect した 2 灯の回転から、灯の +Z とマイクスタンドの原点への向きの角度を計算した。上の 4 行は南に置いていたとき、下の 2 行は北へ移した後。

| 位置 | 状態 | `mic-spot-0` の角度 | `mic-spot-1` の角度 | 画像で見えたこと |
|---|---|---|---|---|
| (0, 1.8, 6.0)（宣言の位置） | `p7` | 0.000° | 0.000° | マイクスタンドとモニターの所に光の楕円 |
| (0, 1.8, 0)（ステージの中心） | `p7-mic-centre` | 0.000° | 0.000° | `lighting-view-mic-wide` で、光の楕円がステージの中心の円の上に移る |
| (0, 1.8, −22)（南の縁） | `p7-mic-south` | 0.000° | 0.000° | `lighting-view-mic-wide` の左下、`overhead` の南の縁に、小さく明るい光の円。灯が近い（z −21.25）ので円は小さい |
| (0, 0, 30)（ステージの外、アリーナの床） | `p7-mic-outside` | 0.005° | 0.005° | 光は北の外（観客席の手前）のアリーナの床に当たり、ステージの上は暗いまま |
| (0, 1.8, 6.0)（宣言の位置。北へ移した後） | `p7-north` | 0.000° | 0.000° | 上の撮影の表の `p7-north` |
| (0, 1.8, 0)（ステージの中心。北へ移した後） | `p7-mic-centre-north` | 0.000° | 0.000° | `lighting-view-mic-wide` で、光の楕円がステージの中心の円の上に移る。`lighting-view-mic-front` で、マイクスタンドのまわりだけが照らされ、手前のモニター 2 台は暗い |

- 光の当たる所は、どの位置でもマイクスタンドに付いてくる。書き換えの直後（1 秒以内）の inspect で、すでに新しい位置を向いていた
- マイクスタンドが外（(0, 0, 30)）にあるまま `show-preset` を 0 にすると、受け口の値は反映の後のプリセット 0 とすべて同じだった。マイクスタンドが外にあっても照明の処理は止まらない。遠くへ持ち出すと、スポットはそこ（観客席の側）を照らす

戻したこと: 最後に `show-preset` を 0、`show-screen-source` を 0 に戻し、マイクスタンドを宣言の位置と回転に書き戻した。observe（受け口の 17 の値がプリセット 0 のときと同じ。`show-preset` 0・`show-screen-source` 0・`show-camera` 0・`show-brightness` 1）と inspect（マイクスタンドの位置 (0, 1.8, 6)、スポットの回転が宣言の位置を向く値）で確かめ、宣言の diff は 0 件だった。一時的に書いたのは、`show-preset`・`show-screen-source` の `Value` と、マイクスタンドの Slot の位置・回転だけ。北へ移した後の撮影の後も、`show-preset` を 0、マイクスタンドを宣言の位置と回転に戻し、同じ observe（17 の値）と inspect（2 灯の回転が北の位置から宣言の位置を向く値）で確かめ、宣言の diff は 0 件だった。

### 資源（lighting-presets）

| 項目 | 値 |
|---|---|
| 足したライト | 8 灯（床のライト 6・マイクスポット 2）。すべて `ShadowType` None、mesh なし |
| 実際のライト（`FrooxEngine.Light`） | 6 → 14 灯。6 で点くのは 12 灯（今の 6・床のライト 6）、7 で点くのは 8 灯（今の 6 は白の約 6%・マイクスポット 2）。0〜4 で点くのは今の 6 灯だけで、5 は消灯 |
| 宣言 | `rig.json` に Slot 10・Component 12、`show.json` に Slot 6・Component 20、マイクスタンドに Component 2（`Grabbable`・`BoxCollider`）。`resoloop validate` の数は Slot 678 → 694、Component 1018 → 1052 |
| ProtoFlux | `Lighting` 755 → 823 ノード（+68）、`ScreenDrive` 197 → 203（+6）、`Init` 50 のまま。`Lighting` が評価する Drive は 25 → 27 |
| mesh・テクスチャ | 増えていない |
| Meshy | 使っていない。消費 0 |

- 足した 8 灯は、黒を出すときも `Enabled` true のまま。描画の負荷は測っていない（子キー `finish`（#18））

### 確かめていないこと（lighting-presets）

- **実機でつかむこと:** ResoniteLink ではつかめないので、`NoCollision` の collider でつかめるか、離すと `Props` の下に戻って離した場所に残るか、つかんで動かしたときに 7 の光が付いてくるか、離した後の diff が 0 件かは、確かめていない（利用者の実機の確認の予定）。マイクスタンドの位置の書き換え（`slot set`）で、光が付いてくることと diff 0 件は確かめた
- **つかんでいる間の diff・apply:** つかむと Slot の親が手の側の Slot に移る。resoloop の README では、key のある Slot の親の違いを `relocate`（ID を保ったまま宣言の親へ移す）として扱うので、つかんでいる間に apply すると、手から `Props` の下へ戻される見込み。diff・apply は、誰もつかんでいないときに行う。宣言に `runtimeRelocatable` は付けていない
- **2 人以上での見え方と、保存して開き直したとき:** 2 人でつかんだときの位置と光の追従、途中で入ったユーザーの見え方、保存して開き直した後のマイクスタンドの位置（apply の管理の外）と宣言の diff。確かめたのは 1 人（このセッションのホスト）での値と撮影だけ
- **観戦の役割:** Spectator の許可リストが空なので、観戦の役割の人はつかめない見込み
- **root の `scale`:** `managedFields` は `scale` だけだが、root は `scale` を宣言していない。大きさが 1 以外になったときの resoloop の扱いは確かめていない（`Scalable` false なので、つかんで大きさを変えることはできない見込み）
- **`SpotAngle` の意味:** 全角か半角かは、[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「確かめていないこと（round-rig）」と同じく確かめていない。床のライトの 80 と、マイクスポットの 10（マイクの先端が円錐に入る計算）は、全角として決めた
- **マイクスポットの `Up`:** `LookAt` の `Up` は型の既定の (0, 1, 0) のまま。マイクスタンドの原点が灯の真下（灯は y 21.2・(±5.694, 21.2504) で、真下は中心から 22.0 m のステージの北の床の上）か真上に来ると、向く方向が `Up` と平行になり、向きが定まらない。南に置いていたときの 4 か所（(0, 0, 30) を含む）と、北へ移した後の 2 か所の確かめでは、どれも 0.005° 以内で原点を向いた。真下・真上では試していない
- **マイクの先端と円錐の縁:** スポットは原点（床）を狙うので、マイクの先端は円錐の軸から外れる。ステージの床（y 1.8、中心から 25 m 以内）に立てて置いたときは、どの位置・向きでも、先端（頭の網の球）は軸から約 2.7° 以内（中心で最大 2.67°、上端で最大 2.74°）で、半角 5° の円錐に入る（計算値。0.25 m・15° 刻みで調べた最大。灯の真下の 0.3 m 以内は除く。計算のスクリプトは Git に入れていない）。北へ移した後に計算し直した。灯の並びは南のときを中心のまわりに 180° 回した形なので、同じ計算で南の位置も同じ最大になる（南のときに書いた「約 2.8° 以内」は、この範囲を含む）。宣言の位置だけの値（中心 2.66°・上端 2.73°）は、上の「足したライトと受け口（lighting-presets）」の「狙う点はマイクスタンドの原点（床）」。いちばん縁に近いのは、灯から斜めに見下ろす位置。床から離して灯に近づけたとき（つかんで持ち上げたとき）や、マイクスタンドを傾けたときは、灯からの距離に対して先端と原点の差が大きくなり、先端が円錐の縁に近づき、外れる見込み。その場合は計算でも撮影でも確かめていない
- **マイクの前に立った人の顔の見え方:** 北の灯が、北を向いて立つ人の顔に当たることは、計算（顔の位置は軸から 3.16°、顔の面への入射角 50°）と、北から撮った `lighting-view-mic-front` の、マイクスタンドとモニターの北の面が照らされた画像からの判断。アバターを立たせて撮ってはいない（利用者の実機の確認の予定）
- **`Init` の範囲外の書き戻し:** 上の「範囲と範囲外（lighting-presets）」。`Lighting`・`ScreenDrive` が範囲外を 0 として表示することだけを確かめた
- **「ゆっくりした明滅」の 3 行の見え方:** 撮影の画像で読めることだけを確かめた。VR での見え方は、利用者の実機の確認で尋ねる
- **負荷:** 足した 8 灯（使わないプリセットでも `Enabled` true）と、`Lighting` の +68 ノードの負荷は測っていない（変わったこと: `finish`（#18）の利用者の確認 1 で、プリセット「虹色の追いかけ」と観客の揺れを動かした状態の重さは問題なしとの答え。フレーム時間は測っていない。[仕上げの確認（finish）](#仕上げの確認finish)）

### 後の子に持ち越すこと（lighting-presets）

後の子が使う値は、上の「後の子が使う値（lighting-presets）」の表にある。

- **`portable-panel`（#34）:** 選択肢は 8 つ（0〜7）。ラベルは客電・暖色・寒色・虹色の／追いかけ・ゆっくりした／明滅・暗転・全体照明・マイク／スポット（`show.json` の `preset-<n>-label-text`）。操作卓のパネルでは 1 行に 8 つで、面の幅は約 113 単位（ラベルの内側 101）。足した 2 つのラベルの余裕は小さい（「全体照明」の 4 文字で約 16 単位）ので、面を狭めるときやラベルを変えるときは、撮影で測り直す。「ゆっくりした明滅」は 3 行に折り返す（上の「パネル（lighting-presets）」）
- **`show-sync`（#17）:**
  - 2 人でのつかみと光の追従の同期、保存して開き直した後のマイクスタンドの位置と宣言の diff 0 件（上の「確かめていないこと（lighting-presets）」）（利用者の確認を待つ: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「利用者に確かめてほしいこと（show-sync）」）
  - 範囲外の `show-preset` の表示と `Init` の書き戻し: 範囲外（たとえば 8 か −1）を書いて、プリセット 0 として写ることを見てから保存し、開き直して 0 に戻ることを確かめる。`Init` の `Preset > 7` の書き戻しは、一度も動かしていない（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)で、9 を書いてプリセット 0 として写ること（受け口の値と、2 つのパネルで選択肢が選ばれないこと）を実機で確かめた。保存はしていない。`Init` の書き戻しは、保存して開き直す確認と一緒に行う（利用者の確認を待つ））
  - diff・apply を、誰もマイクスタンドをつかんでいないときに行うこと（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の diff は、`relocate` が出ない状態で行った。apply はしていない）
- **`show-crowd` の続き（担当の子は未定）:** 6・7 のペンライトの色と動き。今は `Crowd.pg` の範囲が `> 5` のままで、プリセット 0 と同じ
- **`finish`（#18）:** 足したライト 8 灯の描画の負荷（黒のときも `Enabled` true）と、`Lighting` の 823 ノードの負荷。照明のプリセットの切り替えに選択の待ちが無いこと（[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「後の子に持ち越すこと（show-screens）」の `finish`）は、6・7 を足しても同じ
- **直す子が決まっていないもの:**
  - `preset-4` のラベルの折り返し: 直すなら、`preset-4-label-text` の `Content` を「ゆっくり／した明滅」にする 1 値の変更（利用者の実機の確認で見え方を尋ねてから決める）（変わったこと: `finish`（#18）の利用者の確認 4 で、3 行の折り返しは読みにくくないとの答えだったので、直していない。[仕上げの確認（finish）](#仕上げの確認finish)）
  - マイクスポットの狙う高さ: 原点（床）を狙う。マイクの先端を狙うなら、マイクスタンドの prototype に子の Slot を足して `Target` にするか、Flux で向ける
  - 実機の `LookAt.TargetPoint` に残った (0, 1, 0): `Target` があるあいだは効かないので、直していない
  - `flux/Lighting.pg` の、正方形のトラスのときのコメント（[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「後の子に持ち越すこと（round-rig）」）: この子でも直していない（変わったこと: `finish`（#18）で直した。[仕上げの確認（finish）](#仕上げの確認finish)の「プリセット 4 の向き（finish）」）
  - 元の位置へ戻す操作: 足していない。要るなら後の子で足す

## 警備ドローン（drones）

警備ドローンを 4 台から 16 台にし、アリーナの観客の上を、台ごとに違う経路でゆっくり飛ばした。16 台は 4 つの群（外周・内周・8 の字・波の周回）に 4 台ずつ分け、全台を同じ式で、群と台ごとに違う定数で動かす。位置と向きは、ProtoFlux（`flux/Drones.pg`、module `Drones`）がワールドの時刻から各ユーザーの手元で計算し、`Props` の下の受け口を通してドローンの Slot を駆動する。モデルは bundle `security-drone-v1` のままで、Meshy は使っていない。

- **宣言で変えたもの:** `content/megastage/props.json`（`security-drone-ne・se・sw・nw` の 4 行を消し、同じ場所に `security-drone-0`〜`15` の 16 行を足した。`Props` の最後の子に、受け口をまとめる Slot `drone-drivers` を足した）、`content/megastage/bundles/security-drone-v1/fragment.json`（`scripts/bundle_fragment.py` の既存の引数 `--root-unmanaged` で作り直した）、`content/main.json` の `cameras`（`drones-view` を 1 つ足した）
- **ProtoFlux で変えたもの:** `flux/Drones.pg`（新しく作った）、`flux/resoloop.flux.json`（`drones` の行を足した）
- **変えていないもの:** `flux/Init.pg`・`Lighting.pg`・`ScreenDrive.pg`・`Crowd.pg` と manifest のほかの行、`props.json` のほかの機材の行、`rig.json`・`stage.json`・`venue.json`・`screens.json`・`show.json`、`security-drone-v1` の mesh・テクスチャ・`model.apply.json`・`report.json`、`scripts/bundle_fragment.py`、既存のカメラ、`limits`
- 角度 θ は北（+Z）から東（+X）へ測り（ほかの節の φ と同じ測り方）、位置は (r sin θ, y, r cos θ)、回転は [x, y, z, w]。θ が増えると、上から見て時計回りに進む。t はワールドの時刻（秒）
- `Props` の位置・回転・倍率は、原点・回転なし・1 のまま（反映の前に inspect で確かめた）なので、`Props` の座標はワールドの座標と同じ。下の値はどれもワールドの座標

### 後の子が使う値（drones）

子キー `show-sync`（#17）・`finish`（#18）と、会場の上に物を置く子が使う。

| 項目 | 値 |
|---|---|
| ドローンの Slot | key `security-drone-<n>`（`n` は 0〜15）、名前 `Security drone <n>`。`Props` の下。prototype `security-drone`（含める断片は `bundles/security-drone-v1/fragment.json`）で、root に `FrooxEngine.ObjectRoot`（`security-drone-<n>-root`）、その下に mesh の Slot（名前 `SecurityDrone`）が 1 つ |
| 管理の外の値 | root の位置と回転。root の `managedFields` は `scale` だけで、apply は位置と回転を書かない。`$with` の `position`・`rotation` は経路の t = 0 の値で、新しく作るときの値になる |
| 受け口をまとめる Slot | key `drone-drivers`（名前 `Drone drivers`）。`Props` の最後の子 |
| 位置の受け口 | `$member:drone-pos-<n>.Value`。Component `drone-pos-<n>`（`[FrooxEngine]FrooxEngine.ValueMultiDriver<float3>`）を、`drone-drivers` の子の Slot `drone-pos-<n>-slot`（名前 `Drone pos <n>`）に 1 つずつ置いた。`Drives`（`fields`）は `$slot-member:security-drone-<n>.Position` の 1 つ。`Value` は `initialFields`（t = 0 の位置）。子の Slot に分けた理由は下の「決めたこと（drones）」 |
| 向きの受け口 | `$member:drone-rot-<n>.Value`。Component `drone-rot-<n>`（`[FrooxEngine]FrooxEngine.ValueMultiDriver<floatQ>`）を、`drone-drivers` の子の Slot `drone-rot-<n>-slot`（名前 `Drone rot <n>`）に 1 つずつ置いた。`Drives` は `$slot-member:security-drone-<n>.Rotation` の 1 つ。`Value` は `initialFields`（t = 0 の向き）。子の Slot に分けた理由は位置の受け口と同じ |
| モジュール | manifest の行 `drones`（`source` `Drones.pg`、`module` `Drones`）。入力は無い。出力は `Pos0`〜`Pos15`（float3）と `Rot0`〜`Rot15`（floatQ）。bindings は 32 個で、`Pos<n>` が `$member:drone-pos-<n>.Value` を、`Rot<n>` が `$member:drone-rot-<n>.Value` を、`mode` `drive` で駆動する。この 32 個の `Value` は `Drones` だけが駆動する |
| 飛ぶ範囲 | 下の表。16 台をまとめると、中心から 38〜58 m、y 11.5〜23.5（アリーナの床は y 0） |
| カメラ | `drones-view`（下の「反映と撮影（drones）」） |

| 群 | 台（`n`） | 中心からの距離 | 高さ（y） | 動き方 |
|---|---|---|---|---|
| 外周 | 0〜3 | 58 m | 14〜16 | 時計回りに周る |
| 内周 | 4〜7 | 38 m | 11.5〜13.5 | 反時計回りに周る |
| 8 の字 | 8〜11 | 44〜52 m | 17.2〜18.8 | その場で 8 の字を描く（θ は θc ± 11.94°） |
| 波の周回 | 12〜15 | 43〜53 m | 21.5〜23.5 | 半径を揺らしながら時計回りに周る |

- 範囲は、t 0〜3600 秒を 0.05 秒ごとに計算した値（下の「数値の確かめ（drones）」）

### 経路（drones）

全台を同じ式で書く（`flux/Drones.pg` の冒頭のコメントと同じ式）。

- u = Ω t + u0
- θ = θc + ω t + B sin u
- r = R + A sin(m u + ψ)
- y = H + C sin(ν t + χ)
- 位置 = (r sin θ, y, r cos θ)

k は群の中の番号。R・A・H・C は m、B・ψ・u0・χ は rad、Ω・ω・ν は rad/s、θc は度。

| n | 経路 | R | A | m | ψ | B | Ω | ω | θc | u0 | H | C | ν | χ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0〜3（k = n） | 外周（時計回り） | 58 | 0 | 1 | 0 | 0 | 0 | 3.0 / 58 | 45° + 90°k | 0 | 15.0 | 1.0 | 2π / 20 | k π / 2 |
| 4〜7（k = n − 4） | 内周（反時計回り） | 38 | 0 | 1 | 0 | 0 | 0 | −2.5 / 38 | 90°k | 0 | 12.5 | 1.0 | 2π / 16 | k π / 2 + π / 4 |
| 8〜11（k = n − 8） | 8 の字（その場） | 48 | 4 | 2 | 0 | 10 / 48 | 0.2 | 0 | 90°k | k π / 2 | 18.0 | 0.8 | 2π / 25 | k π / 2 |
| 12〜15（k = n − 12） | 波の周回（時計回り） | 48 | 5 | 1 | 0 | 0 | 4ω | 2.0 / 48 | 90°k + 45° | 4 θc（rad） | 22.5 | 1.0 | 2π / 18 | k π / 2 + π / 4 |

- 外周と内周は、半径を変えずに一定の速さで周る。周る向きは互いに逆
- 8 の字は、θ が θc ± 11.94°（弧で ±10 m）を往復する間に r が 2 回揺れる形。水平の速さが 0 になる瞬間は無い（下の速さの表）
- 波の周回は、1 周の間に半径が 4 回膨らむ花の形。u0 = 4 θc なので u = 4 θ になり、4 台は同じ曲線の上を 90° ずつ離れて飛ぶ
- 高さの帯は、内周 11.5〜13.5、外周 14〜16、8 の字 17.2〜18.8、波 21.5〜23.5。上から見て重なる 8 の字（中心から 44〜52 m）と波（43〜53 m）は、上下に 2.7 m 以上離れる
- 周期（式から求めた計算値）: 外周の 1 周は 121.47 秒、内周の 1 周は 95.50 秒、8 の字の 1 往復は 31.42 秒、波の 1 周は 150.80 秒（膨らみは 37.70 秒ごと）。上下の揺れは、外周 20 秒、内周 16 秒、8 の字 25 秒、波 18 秒
- 値は、下の「数値の確かめ（drones）」の基準をすべて満たしたので、設計のまま変えていない

速さ（t 0〜3600 秒を 0.05 秒ごとに計算した値。最大は下の「数値の確かめ（drones）」の計算の値で、最小はこの節を書くときに同じ式で計算した）:

| 群 | 水平の速さ | 上下の速さの最大 |
|---|---|---|
| 外周（0〜3） | 3.0 m/s（一定） | 0.3142 m/s |
| 内周（4〜7） | 2.5 m/s（一定） | 0.3927 m/s |
| 8 の字（8〜11） | 1.1899〜2.5674 m/s | 0.2011 m/s |
| 波の周回（12〜15） | 1.7917〜2.2274 m/s | 0.3491 m/s |

### 向き（drones）

- Y 軸まわりの回転だけで、傾けない。ドローンの前（カメラの側、−Z。[後の子が使う名前と値](#後の子が使う名前と値)の表の「正面の向き」）を、水平の速度の向きへ向ける
- 速度は、上の経路の式の微分から求める（差分では近似しない）: ṙ = A m Ω cos(m u + ψ)、θ̇ = ω + B Ω cos u、速度 v = ṙ (sin θ, cos θ) + r θ̇ (cos θ, −sin θ)
- `Drones.pg` での求め方: 角 a = atan2(−vx, −vz)（`Atan2_Float`）を求め、回転を [0, sin(a/2), 0, cos(a/2)] にする。Y 軸まわりに a 回すと −Z は (−sin a, −cos a) へ移るので、−Z が速度の向きになる。積の定数（A m Ω と B Ω）は 1 つの定数にまとめて書いた
- 回転の向きの決まり（Y 軸まわりに a 回すと +Z が (sin a, cos a) へ移る）は、マイクスタンドの記録（回転は yaw −90°、頭の局所 (−0.17, 1.557, 0) が世界でおよそ (0, 3.36, 5.83)。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「つかめるマイクスタンド（lighting-presets）」）と照らして確かめた
- 水平の速さはどの経路でも 0 にならない（最小は 8 の字の 1.19 m/s）ので、a は常に決まる。a = ±π をまたぐと四元数の符号が変わるが、同じ回転
- t = 0 の値（`props.json` の `$with` の `position`・`rotation` と、受け口の `initialFields` の `Value`）は同じ式で計算し、位置は小数 4 桁、四元数は小数 8 桁に丸めた。`security-drone-5` の t = 0 の向きは yaw 180° で、w が 0 に丸まるので、y の符号を正にそろえて [0, 1.0, 0, 0] にした（[0, −1, 0, 0] と同じ回転）。`Value` は `initialFields` なので、Flux が逆の符号を出しても diff には出ない
- 実機の読み取りでは、Y 軸以外の回転（傾き）は 0 だった（下の「反映と撮影（drones）」）

### ProtoFlux（drones）

manifest `flux/resoloop.flux.json` の行 `drones`（`source` `Drones.pg`、`module` `Drones`）。`KisarazuMegaStage` の直下に Slot `Drones` として置かれる。`flux build` で 1073 ノード。

| name | source | 入口 | 処理するユーザー | 値の種類 |
|---|---|---|---|---|
| `drones` | `Drones.pg`（module `Drones`） | 無い（データフローだけ。出力の Drive が消費者） | 各ユーザーが手元で評価する | 入力は無い。出力 32 個は Drive。Local・Store・impulse は無く、同期する値には書かない |

- 時刻は `WorldTimeFloat`（秒。`Lighting.pg` と同じ）。`LocalUpdate` などの更新の node は使っていない
- 16 のブロック: 1 台に 1 つ、同じ形のブロックを 16 個並べた。違うのは台の番号と上の表の定数だけ。外周と内周は A・B・Ω が 0 でも、同じ形のまま `0.0 * Sin_Float(…)` などのノードを残した。計算の仕方を変えるときは 16 個とも同じように直し、経路を変えるときはその台の定数と冒頭のコメントの表を直す（`Drones.pg` の冒頭のコメント）。経路の値を変えたときは、`props.json` の t = 0 の値（ドローンの `$with` の `position`・`rotation` と、受け口の `initialFields` の `Value`。2 つは同じ値）と、この節の「経路（drones）」の表・速さ・周期も同じ式で直す。`initialFields` と管理の外の値は diff が比べないので、直し忘れても validate・diff・`flux check` はエラーを出さず、Flux が動く前（開いた直後や、`Drones` のモジュールが無いとき）のドローンは古い経路の t = 0 の位置に止まる。ブロックの数は 16 から変えない
- モジュールの名前: [照明の演出（show-lighting）](#照明の演出show-lighting)の「ProtoFlux」の決まりのとおり、`KisarazuMegaStage` の直下に `Drones` という名前の Slot を宣言で足さない（`deploy-manifest` は、deploy の記録が無いモジュールのとき、同じ名前の直下の子を置き換えて消す）。Flux-SDK はファイル名とモジュールの名前が同じことを求めるので、ファイル名も `Drones.pg` にした。最初の deploy の前に、直下の子が 29 個で、`Drones` という名前の子が無いことを hierarchy で確かめた
- 1 つの member を駆動するモジュールは 1 つだけ。`drone-pos-<n>`・`drone-rot-<n>` の `Value` は `Drones` だけが駆動し、`Drones` はほかのモジュールの受け口を駆動しない
- `flux validate-manifest` は ok（`init` port 5・binding 5、`lighting` 29・29、`screens` 17・17、`crowd` 15・15、`drones` 32・32）。`flux check flux/Drones.pg --project flux` は診断 0
- 最初の deploy（宣言の apply の後）: `drones` が `create`（理由「module has no deploy state」。`moduleSlotIdBefore` は無い）、`init`・`lighting`・`screens`・`crowd` は `no-op`（理由「source and transitive dependency hashes match deploy state」。モジュールの Slot の ID は前と後で同じ）。bindings 32 個は、すべて drive・member に解決され、型は float3 が 16 個、floatQ が 16 個
- 最初の deploy の後: `KisarazuMegaStage` の直下は 30 個になり、増えたのは `Drones` だけで、消えた子は無い（hierarchy）。`Drones` の Slot の直下は 1075 個（ノード 1073 と `Assets: Heap`・`Assets: Templates`）。モジュールの下の Component 1209 個は、すべて `Enabled` true。Slot 1078 個のうち、非アクティブなのは `Assets: Templates` の 1 つだけで、`Crowd` のモジュールと同じ形。Drive の参照 32 個の先は、deploy の結果の binding の `targetId` 32 個と全部一致した（inspect）
- コメントだけを直した後の deploy（2 回。この節の見出しを指すように `Drones.pg` の冒頭のコメントの参照先を直したときと、最後の全体レビューの指摘で冒頭のコメントを直したとき）: 2 回とも `drones` だけが `update`（理由「source or transitive dependency changed」）で、ほかの 4 つは `no-op`。ノード数は 1073 のまま。変えた行がコメントだけであることは `git diff` で確かめた

### 断片の作り直し方（drones）

`security-drone-v1` を書き出し直したときは、[ステージの機材（Meshy、`<id>-v1`）](#ステージの機材meshyid-v1)の「作り方」の手順 3 の後に、studio worktree の root で次のコマンドを実行して断片を作り直す。

```bash
uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/security-drone-v1 \
    --prefix security-drone --prototype --relative-report \
    --root-unmanaged position --root-unmanaged rotation
```

- `--root-unmanaged` は lighting-presets で足した引数（説明は[つかめるマイクスタンド（lighting-presets）](#つかめるマイクスタンドlighting-presets)）。2 つとも渡すと、prototype の root の `managedFields` が `scale` だけになる。Component は足していない
- 同じ出力になることの確かめ方: 作り直す前に、今の引数（手順 3 の `security-drone` の行と同じ形。`--root-unmanaged` なし）で作り直し、`git status --porcelain` が空で、`fragment.json`・`report.json` の sha256 が HEAD の blob と同じであることを確かめた（ファイルの更新時刻は変わったので、スクリプトが書いたうえで同じバイト列）。その後に `--root-unmanaged position --root-unmanaged rotation` を足して作り直すと、`git diff` は `fragment.json` の prototype の root に `managedFields`（`scale` だけ）を足した所だけで、`report.json` は変わらなかった
- 手順 3 の行のまま実行すると、root の `managedFields` が消え、受け口が駆動する位置と回転を宣言が管理する形に戻る。その場合は、diff に毎回更新が出て、apply は値を戻せない見込み（[照明の演出（show-lighting）](#照明の演出show-lighting)の「駆動と宣言の管理」）

### 数値の確かめ（drones）

経路の式で 16 台の位置と速度を、t 0〜3600 秒を 0.05 秒ごと（72,001 時刻）に計算した（計算のスクリプトは Git に入れていない）。物は、宣言の位置と回転で置いた bundle の mesh の頂点（トラス・ビジョンの枠と画像の面・ラインアレイ・ほかの機材・会場の物）と、ムービングライト 32 台の部品と、光の筋の円錐。距離はドローンの中心から測った 3 次元の距離で、どれも計算値。

| 項目 | 最悪の値 | 台・時刻（秒） | 基準 |
|---|---|---|---|
| ステージの上の目の位置（y 3.4、中心から 25 m 以内の円板）からの距離 | 最小 15.317 m | 台 4、t 170.0 | 5.0 m 以上 |
| トラス（リングと支柱）の mesh | 最小 14.1181 m | 台 5、t 851.35 | 3.0 m 以上 |
| ムービングライト（Yoke と Head が回れる範囲のどの向きでも） | 下限 15.4381 m（すべての時刻で、根元までの距離から部品の届く範囲 1.0839 m を引いた値）。いちばん近い時刻では、β −180°〜180°・φ −55°〜80° を 5° ごとに動かした部品の頂点まで 15.7647 m（`movinghead-29`） | 台 5、t 3566.0 | 3.0 m 以上 |
| ラインアレイの mesh | 最小 14.3295 m（`line-array-2`） | 台 5、t 1422.0 | 3.0 m 以上 |
| ビジョンの枠と画像の面の mesh | 最小 13.9466 m | 台 15、t 348.75 | 3.0 m 以上 |
| ほかの機材の mesh | 最小 15.9384 m（`subwoofer-0`） | 台 6、t 2434.0 | 3.0 m 以上 |
| （参考）会場の物（観客・下段スタンド・パノラマ・ロープ）の mesh | 最小 9.0168 m（観客のペンライト `penlight-w-2`） | 台 7、t 3342.0 | 基準にしていない |
| 光の筋（プリセット 0〜7、32 本の円錐の面） | 最小 5.51 m（プリセット 0、`movinghead-5`） | 台 5、t 486.0 | 2.0 m 以上 |
| ドローンどうしの中心の距離 | 最小 2.8033 m | 台 8 と 12、t 282.05 | 2.5 m 以上 |
| アリーナの床からの高さ | 最小 11.5 m | 台 4、t 10.0 | 10 m 以上 |
| 水平の速さ | 最大 3.0 m/s | 外周（台 0〜3。いつも 3.0） | 3.0 m/s 以下（上限と等しい） |
| 上下の速さ | 最大 0.3927 m/s | 台 4、t 6.0 | 0.5 m/s 以下 |
| ステージの上の目の位置（y 3.4、1 m 間隔の格子の 1961 点）から見た角速度 | 最大 9.3517°/s | 台 4、t 2698.0、目の点 (−25, 3.4, 0) | 15°/s 以下 |

- すべての基準を満たした。上の「経路（drones）」の値は、設計のまま変えていない
- 計算した t は 0〜3600 秒で、撮影のときのワールドの時刻（約 125,300 秒）より短い。台どうし（8 の字と波は上下に 2.7 m 以上）・目の円板・ビジョンの枠・角速度は、高さの帯と半径の範囲から t に依らない下限が出るので、3600 秒より後でも基準を満たす（計算値。台どうしは、ほかの群の組が水平に 5 m 以上、同じ群の中が約 48 m 以上離れる。目の円板からは、中心から 38 m 以上・y 11.5 以上から 15.317 m 以上。ビジョンの枠からは、いちばん近い波の群（中心から 43 m 以上・y 23.5 以下）から 13.946 m 以上。角速度は、群ごとの速さの最大を目の円板からの距離の最小で割った値で、最大は内周（水平と上下を合わせて 2.53 m/s 以下、15.317 m 以上）の 9.47°/s 以下）。光の筋・ムービングライト・機材などのほかの項目の最小は、0〜3600 秒の標本の値
- 「ほかの機材」は、`props.json` の機材のうち、ラインアレイとドローンを除いたもの（近距離用のスピーカー・演出機・操作卓など）

光の筋の模型:

- 円錐は、ムービングライトの根元から次の順に変換をつないで置いた: 根元（宣言の位置と回転）→ Yoke（(0, 0.23, 0)、回転 [0, sin(β/2), 0, cos(β/2)]）→ Head（(−6.3567e−5, 0.40061259, −0.01311028)、回転 [sin(φ/2), 0, 0, cos(φ/2)]）→ Beam（(0.0001, 0.1365, −0.3971)、回転 [−0.61658787, 0, 0.00214027, 0.78728319]）。円錐は Beam の +Y の向きに、レンズ（Beam の原点）から 26.5 m 伸び、半径は 0.09 m から 1.2 m（`beam-mesh`。蓋は無い）
- β・φ は `flux/Lighting.pg` の各プリセットの式（位相 p = i mod 8）。動くプリセットは 1 周期を 0.05 秒ごとに置いた（2 は 12 秒で 240 時刻、3 は 8 秒で 160 時刻）。6・7 はプリセット 5 と同じ向き
- 模型の確かめ: 既定の向き（β 0、φ 31°）で、レンズは y 20.4679・中心から 23.2168 m、向きは 44.86° 下で、床（y 1.8）の中心から 4.4615 m・レンズから 26.463 m に当たる。プリセット 0 では、向きは 53.86° 下で、アリーナの床（y 0）の中心から 38.6464 m・レンズから 25.2959 m に当たる。プリセット 4 では、床（y 1.8）の中心から 21.4833 m に当たる（変わったこと: `finish`（#18）でプリセット 4 を φ = +76° にし、同じ模型で床の中心から 23.48 m に当たる。[仕上げの確認（finish）](#仕上げの確認finish)の「プリセット 4 の向き（finish）」）。どれも[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「光の筋の長さとプリセットの当たる点」の値（4.46 m・26.463 m、38.65 m・25.30 m、21.48 m）と合う
- 安全側の扱い: すべてのプリセット・すべての光の時刻の円錐と、すべてのドローンの時刻を組み合わせて最小を取った（実際に同時に起きる組み合わせより厳しい）
- プリセット 0（外向き）は、32 本とも正確な距離を求めた（最小 5.51 m）。プリセット 1〜7 は、水平の下限（ドローンの、会場の中心からの水平の距離の最小から、円錐の面の点の、会場の中心からの水平の距離の最大を引いた値。3 次元の距離はこれより小さくならない）だけで判定し、どれも 14.43 m 以上（1 は 14.67 m、2 は 14.81 m、3 は 14.50 m、4 は 14.43 m、5〜7 は 14.69 m）。正確な距離は求めていない（変わったこと: `finish`（#18）でプリセット 4 を φ = +76° にし、4 の水平の下限は 13.34 m になった（円錐の面の、中心からの水平の距離の最大が 24.66 m。計算値）。基準の 2.0 m 以上を満たす。[仕上げの確認（finish）](#仕上げの確認finish)の「プリセット 4 の向き（finish）」）

### 反映と撮影（drones）

手順: 宣言を先に apply して受け口（`props.json` の `drone-drivers`）を作り、その後に Flux を deploy する（binding の target が解決できるように）。

1. 宣言: `studio_worktree.py run` の `--mode diff` で期待どおりかを見て、`--mode apply` で反映し、もう一度 `--mode diff` で 0 件を確かめる。4 台を消すので、diff と apply に `--prune --yes` を付けた
2. Flux: studio worktree の root で `resoloop flux validate-manifest flux/resoloop.flux.json --json`、`resoloop flux check flux/Drones.pg --project flux --json`、`resoloop flux deploy-manifest flux/resoloop.flux.json --url <URL> --json`

反映の前の確かめ: `Props` は位置 [0, 0, 0]・回転 [0, 0, 0, 1]・倍率 [1, 1, 1]（inspect）。`KisarazuMegaStage` の直下は 29 個で、`Drones` は無い（hierarchy）。

宣言の diff と apply（すべて `Root/KisarazuMegaStage/Props/` の下。期待したパスの集合と一致し、期待の外の変更は出なかった）:

| 変更 | apply の前の diff | apply | apply の後の diff |
|---|---|---|---|
| ドローンと受け口（`props.json`・`fragment.json`。`--prune --yes`） | 作成 161（Slot 65・Component 96）、削除 4（Slot `Security drone NE`・`SE`・`SW`・`NW`。中身ごと）。更新・名前の変更・asset の変更 0、警告 0、変更なし 1952 | Slot 65・Component 96 を作り、prune で Slot 4 を消した。更新 0 | 0 件（変更なし 2113） |

- 作成の内訳: Slot は、`Security drone <n>` とその子の `SecurityDrone` の 32、`Drone drivers` の 1、`Drone pos <n>`・`Drone rot <n>` の 32。Component は、ドローンごとに `security-drone-<n>-root`（`ObjectRoot`）・`AI_GeneratedContent`・`StaticMesh`・`MeshRenderer` の 4 個 × 16 と、受け口 32
- inspect: 作った Component 96 個の `Enabled` はすべて true。16 台の位置は宣言と同じ（差の最大 0）、回転の差の最大は 7.0e−8（float の丸め）、倍率は [1, 1, 1]。受け口 32 個の `Value` と宣言の差の最大は 3.0e−8。`Drives` の要素はどれも 1 つで、対応するドローンの Slot の `Position`・`Rotation` の member を指す
- 管理の外の確かめ（Flux を反映する前）: `drone-pos-3` の `Value` を `resoloop component set` で一時的に y 14 → 16 にすると、`Security drone 3` が (−41.0122, 16, 41.0122) へ動き、`Security drone 2` は変わらなかった。この状態の diff は 0 件。その後に宣言の `initialFields` の値へ戻し、observe と inspect で戻ったことを確かめた（diff 0 件、変更なし 2113）。一時的に書いたのは、この `Value` だけ

Flux の deploy は上の「ProtoFlux（drones）」。

実機の読み取り（最初の deploy の後、約 22 秒あけて 2 回）: 1 回の読み取りは、`$slot:drone-drivers` の inspect（`--depth 2 --members`。受け口 32 個を同時に読む）、`$member:drone-pos-<n>.Value`・`$member:drone-rot-<n>.Value` の 32 個の observe、`$slot:props` の inspect（ドローンの Slot の位置と回転）。ワールドの時刻は、受け口の inspect の値に経路の式を当てはめて求めた。

| | 1 回目 | 2 回目 |
|---|---|---|
| 当てはめたワールドの時刻 | 125,294.29 秒 | 125,315.95 秒 |
| 受け口の inspect: 経路からの距離の最大・向きの差の最大 | 0.0036 m・0.0008° | 0.0056 m・0.0038° |
| Slot の inspect: 同じ | 0.0032 m・0.0121° | 0.0019 m・0.0013° |
| observe: 経路からの距離の最大 | 0.0052 m | 0.0067 m |
| observe: 向きの差の最大（読んだ時刻を補正した値） | 0.27° | 0.32° |
| 傾き（Y 軸以外の回転） | 0 | 0 |

- どれも経路から 0.05 m 以内、向きは 2° 以内だった
- observe は member を 1 つずつ順に読み、32 個に約 9.6 秒かかる。`drone-pos-<n>` と `drone-rot-<n>` を読んだ時刻がずれるので、補正しない値では向きの差が 2° を超える台がある（最大 3.89°・6.37°）。上の表の値は、`drone-rot-<n>` を読んだ時刻を前後の位置の読み取りの中点と見なして比べた値。向きを確かめるときは、同時に読める受け口の inspect（`--members`）か Slot の inspect を使う
- 2 回の間: 当てはめた時刻の差は 21.657 秒で、壁の時計の差（21.664 秒）と合う。各台の変位は、経路の上の 2 点の距離と、最大 0.0158 m の差で合った

撮影: `resoloop capture` で撮った（画像は `artifacts/drones-<カメラ>-<1|2>.jpg`。Git の追跡外）。カメラは `drones-view`・`center`・`rig-view-arena-s`・`overhead` で、同じカメラの 1 枚目と 2 枚目は約 26 秒離れている。一時的な書き込みはしていない。画像を目で見たほか、当てはめた時刻から撮影の間の各台の軌跡を画像に描き、1 枚目と 2 枚目の差から片方の画像だけで暗くなっている所を拾って、予想の軌跡と照らした。

| カメラ | 1 枚目 | 2 枚目 |
|---|---|---|
| `drones-view` | 枠の中に予想されたのは 4 台（3・5・9・14）。台 5（約 20 m）と台 9 のシルエットがはっきり見える。台 3 は観客席・看板の前、台 14 は光の筋に重なり、見分けられない | 枠の中に 4 台（2・6・9・13）。台 6・9・13 がはっきり見え、どれも予想の軌跡の上にある。台 2 は観客席の前で見分けられない |
| `center` | 予想は 5 台。台 13 のシルエットを確かめた（差で見つけ、拡大で形も見える）。ほかは 8〜12 px で、観客席・看板の前にあり見分けにくい | 予想は 6 台。台 1・2・5・8 を見つけた（台 8 は拡大で形が見える）。台 12・13 は背景の建物の前で見分けにくい |
| `rig-view-arena-s` | 予想は 14 台。台 6・10・12・15 を見つけた。台 10 はスクリーンの輪の画面の手前に重なって写る（3 次元の距離は 13.9 m 以上） | 予想は 15 台。台 7・9・14・15 を見つけた。台 15 は約 39 m 先で大きく写る |
| `overhead` | 高さ 120 m から真下を見るので、ドローンは約 4 px で、目では見分けられない。差では、予想の軌跡の上に 4 px の点が 4 個（台 8・9・12・15） | 同じく目では見分けられない。差では 2 個（台 10・13） |

- 位置が変わったこと: `center`・`rig-view-arena-s`・`drones-view` では、片方の画像にあるシルエットが、もう片方の同じ場所には無い。見えた台は、どれも撮影の間の予想の軌跡の上（0.2〜3.7 px）にあった。司令塔も、`drones-view` の 2 枚目でシルエット 3 台を、`rig-view-arena-s`・`center` で片方の画像にだけあるシルエットを見た
- 重なり: 2 台が 1 つの塊に写った所は無かった。画面の上で前後に重なるもの（台 10 と画面など）はあるが、3 次元の距離は上の「数値の確かめ（drones）」の基準を満たす

カメラ（`content/main.json` の `cameras` に 1 つ足した。既存のカメラは変えていない）:

| 名前 | 位置 | 狙い | 撮るもの |
|---|---|---|---|
| `drones-view` | (16.9706, 3.4, 16.9706) | (48.366, 23.4, 2.3306) | ステージの北東の縁の目の高さから、東の観客席の上を飛ぶドローン |

- `fieldOfView` 60、1280 × 720（横の画角は約 91.5°。計算値）
- 位置は `corner-ne`（(16.971, 3.4, 16.971)）とほぼ同じ所（中心から 24 m・方位 45°）。向きは、外向きの半径の向き（方位 45°）から時計回りに 70° 回した方位 115° で、30° 見上げる。逆の向き（−70°）は、6 m 先の支柱（φ 30°）が写るので避けた
- 枠の中の台数（0.5 秒ごとの計算値）: 最小 1・平均 3.68・最大 4。4 台以上が写るのは時間の 70.6%（3 台以上は約 97%）。外向きの半径の向きのままでは平均 2.8 台で、4 台以上は約 22%。回す角を 60°・75° にすると、4 台以上は約 55%・約 80%
- 入り込みの確かめ（計算値）: 機材・ムービングライト・支柱・リング・ステージの円柱の外接する箱（AABB）のどれにも入っていない。パノラマの背景 `PanoCityN`・`PanoStandN` の AABB には入る（半径 600 m と 114.5 m の半円柱で、AABB が北側の会場全体を含むため。`corner-ne` も同じ）。その mesh までは 576 m と 90.6 m
- 近くの物（計算値）: いちばん近いのは `subwoofer-3` で 3.0277 m。トラスまで 5.8578 m、ビジョンの枠まで 24.0634 m、ドローンの経路まで 16.1743 m 以上

deploy の後の宣言の diff:

- 最初の deploy から約 7 分 40 秒後: 作成・更新・名前の変更・削除 0（変更なし 2113）
- コメントだけを直した後の deploy の後（2 回とも）: 作成・更新・名前の変更・削除 0（変更なし 2113）
- モジュールの Slot と、駆動される受け口の `Value`・ドローンの位置と回転は、diff に出ない

### 資源（drones）

| 項目 | 値 |
|---|---|
| 三角形 | 1 台 14,817（`report.json`）× 16 台 = 237,072。前の 4 台（59,268）より 177,804 増えた。ムービングライト 32 台（664,032）の約 36% |
| 頂点 | 1 台 20,531 × 16 台 = 328,496（前の 4 台は 82,124） |
| 描く単位 | 1 台に材質 1・draw section 1。draw section は 4 から 16 になった |
| テクスチャ | 3 枚（各 1024 × 1024、約 16.0 MiB）を 16 台で共有する。増えていない |
| 宣言 | `resoloop validate content/main.json --json` の数は、Slot 694 → 751（+57。作成 65・削除 8）、Component 1052 → 1120（+68。宣言にある Component で数えると、足したのはドローンごとの 3 個 × 16 と受け口 32 の 80、消したのは 3 個 × 4 の 12。apply で resoloop が足す `AI_GeneratedContent` は宣言に無い）、参照 1067 → 1135（+68）。issues 0。`--strict` も ok。`limits.expandedNodes` は 20000 のままで足りた |
| ProtoFlux | `Drones` 1073 ノード。出力の Drive は 32 個 |
| Meshy | 使っていない。消費 0 |

- 描画の負荷と `Drones` のグラフの負荷は測っていない（子キー `finish`（#18））

### 決めたこと（drones）

- **三角形を減らさない:** 16 台で 237,072（上の「資源（drones）」）。取り込みのスクリプト（`blender/meshy_import.py`）に三角形を減らす引数は無く、この子の担当のファイルでもない。ドローンはアリーナの床から 11.5 m 以上の高さを飛ぶ。負荷の確かめは `finish`（#18）に持ち越した
- **ローターを回さない:** mesh が 1 つで、ローターだけを動かせない。分けるには Blender で mesh を作り直す必要があり、観察できる結果（時間をおいた 2 回の撮影で位置が違うこと）に要らない
- **飛ぶ範囲はアリーナの上:** 設計では中心から 33〜63 m の内とし、経路は 38〜58 m にした。外向きの光の筋はプリセット 0 だけで、53.9° 下へ向かい、アリーナの床の中心から 38.65 m に当たる。プリセット 1〜7 の円錐は、会場の中心から水平に約 23.57 m より内側にある（計算値。ドローンのいちばん内側の 38 m から、上の「数値の確かめ（drones）」の水平の下限 14.43 m を引いた値）（変わったこと: `finish`（#18）でプリセット 4 を φ = +76° にし、プリセット 4 の円錐は約 24.66 m より内側になった（計算値））。スクリーンの枠（r 28.70〜29.50、y 27.00〜53.20）・トラス・ラインアレイ（中心から 24.243 m 以内）より外を飛び、下段スタンド（前の壁は r 70 m）の上は飛ばない。光の筋と物からの距離は、上の「数値の確かめ（drones）」で確かめた
- **観客から見て画像の手前に写ること:** 観客から画像を見る線にかかる所を飛ぶので、観客からはドローンが画像の手前に写ることがある（[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「後の子に持ち越すこと（round-screens）」）。ドローンは 0.9 m で、画像は高さ 25.2 m なので、避けるために飛ぶ範囲を狭めない。`rig-view-arena-s` の撮影でも、台 10 がスクリーンの輪の画面の手前に写った
- **時刻の精度:** `Lighting.pg` と同じ `WorldTimeFloat`（float）を使う。今のワールドの時刻（約 125,300 秒）では、float の刻みは約 0.0078 秒で、外周の 3 m/s で約 0.023 m に当たる。刻みは、131,072 秒（約 36.4 時間）から 0.0156 秒（60 fps の約 1 フレーム）、262,144 秒（約 72.8 時間）から 0.031 秒（約 2 フレーム）、524,288 秒（約 145.6 時間）から 0.0625 秒になる（1,000,000 秒で 0.0625 秒、約 0.19 m）。`Drones.pg` の float の計算を写して外周の台を 60 fps で 2 秒（120 フレーム）計算すると（計算値）、125,300 秒・131,072 秒では動かないフレームは無く、262,144 秒では 56 フレーム、360,000 秒（100 時間）では 67 フレーム、1,000,000 秒では 94 フレームで動かない。1 回の動きは最大 0.085 m（125,300 秒）、0.113 m（131,072〜360,000 秒）、0.227 m（1,000,000 秒）で、角度の計算の float の丸めも加わる。刻みが 60 fps の約 1 フレームになる約 36.4 時間（131,072 秒）から、動きが段になって見え始める見込みで、約 72.8 時間（262,144 秒）からは動かないフレームも出る（上の模擬の計算値。今の時刻でも 1 回の動きは最大 0.085 m で、外周の 3 m/s の 1 フレーム分（約 0.05 m）より大きい）。照明と同じ扱いで、直さない。直すなら double の時刻に替える（`finish`（#18）の候補）
- **受け口を子の Slot に 1 つずつ置いた:** 設計では `drone-drivers` の 1 つの Slot に 32 個を並べる形だったが、validate が `APPLY_COMPONENT_IDENTITY_RISK` の警告を 2 件出した（同じ型の 16 個が 1 つの Slot にあり、再接続や並べ替えの後に key だけでは Component を特定できない）。この文書の決まり（同じ型の Component を 1 つの Slot に 2 つ以上置かない。[材質](#材質)）に合わせ、`venue.json` の `crowd-drives`（[観客の動き（show-crowd）](#観客の動きshow-crowd)）と同じ形で、子の Slot `drone-pos-<n>-slot`・`drone-rot-<n>-slot` に 1 つずつ置いた（司令塔の裁定）。Component の key・型・`Drives`・`initialFields` は設計のままで、bindings に影響しない。分けた後の validate・`--strict`・diff に警告は出ない
- **`overhead` で見分けられないこと:** `overhead` ではドローンが約 4 px で、目では見分けられない。観察できる結果は `rig-view-arena-s`・`center`・`drones-view` で満たし、`overhead` では差の検出で予想の軌跡の上に点がある。既存のカメラは変えない（司令塔の裁定）
- **`drones-view` で 4 台以上が写るのは時間の 70.6%:** 撮影の 2 回とも、予想では枠に 4 台入っていた（目ではっきり見分けられたのは 2 台と 3 台。ほかの台は観客席・看板の前や光の筋に重なる）。配置の形から、いつも 4 台以上にはできない（司令塔の裁定。回す角を 75° にすると約 80%）

### 確かめていないこと（drones）

- **2 人以上での見え方と、保存して開き直したとき:** 各ユーザーが手元でワールドの時刻から計算するので、ワールドの時刻が全員で同じなら、全員に同じ位置に見える見込み。2 人での見え方の一致、途中で入ったユーザーの見え方、保存して開き直した後に `Drones` が残って駆動が続くことと宣言の diff は、確かめていない。確かめたのは 1 人（このセッションのホスト）での値と撮影だけ
- **負荷:** 16 台の描画（三角形 237,072、draw section 16）と、`Drones` のグラフ（1073 ノード・Drive 32 個）の負荷は測っていない
- **光の筋のプリセット 1〜7:** 水平の下限（14.43 m 以上）だけで判定し、正確な距離は求めていない（上の「数値の確かめ（drones）」）（変わったこと: `finish`（#18）でプリセット 4 を φ = +76° にし、下限は 13.34 m 以上になった（計算値））
- **実機の形:** 物からの距離は、宣言と bundle の mesh から計算した。実機の物の形は読んでいない
- **長い時間開いたときの動き:** 上の「決めたこと（drones）」の時刻の精度。撮影と読み取りは、ワールドの時刻が約 125,300 秒（約 34.8 時間）のときに行った。刻みが 0.0156 秒以上になる 131,072 秒（約 36.4 時間）より後の動きは、実機で見ていない
- **見た人の感じ方:** 速さと見かけの角速度は計算の基準の内だが、VR で人が見て、酔いやすさなどを確かめてはいない（利用者の任意の確認）
- **ライブ映像:** ドローンがライブ映像のカメラ 4 台の視野に入って写るかは、確かめていない
- **この子の対象外:** パネルからドローンを止める・速さを変える操作と、ドローンの音・ライトは作っていない（Issue の対象外）

### 後の子に持ち越すこと（drones）

後の子が使う値は、上の「後の子が使う値（drones）」の表にある。

- **`show-sync`（#17）:** 2 人での見え方の一致（ドローンが同じ位置に見えるか）、途中で入ったユーザーの見え方、保存して開き直した後に `Drones` が残って駆動が続くことと、宣言の diff が 0 件であること（上の「確かめていないこと（drones）」）（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「ユーザーごとに計算するもの（show-sync）」に、ワールドの時刻の差 0.1 秒あたりの位置の食い違いを計算値で書いた。2 人での見え方と、保存して開き直したときは、利用者の確認を待つ）
- **`finish`（#18）:**
  - 描画の負荷（三角形 237,072。ムービングライト 32 台の約 36%）と、`Drones` のグラフの負荷（1073 ノード・Drive 32 個）。三角形を減らすなら、減らした mesh の bundle（v2）を作る
  - 時刻の精度: 目安は、262,144 秒（約 72.8 時間）から、60 fps で約半分のフレームでドローンが動かなくなること（上の「決めたこと（drones）」の計算値）。その長さで開いたままにするワールドで、動きが段になって見えるなら、double の時刻に替える
- **会場の上に物を置く・飛ばす子:** 上の「後の子が使う値（drones）」の飛ぶ範囲（中心から 38〜58 m、y 11.5〜23.5）に物を置かない。物を足したときや経路の値を変えたときは、上の「数値の確かめ（drones）」と同じ基準で計算し直す（`Drones.pg` の冒頭のコメント）。経路の値を変えたときは、`props.json` の t = 0 の値（ドローンの `$with` の `position`・`rotation` と、受け口の `initialFields` の `Value`。2 つは同じ値）と、上の「経路（drones）」の表・速さ・周期も同じ式で直す（上の「ProtoFlux（drones）」の 16 のブロック）
- **直す子が決まっていないもの:**
  - `overhead` ではドローンが見分けられない。要るなら、近くから撮るカメラを足す（上の「決めたこと（drones）」）
  - `drones-view` で 4 台以上が写るのは時間の 70.6%。増やすなら、回す角を 75° にする（約 80%）

## 床と段の質感（surfaces）

ステージの床と台・アリーナの床・スロープ・下段スタンドに、素材が分かる繰り返しのテクスチャを貼り、下段スタンドの通路 16 本を客席の段より細かい階段にした（Issue #40、子キー `surfaces`）。テクスチャは Codex、ステージの床と台の mesh と下段スタンドの bundle は Antigravity（Blender）、宣言・反映・撮影とこの節は Claude Code が担当した（担当の分け方は[画像とメッシュの担当](#画像とメッシュの担当)と同じ）。

- **宣言で変えたもの:** `content/megastage/stage.json`（`include` に `stage-surfaces-v1` の断片、`assets` に texture 4 つを足した。材質 `stage-floor-mat`・`stage-base-mat` を明示の宣言に書き直してテクスチャを貼り、`floor`・`stage-base` の見た目を外し、`stage-floor` の下に prototype `stage-surfaces` を置いた）、`content/megastage/venue.json`（`include` の `lower-tiers-v1` を `lower-tiers-v2` に替え、`assets` に texture 6 つを足した。材質 `ground-mat`・`tier-mat`・`stage-ramp-mat` を明示の宣言に書き直してテクスチャを貼り、`tier-nosing-mat`・`tier-glow-mat` を足した。`arena-ground` を明示の宣言に書き直し、`arena-ground-mesh`・`stage-ramp-deck-mesh` に UV のメンバーを足した）、`content/main.json` の `cameras`（3 つ足した）
- **作ったもの:** 画像 `content/megastage/images/surfaces/`（10 枚と `README.md`）、`blender/stage_surfaces.py` と bundle `stage-surfaces-v1`、`blender/tiers.py` の書き直しと bundle `lower-tiers-v2`。bundle `lower-tiers-v1` は `git rm` で消した
- **変えていないもの:** 衝突判定（`floor-cylinder-collider`・`stage-base-cylinder-collider`・`arena-ground-collider`・`stage-ramp-deck-collider`）の key と値、Slot の key（`floor`・`stage-base`・`arena-ground`・`stage-ramp`・`stage-ramp-deck`・`lower-tiers`・`tier-steps`）、材質の key と型（`FrooxEngine.PBS_Metallic`）、`main.json` の `prototypes` と `limits`、`venue.json` の観客・ペンライト・パノラマ・看板・夜空・ロープの行、`blender/crowd_cards.py`、`scripts/bundle_fragment.py`、`props.json`・`rig.json`・`screens.json`・`show.json`・`flux/`、既存のカメラ
- Meshy は使っていない（消費 0）。角度 φ は北（+Z）から東（+X）へ測り、位置は (r sin φ, y, r cos φ)

### テクスチャ（surfaces）

画像は `content/megastage/images/surfaces/` に置いた（作り方・乱数の種・検査の値は、同じ場所の `README.md`）。10 枚ともアルファなしの RGB 8 bit の PNG で、上下左右に継ぎ目なく繰り返せる。色の画像は sRGB、normal は線形で、緑が UV の +Y（上向き）。T は画像 1 枚が覆う面の一辺の長さで、材質の `TextureScale` は (1/T, 1/T)（下の「UV の決まり（surfaces）」）。

| 貼る所 | 材質の key | ファイル（色・normal） | 解像度 | T | `TextureScale` | 作った担当 |
|---|---|---|---|---|---|---|
| ステージの床の上面 | `stage-floor-mat` | `stage-floor-albedo.png`・`stage-floor-normal.png` | 2048 × 2048 | 4 m | [0.25, 0.25] | Codex |
| ステージの台の側面と床のふち | `stage-base-mat` | `stage-base-albedo.png`・`stage-base-normal.png` | 1024 × 1024 | 2 m | [0.5, 0.5] | Codex |
| アリーナの床 | `ground-mat` | `arena-ground-albedo.png`・`arena-ground-normal.png` | 2048 × 2048 | 8 m | [0.125, 0.125] | Codex |
| スロープの板 | `stage-ramp-mat` | `ramp-deck-albedo.png`・`ramp-deck-normal.png` | 1024 × 1024 | 1 m | [1.0, 1.0] | Codex |
| 下段スタンドの段・前の壁・背の壁・通路の階段 | `tier-mat` | `tier-concrete-albedo.png`・`tier-concrete-normal.png` | 1024 × 1024 | 2 m | [0.5, 0.5] | Codex |

- 模様（`README.md` から）: ステージの床は幅 0.25 m・長さ 2 m の黒い床板（板の継ぎ目と薄い擦り傷）。台の側面とふちは 1 × 0.5 m の黒い金属のパネル（四隅のボルトと細い凹み）。アリーナの床は、縦横 4 m ごとの伸縮目地と汚れのある暗いコンクリート。スロープは、約 30 mm の凸を 1 m 四方に 24 × 24 個、向きを交互に並べた灰色の縞鋼板。下段スタンドは、1 m ごとの薄い型枠の跡と細かい気泡のある、わずかに青みのある打ち放しのコンクリート
- 画像の平均の明るさ（sRGB、0〜1）: 床板 0.120、パネル 0.159、アリーナの床 0.134、縞鋼板 0.448、コンクリート 0.135
- 画像を作るスクリプトは Git に入れていない（studio worktree の `assets/local/codex/surfaces/`、追跡外）。作り直しのコマンドは `README.md` にある。Codex が、左右・上下の端の画素差の比（すべて 1.5 以下、最大 1.033）、normal の平坦部（(127.5, 127.5, 255)）と平均の長さ（1.000〜1.001）を確かめ、種 20261204 で作り直して 10 枚の SHA-256 が一致することを確かめた。司令塔も一覧の画像を見て、文字・ロゴと読めるものが無いことを確かめた
- Resonite は取り込むときに画像を webp に変えた（取り込んだ texture の URL は `.webp` の `local://`）。記録だけで、変えていない

**provider の置き方:**

- 材質 1 つにつき、材質の Slot（key `<材質の key>-slot`。prototype `material` のときと同じ key と名前）の子に、provider の Slot を 2 つ置いた: `<名>-albedo-tex-slot`・`<名>-normal-tex-slot`（`<名>` は `stage-floor`・`stage-base`・`arena-ground`・`ramp-deck`・`tier-concrete`。Slot の名前は `Stage floor albedo` など）
- それぞれの Slot に `FrooxEngine.StaticTexture2D` を 1 つ置いた（key `<名>-albedo-tex`・`<名>-normal-tex`）。`URL` は asset `<名>-albedo`・`<名>-normal`（`stage.json` に 4 つ、`venue.json` に 6 つ足した）
- provider の値: `WrapModeU`・`WrapModeV` は `Repeat`、`MipMaps` は true、`IsNormalMap` は normal の 5 つだけ true（色の 5 つは false）
- 材質の `AlbedoTexture` は色の provider、`NormalMap` は normal の provider を指す
- 1 つの Slot に provider を 1 つにしたのは、同じ型の Component を 1 つの Slot に 2 つ以上置かない決まりのため（[材質](#材質)）。`validate` の issues は 0 件

**材質の最終の値:**

| 材質 | `AlbedoColor` | `NormalScale` | `Smoothness` | `Metallic` | 発光 |
|---|---|---|---|---|---|
| `stage-floor-mat` | [1, 1, 1, 1] | 1.0 | 0.1 | 0.0 | なし |
| `stage-base-mat` | [2.5, 2.5, 2.5, 1] | 1.0 | 0.5 | 0.6 | なし |
| `ground-mat` | [1, 1, 1, 1] | 1.0 | 0.1 | 0.0 | なし |
| `stage-ramp-mat` | [1, 1, 1, 1] | 1.0 | 0.4 | 0.6 | `EmissiveColor` [0.08, 0.09, 0.12, 1]（前の値のまま） |
| `tier-mat` | [1, 1, 1, 1] | 1.0 | 0.1 | 0.0 | `EmissiveMap` は色の provider `tier-concrete-albedo-tex`（`AlbedoTexture` と同じ）、`EmissiveColor` [0.8, 0.8, 0.8, 1] |
| `tier-nosing-mat` | [0.32, 0.26, 0.06, 1]（暗い黄色） | — | 0.1 | — | `EmissiveColor` [0.18, 0.15, 0.035, 1] |
| `tier-glow-mat` | [0.08, 0.10, 0.12, 1] | — | 0.1 | — | `EmissiveColor` [0.20, 0.38, 0.60, 1]（弱い青白） |

- `tier-nosing-mat`・`tier-glow-mat` は prototype `material-emissive` で置いた（Slot `tier-nosing-mat-slot`・`tier-glow-mat-slot`、名前 `Lower tier nosing`・`Lower tier glow`）。テクスチャは貼っていない。「—」は宣言していない（既定値のまま）
- テクスチャを貼った 5 つは、前の単色の代わりに画像の色を使う。`AlbedoColor` は台を除いて 1
- **台（`stage-base-mat`）の `AlbedoColor` 2.5・Metallic 0.6・Smoothness 0.5:** 夜に台の側面のパネルを見せるための値で、1 を超える倍率（物理的には正しくない値）。宣言の値からは理由が読めないので、ここに書く（司令塔が受け入れた）
  - 初めの値（色 1・Metallic 0・Smoothness 0.1）では、台の側面が客電（プリセット 0）でも全体照明（プリセット 6）でも、ほぼ黒の一色だった。画像の平均は sRGB 0.159（線形で約 0.022）と暗く、照明は上から当たるので、縦の面にはほとんど光が来ない
  - 1 回目に Metallic 0.6・Smoothness 0.4 にしたが、側面の明るさは変わらなかった（側面の領域の平均の輝度 11.6 → 11.3）。画像の色が黒に近いと、金属の反射の色も黒に近くなるためと見ている
  - 2 回目に `AlbedoColor` を 2.5、Smoothness を 0.5 にした。1 × 0.5 m のパネルの継ぎ目とボルトの列が、客電のままでも見分けられるようになった。側面は暗いままで、周りの赤紫の光を映して少し赤紫に見える
  - 確かめたのは実機の撮影だけ。1 に戻すなら、画像を明るく作り直す
- **スロープ（`stage-ramp-mat`）の Metallic 0.6・Smoothness 0.4:** 真上から写すと縞鋼板の凸がはっきりした（スロープの領域の画素の標準偏差 11.0 → 16.0、平均 55.4 → 58.4）。中くらいの距離では平均の明るさはほぼ変わらない（31.7 → 30.9）。発光は前の値のままにし、夜でも黒い地面・灰色の床と見分けられることを撮影で確かめた
- **下段スタンドの弱い発光（`tier-mat`・`tier-nosing-mat`）:** 照明（`rig.json`・`flux/`）は下段スタンドに当たらない。テクスチャを貼っただけでは、コンクリートの模様と段鼻の黄色が、客電でも全体照明でも黒く、どの撮影にも写らなかった。照明はこの子の担当外なので、材質に一様な弱い発光を足し、明るさをスロープの発光と同じ程度までにした（司令塔の裁定。模様を見せるための弱い発光で、床を光らせる演出ではない）
  - `tier-mat` は、色の画像の provider を `EmissiveMap` にした。発光の色は画像の色に `EmissiveColor` を掛けたものになるので、画像を作り直すと、発光の色と明るさも変わる
  - 宣言の `EmissiveColor` は sRGB の色として入る（observe の `profile` が sRGB。スロープと発光の線の材質も同じ）。写る明るさは「`EmissiveColor` を線形に直した値 × 画像の線形の平均（約 0.016）」でほぼ合った。1 回目の 4.0 は線形で約 25 になり、見積もり 0.40 に対して測った値は 0.377 だった。このときは下段スタンドの全体が白く光り、LED の床のように見えたので採らなかった
  - 同じ関係から、スロープと同じ程度になる値を約 0.85 と見積もり、少し暗い側の 0.8 にした。0.8 の `surfaces-aisle` では、スタンドの前の部分の画素の平均が 29.9（線形 0.0153）、通路の帯が 30.2 で、スロープの暗い部分（27.6）・スロープの近くの写り（32.5）と同じ程度。光って見える感じは無い
  - 段鼻は prototype を `material` から `material-emissive` に替えた（key・Slot・名前は同じで、diff は材質の更新だけだった）。発光の値は、発光の線より暗く、踏み面より少し明るい暗い黄色になるように選んだ
  - 発光の値を変えるときは、宣言の値が sRGB として入り、`EmissiveMap` の画像の線形の値に掛かることから見積もる

### UV の決まり（surfaces）

- **1 UV 単位 = 1 m:** Blender で作った mesh（`stage-surfaces-v1`・`lower-tiers-v2`）の UV は、面に沿った長さで測る。水平の面は世界の (x, z)、円筒の面は（弧の長さ, 高さ）、通路の段の横の面も面に沿った長さ。材質の `TextureScale` を (1/T, 1/T) にすると、画像 1 枚が T m 四方を覆う
- **円筒の面:** ステージの台の側面と床のふち、下段スタンドの蹴上げ・前の壁・背の壁は、方位 0° の継ぎ目で模様が切れないよう、1 周の u を T の整数倍にそろえた。u = 方位 / 360° × N × T、N = round(2πr / T)（r は面の半径で、半径ごとに N を決める。`blender/stage_surfaces.py`・`blender/tiers.py` の計算）
  - ステージの台の側面とふち（r 25 m、T 2 m）: N 79 で、u は 0〜158（1 周の長さは 157.08 m）。画像 1 枚が覆う弧の長さは 157.08 / 79 = 1.988 m で、T の 2 m より約 0.58% 短い（計算値。設計の目安の 0.5% を少し超えるが、`surfaces-stage` の撮影で伸び縮みは見えない）
  - 下段スタンドの前の壁（r 70 m）は N 220（1 周 440、1 区画 110）、背の壁（r 113.2 m）は N 356（1 周 712、1 区画 178）。r 70 m 以上の面では、模様の大きさの違いは 0.23% 以下（計算値）
  - 区画の境目の通路（方位 45° など）は 2 つの区画の mesh に半分ずつ分かれるが、模様は境目をまたいでつながる。ふちと台の側面の境目（y 1.5）と方位 0° の継ぎ目も同じ。Antigravity が Blender のチェッカーの画像で確かめた
- **宣言の箱（アリーナの床・スロープの板）:** `BoxMesh` の `ScaleUVWithSize` を true、`UVScale` を [1, 1, 1] にし（`arena-ground-mesh`・`stage-ramp-deck-mesh`。型とメンバーは Reflection で確かめた）、材質の `TextureScale` を 1/T にした（アリーナの床 [0.125, 0.125]、スロープ [1.0, 1.0]）。`Size` と衝突判定は変えていない
  - 根拠 1（アリーナの床）: 真上 14 m から撮ると（カメラ (0, 14, −30.5) から (0, 0, −30.4)）、目地の間隔は約 177 px だった。同じ画像のスロープ（幅 3 m）は約 134 px で、高さの差を補正すると、目地の間隔は約 3.97 m になる。画像の目地は 4 m ごと（T 8 m の 1 枚に 2 本）なので、`TextureScale` 0.125 で 1 枚が 8 m を覆っている
  - 根拠 2（スロープ）: 真上 3.2 m から撮り、スロープを横切る線の明るさの周期を数えると（FFT）、3 m で 71.9 周期だった。1 m あたり 24 で、`README.md` の「1 m 四方に 24 × 24 個」と `TextureScale` 1 の組み合わせに合う
  - `ScaleUVWithSize` が false だと、UV は面ごとに 0〜1 になる見込みで、上面（140 × 140 m）と側面（140 × 0.2 m）で模様の大きさが合わない（false では試していない）
  - 側面の模様の伸びは受け入れた（設計のとおり。アリーナの床の側面は下段スタンドの前の壁の外で見えず、スロープの板の側面は高さ 0.2 m）

### ステージの床と台（surfaces）

宣言の `CylinderMesh` は UV が 1 組で、床の上面と 0.3 m のふちを同じ繰り返しにできない。そのため、見た目だけを Blender の mesh（bundle `stage-surfaces-v1`、`blender/stage_surfaces.py`）に替え、衝突判定は宣言の円柱に残した（司令塔の裁定）。

| object | 形 | UV | Blender の材質 → 宣言の材質 | 三角形 |
|---|---|---|---|---|
| `StageFloorTop` | 半径 25 m の円板。上面 y 1.8 | 世界の (x, z) | `StageFloor` → `stage-floor-mat` | 128 |
| `StageFloorRim` | 床のふち。半径 25 m、y 1.5〜1.8 | （弧の長さ, 高さ）。N 79 | `StageBase` → `stage-base-mat` | 256 |
| `StageBaseSide` | 台の側面。半径 25 m、y 0〜1.5 | （弧の長さ, 高さ）。N 79 | `StageBase` → `stage-base-mat` | 256 |

- 円周の分割は、前の `CylinderMesh` の `Sides` と同じ 128。頂点は半径 25 m の円の上にあり（ずれは 1.2e−6 m 以内）、辺の中点は約 7.5 mm 内側にある（計算値。前の円柱と同じ。[円形のステージ（round-stage）](#円形のステージround-stage)の「床と台」）。法線は、上面が上向き、ふちと台の側面が外向き
- **宣言:** `stage.json` の `stage-floor` の下に、prototype `stage-surfaces` を key `stage-surfaces`（名前 `Stage surfaces`、位置 [0, 0, 0]、回転なし）で 1 回置いた。`Stage`・`stage-floor` には位置と回転の宣言が無いので、bundle の頂点（会場の中心が原点）はそのままの位置に置かれる
- **置かれる名前:** root の ObjectRoot `stage-surfaces-root`。その下に mesh の Slot `stage-surfaces-object_<名前>_<8 桁の 16 進数>`（名前 `StageFloorTop` など）が 3 つあり、それぞれ `StaticMesh`（`stage-surfaces-mesh_…`）と `MeshRenderer`（`stage-surfaces-renderer_…`）を持つ。apply が root に `AI_GeneratedContent` を足す
- **衝突判定は宣言の円柱のまま:** `floor`・`stage-base` の Slot の key・名前・位置と、`floor-cylinder-collider`（R 25・H 0.3）・`stage-base-cylinder-collider`（R 25・H 1.5）の key と値（`CharacterCollider` true）は変えていない。inspect で、2 つの ID と値が反映の前と同じことを確かめた。2 つの Slot の Component は `CylinderCollider` だけになった
- **外したもの:** `floor-cylinder-mesh`・`stage-base-cylinder-mesh`（`CylinderMesh`）と、2 つの Slot の key の無い `MeshRenderer`。`--prune --yes` で実機から消えた
- **後の子へ（ステージの大きさを変えるとき）:** 半径 25 m と高さ（台の上端 1.5 m・床の上面 1.8 m）は、見た目が `blender/stage_surfaces.py` の定数（`STAGE_RADIUS`・`STAGE_FLOOR_BOTTOM_Z`・`STAGE_FLOOR_TOP_Z`）、衝突判定が `stage.json` の `floor`・`stage-base` の `CylinderCollider` の値と Slot の `position` の 2 か所に分かれた。片方だけを直すと見た目と歩ける面がずれ、エラーは出ないので、`stage_surfaces.py` の定数を直して新しい bundle を作り、`floor`・`stage-base` の衝突判定と `position` も同じ値にする
- **直下の Slot が 1 つ増えた:** `--material` で 2 つの材質を宣言の材質に差し替えたので、断片の `stage-surfaces-providers` は中身の無い Slot になる（[材質](#材質)の `--material` の説明のとおり、害は無い）。この Slot は `KisarazuMegaStage` の直下に新しく置かれ、diff に `Root/KisarazuMegaStage/stage-surfaces-providers` の作成が出た（同じ名前の既存の Slot に解決されていない）。名前はモジュールの名前（`Init`・`Lighting`・`ScreenDrive`・`Crowd`・`Drones`）と重ならない。apply の前には、hierarchy で直下の子を見ていない（[照明の演出（show-lighting）](#照明の演出show-lighting)の「ProtoFlux」の決まりでは、宣言で直下に Slot を足す子は apply の前に名前を見る）。apply の後に、司令塔が読み取りだけの `resoloop hierarchy` で、直下の子が 31 個（drones の後の 30 個から 1 つ増えた）で、増えたのは最後の `stage-surfaces-providers` だけであること、同じ名前の子が無く、5 つのモジュールの Slot と名前が重ならないことを確かめた（変わったこと: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)で、直下の子は 44 個になった。増えたのは `Band` と、12 個の `<prefix>-providers`（`band-riser`・`music-stand`・`cable-coil`・`drum-kit`・`electric-guitar`・`electric-bass`・`guitar-amp-stack`・`bass-amp-stack`・`keyboard-stand`・`pedalboard`・`equipment-rack`・`chorus-mic-stand`）の 13 個で、モジュールの名前とは重ならない）

**作り直し方:** studio worktree の root で、次の順に実行する（`blender/local/` は Git の追跡外）。引数は、書き出しのときに Antigravity に渡した資料から写したもので、実行して同じ出力になるかは確かめていない。今の bundle の root の名前（`StageSurfaces`）・親（`KisarazuMegaStage`）・prefix・材質の参照は、この引数の結果と合う（bundle の値を読んで比べた）。

1. `resoloop blender run blender/stage_surfaces.py --arg=--output --arg=blender/local/stage_surfaces.blend --json`
2. `resoloop blender export blender/local/stage_surfaces.blend --output content/megastage/bundles/stage-surfaces-v1 --name StageSurfaces --parent KisarazuMegaStage --collection StageSurfaces --json`
3. 断片にして、`report.json` の絶対パスを相対パスに直す（commit の前に必ず）: `uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/stage-surfaces-v1 --prefix stage-surfaces --prototype --material StageFloor=stage-floor-mat --material StageBase=stage-base-mat --relative-report`
4. `resoloop validate content/megastage/bundles/stage-surfaces-v1/model.apply.json --json` が `ok: true`。絶対パスの grep（「2D の層の試作」の「`report.json` の絶対パス」）と、50 MB を超えるファイルが無いことの確認

書き出し先の決まり（新しいディレクトリにする。書き出し直すときは古い bundle を `gomi` で消す）は、[作り直し方（truss-v2）](#作り直し方truss-v2)と同じ。

### 下段スタンドの階段（surfaces）

bundle `lower-tiers-v2`（`blender/tiers.py`）。v1 の客席の段・前の壁・背の壁はそのままにして、通路 16 本を階段にし、材質を 3 つに分けた（設計は司令塔の裁定）。

| 項目 | 値 |
|---|---|
| 通路 | 22.5° ごとに 16 本（中心線は v1 と同じ）。幅 1.4 m（`AISLE_WIDTH`）のまっすぐな帯。bundle の mesh で測った幅は 1.399998〜1.400004 m |
| 1 段 | 奥行き 0.45 m・高さ 0.2 m。客席の 1 段（奥行き 0.9 m・高さ 0.4 m）の中を 2 段にした |
| 段の高さ | 客席の段（踏み面の高さ z_row、奥行き r_in〜r_in + 0.9）の中で、通路の前の段（r_in〜r_in + 0.45）は z_row、後ろの段（r_in + 0.45〜r_in + 0.9）は z_row + 0.2。前の段は客席と同じ高さなので、同じ高さの面から席に入れる。最初の段は前の壁の上端（2.4 m）とそろう |
| 最後の段 | 48 段目（z 21.2）の通路は分けず、奥まで z_row のまま（上る先が無い） |
| 通路の踏み面の高さ | 95 通り（2.4〜21.2 m）。0.2 m 刻みで、ずれの最大は 7.6e−7 |
| 段鼻 | 通路の各踏み面の前の 0.05 m を別の面にした。Blender の材質 `TierNosing` → `tier-nosing-mat`（暗い黄色の滑り止め） |
| 発光の線 | 通路の各蹴上げの上の 0.02 m を別の面にした。`TierGlow` → `tier-glow-mat`（弱い青白の発光） |
| 段の横 | 一段高い後ろの段と、隣の客席の段の間の縦の面を閉じた |
| ほかの面 | 客席の段・前の壁・背の壁・通路の階段の面は `TierConcrete` → `tier-mat` |
| 衝突判定 | 付けない（v1 と同じ）。階段を歩けるようにすることは、この子の対象外 |

- 段鼻と発光の線は、同じ平面の面を分けただけで、重なる面は作っていない。Antigravity が Blender の画像で、通路と客席の境目に穴や重なり（z-fighting）が無いことを確かめた
- **客席の段と壁は v1 と同じ:** 前の壁は r 70 m・高さ 2.4 m、段は 48（奥行き 0.9 m・高さ 0.4 m、最上段の床 21.2 m）、背の壁は r 113.2 m・高さ 22.4 m。`blender/crowd_cards.py` が読む定数（`TIER_FRONT_R`・`TIER_FRONT_Z`・`ROW_DEPTH`・`ROW_RISE`・`ROW_COUNT`・`PARAPET_HEIGHT`・`PARAPET_CAP`・`AISLE_AZ_STEP`・`AISLE_WIDTH`・`SECTOR_SPAN_DEG`）の値は変えていない（Antigravity が `tiers.py` を import して確かめた）
  - 確かめ方: v1（`git show` で読んだ `lower-tiers-v1` の mesh）と v2 の mesh の頂点から、踏み面（法線の y が 0.999 より大きい）の高さを、通路の帯（中心線から 0.7 m 以内）の外で集めた。背の壁の上端（r 113.201 m より外と y 21.3 m より上の頂点）は除いた。v1・v2 とも 48 通り（2.4〜21.2 m）で、差の最大は 0（1e−4 以内）。Antigravity の検査でも、帯の中の客席の頂点は 0 個だった
  - 客席の段の高さが同じなので、観客のカード（`arena-crowd-v2`、変えていない）は v1 のときと同じ高さで段に立つ（高さの比べからの結論。カードの足元を近くから撮ってはいない）
- **key は v1 と同じ:** prototype `tiers` と `$with` の引数、asset・Slot・Component の key（`tiers-mesh_tiers-<区画>_<8 桁の 16 進数>`、`${key}-object_…`・`${key}-mesh_…`・`${key}-renderer_…`）は v1 と同じ（object の名前から決まる）。`fragment.json` の v1 との違いは、asset の `source` のパス 4 行と、4 つの `MeshRenderer` の `Materials` が 1 つ（`tier-mat`）から 3 つ（`tier-mat`・`tier-nosing-mat`・`tier-glow-mat`）になった所だけ。`venue.json` の `lower-tiers` の行（prototype `tiers` を `tier-steps` として置く）は変えていない
  - そのため、実機では Slot と Component が作り直されず、同じ key の mesh の asset の中身だけが v2 に替わった。diff と apply での見え方は、下の「反映と撮影（surfaces）」の「mesh の差し替えと更新の数」
- UV は上の「UV の決まり（surfaces）」

**作り直し方:** studio worktree の root で、次の順に実行する（`blender/local/` は Git の追跡外）。引数は、書き出しのときに Antigravity に渡した資料から写したもので、実行して同じ出力になるかは確かめていない。今の bundle の root の名前（`LowerTiers`）・親（`KisarazuMegaStage`）は v1 と同じで、prefix・材質の参照もこの引数の結果と合う（bundle の値を読んで比べた）。

1. `resoloop blender run blender/tiers.py --arg=--output --arg=blender/local/lower-tiers-v2.blend --json`（作った後に、通路の幅・踏み面の高さ・法線・UV の検査の値を出力する）
2. `resoloop blender export blender/local/lower-tiers-v2.blend --output content/megastage/bundles/lower-tiers-v2 --name LowerTiers --parent KisarazuMegaStage --collection LowerTiers --json`
3. `uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/lower-tiers-v2 --prefix tiers --prototype --material TierConcrete=tier-mat --material TierNosing=tier-nosing-mat --material TierGlow=tier-glow-mat --relative-report`
4. `resoloop validate content/megastage/bundles/lower-tiers-v2/model.apply.json --json` が `ok: true`。絶対パスの grep と、50 MB を超えるファイルが無いことの確認

- `lower-tiers-v1` の作り直しのコマンド（[断片への変換](#断片への変換)の `--material TierSeat=tier-mat` の行）は、今は動かない

### カメラ（surfaces）

`content/main.json` の `cameras` に 3 つ足した（`fieldOfView` 60、1280 × 720。`drones-view` と同じ形）。既存のカメラは変えていない。

| key | 位置 | 狙い | 写すもの |
|---|---|---|---|
| `surfaces-stage` | (28.5, 5.0, 9.5) | (19.0, 1.8, 4.0) | ステージの東北東の縁の外の上（中心から約 30 m、高さ 5 m）から、縁の近くの床を見下ろす。床の板と、台の側面のパネルが同じ画角に写る |
| `surfaces-ramp` | (2.4, 2.4, −35.0) | (0, 0.6, −30.0) | スロープの下端の南東から、スロープとアリーナの床 |
| `surfaces-aisle` | (44.5477, 5.0, 44.5477) | (52.3259, 5.5, 52.3259) | 方位 45° の通路の中心線の上。中心から 63 m・高さ 5 m の所から、74 m・高さ 5.5 m を狙う。下段スタンドの通路の階段 |

- `surfaces-ramp` の初めの案 (6, 3.5, −38) は、客電（プリセット 0）のムービングライトの光の筋（アリーナの床の (6.29, 0, −38.13) に当たる）の中にあり、画面が白く飛んだ。手前の観客のカードにもさえぎられたので、近くへ動かした。`surfaces-stage` は、床の板と台のパネルが大きく写るよう、初めの案より近くに寄せた
- **物との位置（計算値）:** 宣言・prototype・include・bundle の頂点から、mesh・箱・円柱・衝突判定の外接する箱（AABB）を世界座標で求めた（光の筋は別に数えた）。3 台とも、下段スタンド・機材・トラス・衝突判定の AABB には入っていない
  - 区画ごとにまとめた観客・ペンライトの mesh（`crowd-<sector>-<g>`・`penlight-<sector>-<g>`。アリーナと下段スタンドをまたぐ大きな mesh）と、パノラマの AABB には入る。この 2 種類の AABB は基準から除き、代わりに mesh の面までの距離と、上向きの光線が面を横切る回数で確かめた
  - 面までの最小は `surfaces-stage` 2.90 m、`surfaces-ramp` 1.41 m（観客のカード `crowd-s-1`）、`surfaces-aisle` 2.90 m。光線が面を横切る回数は 3 台とも 0 で、物の中には無い
  - `drones-view` がパノラマの AABB の中にあるのと同じ扱い（[警備ドローン（drones）](#警備ドローンdrones)の「反映と撮影（drones）」。司令塔の裁定）

### 反映と撮影（surfaces）

手順は前の子と同じ。`studio_worktree.py run` の `--mode diff` で期待どおりかを見て、`--mode apply` で反映し、もう一度 `--mode diff` で 0 件を確かめる。円柱の見た目を消すので、diff と apply に `--prune --yes` を付けた。

| 変更 | apply の前の diff | apply | apply の後の diff |
|---|---|---|---|
| テクスチャ・bundle 2 つ・材質（`stage.json`・`venue.json`。`--prune --yes`） | 作成 54・更新 11・削除 4、変更なし 2094、警告 0 | Slot 17・Component 20 を作り、Component 15 を更新し（下の「mesh の差し替えと更新の数」）、prune で 4 つを消した。asset 17 を取り込んだ | 0 件（変更なし 2159） |
| 下段スタンドの発光（`tier-mat`・`tier-nosing-mat`。2 回） | 2 回とも作成 0・更新 2・削除 0、変更なし 2157 | 2 回とも Component の更新 2 | 2 回目の後は 0 件（変更なし 2159） |

- 作成 54 の内訳: asset 17（texture 10、`stage-surfaces-v1` の mesh 3、`lower-tiers-v2` の mesh 4）、Slot 17（provider の Slot 10、`tier-nosing-mat-slot`・`tier-glow-mat-slot`、`stage-surfaces` とその下の mesh の Slot 3、`stage-surfaces-providers`）、Component 20（provider 10、`stage-surfaces-root`・`StaticMesh` 3・`MeshRenderer` 3・自動で付く `AI_GeneratedContent`、`tier-nosing-mat`・`tier-glow-mat`）
- 更新 11: 材質 5（`AlbedoTexture`・`NormalMap` など）、`BoxMesh` 2（`ScaleUVWithSize`）、`tier-steps` の `MeshRenderer` 4（`Materials` が 3 つに）。材質の Slot の key と名前は prototype のときと同じなので、材質は作り直されず、更新だった
- 削除 4: `floor`・`stage-base` の key の無い `MeshRenderer` 2 つと、`floor-cylinder-mesh`・`stage-base-cylinder-mesh`
- 変更のパスは、すべて `Root/KisarazuMegaStage/` の下か asset。衝突判定の Component（上の 4 つ）の作成・更新・削除は、どの diff にも出なかった。`show-url` の変更も無い。`main.json` のカメラは宣言の Slot ではないので、diff には出ない
- 見た目の調整（上の「テクスチャ（surfaces）」の理由）: 台とスロープの材質の 1 回目は更新 2、台の 2 回目は更新 1 で、どちらも作成・削除 0。下段スタンドの発光で `tier-nosing-mat` の prototype を替えても、Slot・Component の作成・削除は出なかった
- `resoloop validate content/main.json --json`: valid、issues 0 件（数は下の「資源（surfaces）」）

**mesh の差し替えと更新の数:** `lower-tiers-v2` の mesh の asset は、key が v1 と同じでも、4 つとも diff に `create asset`（理由 "source is new or changed and must be imported"）として出た（state に記録した元のファイルのハッシュは v1 のもので、v2 のファイルとは違う）。一方、その asset を使う `tier-steps` の 4 つの `StaticMesh` の `URL` は、resoloop 0.2.0 の diff では変更なし（no-op）と出る。diff は state に記録した URL と比べるためである。apply は、asset を取り込んだ後に新しい URL で Component のフィールドを解き直し、違えば書く（resoloop 0.2.0 のソースを読んで確かめた）。そのため、apply の更新は 15（diff の 11 と `StaticMesh` 4）になり、diff の更新の数と合わない。apply の後の inspect で、4 つの `StaticMesh` の `URL` が state の v2 の asset の URL と一致することを確かめた。

- **mesh を差し替えたかどうかは、diff の更新の数だけで判断しない。** asset が `create asset` と出ることと、apply の後の inspect の `URL` で確かめる。asset の key を変えずに中身だけを替えたときは、同じ形になる見込み（[ムービングライトの部品（movinghead-v2）](#ムービングライトの部品movinghead-v2)の反映でも、diff の更新は 0 で、apply がテクスチャの provider の Component 3 つを更新した）

**inspect（作った後）:**

- 作った Component 20 個の `Enabled` は、すべて true
- 材質 5 つの `AlbedoTexture`・`NormalMap` は、それぞれの provider を指す。provider 10 個は `WrapModeU`・`WrapModeV` が `Repeat`、`MipMaps` が true、`IsNormalMap` は normal の 5 個だけ true
- `tier-steps` の 4 つの `MeshRenderer` の `Materials` は、`tier-mat`・`tier-nosing-mat`・`tier-glow-mat` の順
- 衝突判定 4 つは ID が変わらず、値も元のまま（`Static`、`CharacterCollider` true。R 25・H 0.3、R 25・H 1.5、140 × 0.2 × 140、3 × 0.2 × 8.5075）
- `BoxMesh` 2 つは `UVScale` [1, 1, 1]・`ScaleUVWithSize` true で、`Size` は元のまま
- 発光を足した後の observe: `tier-mat` の `EmissiveColor` は (0.8, 0.8, 0.8, 1)、`EmissiveMap` は `AlbedoTexture` と同じ provider（`tier-concrete-albedo-tex`）、`tier-nosing-mat` の `EmissiveColor` は (0.18, 0.15, 0.035, 1)。どちらも `Enabled` true
- 材質の値を変えた後は、diff 0 件で実機と宣言の一致を確かめた（provider と参照は変えていない）

**照明と観客のモジュール（observe）:**

- 作業の時点で `show-crowd-motion` は false だった（作業の前からの値で、変えていない）。客電（プリセット 0）は動かないプリセット（`Lighting.pg` のプリセット 0 は `_moveSpeed` 0・`_levelWave` 0）なので、客電のまま 31 秒あけた 2 回の observe では、`Crowd` の値も `Lighting` の値も変わらなかった（Flux の定義どおりの静止）
- そこで、撮影のための一時的な書き込み（`show-preset` の切り替え）の間に observe し、2 つのモジュールが評価を続けていることを値の変化で確かめた
  - `Lighting`: プリセットを 0 → 6 → 1 → 0 と替えると、`stage-light-color`・`beam-material.TintColor` が各プリセットの値に変わった。`light-head-0` の向きも変わった（6 と 1 は φ 31°、0 は φ 40°）
  - `Crowd`: `penlight-material-0.TintColor` が、6 では (3.4, 3.4, 3.2)（客電と同じ白）、1 では (4, 1.4, 0.2)（橙 (1.0, 0.35, 0.05) × 光って見える倍率 4）になり、0 で白に戻った
  - 観客の揺れ（`crowd-bob-<g>`・`crowd-sway-<g>`）は、`show-crowd-motion` が false なので静止のままで、動くことは確かめていない。`show-crowd-motion` は書いてよい値ではないので変えていない
- 一時的な書き込みは `show-preset` の `Value` だけ（0 → 6 → 1 → 0。0 以外だったのは合計約 5 分）。0 に戻したことを observe と diff 0 件で確かめた

**撮影:** studio worktree の root で `resoloop capture content/main.json --camera <カメラ> --output artifacts/surfaces-<カメラ>.jpg`（`overhead`・`edge-n`・`edge-s`・`corner-ne` と、上の 3 つ）。最後の撮影は客電（プリセット 0）。発光を足した後は `artifacts/surfaces-fix1b-<カメラ>.jpg`（`surfaces-aisle`・`edge-n`・`overhead`）に撮った。確かめのための撮影は、追跡外の撮影用の文書（`artifacts/surfaces-cameras.json`、カメラだけを書いたもの）のカメラで撮った（`surfaces-tmp-<名前>.jpg`）。画像は Git の追跡外。発光を足す前の 43 回の撮影はすべて成功し、resoloop が `Root` の直下に作る一時的な撮影用の Slot は、すべて片付いた（最後に hierarchy で確かめた）。

| 画像 | 写ったもの |
|---|---|
| `surfaces-surfaces-stage.jpg` | 床の板の継ぎ目（幅 0.25 m・長さ 2 m）が床の全体に写り、繰り返しの継ぎ目は目立たない。台の側面に、1 × 0.5 m のパネルの継ぎ目とボルトの列が写る（暗い赤紫）。円の上面・側面に伸びは見えない |
| `surfaces-surfaces-ramp.jpg` | スロープ（青みのある暗い灰色）が、光の当たる灰色の地面とも、光の当たらない黒い地面とも見分けられる。台の側面のパネルも写る。縞鋼板の凸は、この距離では細かすぎてほぼ分からない（真上 3.2 m からの確かめの撮影では、向きが交互の凸が写る） |
| `surfaces-fix1b-surfaces-aisle.jpg`（発光の後） | 下段スタンドの前の部分と通路の踏み面が、黒ではなく暗い灰色に写り、色むらがまだらな濃淡に見える。光って見える感じは無い。通路の階段は、段ごとの青白の発光の線として、手前から背の壁の上まで、客席の段より細かい間隔で写る。段鼻の暗い黄色は、いちばん下の段で細い黄色の線として分かり、上の段では発光の線のふちにわずかに黄みが見える程度。型枠の線（1 m ごと）は見分けられない |
| `surfaces-overhead.jpg`・`surfaces-fix1b-overhead.jpg` | ステージの床の円、アリーナの床、16 本の通路が暗い放射状の線として写る（発光の後は少し明るい暗灰色）。この距離では模様は分からない |
| `surfaces-edge-n.jpg`・`surfaces-edge-s.jpg`・`surfaces-corner-ne.jpg` | 奥の下段スタンドの通路に、細い青白の発光の線が段ごとに写る（`edge-s` では中央と左右の通路）。手前の観客と光の筋が前面を占める。`edge-s` ではスロープの先端が写る。発光の後の `edge-n` は前とほぼ同じ |

- 全体照明（プリセット 6）と暖色（プリセット 1）でも撮った。全体照明では、床の板・地面の目地・スロープが明るく写る。台の側面は、2 回目の材質の値の前は黒く、後はパネルが写る。下段スタンドは全体照明でも暗く、発光を足す前は通路の発光の線だけが写った
- 完了条件との照合:
  - 単色ではない模様: 床の板の継ぎ目・台のパネル・地面の目地・スロープの縞鋼板は写った。縞鋼板は真上の近くからだけ分かり、地面の目地は光の当たる所だけで写る。下段スタンドは、暗い灰色の色むらと、通路の発光の線・段鼻で、単色ではない見た目になる
  - 下段スタンドの型枠の線は、どの撮影でも見分けられない。司令塔が受け入れた。客席の段は観客のカードに覆われ、見える面（前の壁・通路）は色むらと発光の線・段鼻で単色ではない見た目になる。発光をこれ以上強めると LED の床のように見える。見せるなら、照明の子で下段スタンドを照らすか、画像の型枠の線を濃くする
  - 通路の階段: 見える範囲の通路（`surfaces-aisle` の 1 本、`edge-*`・`corner-ne` の奥の 3 本ずつ、`overhead` の 16 本の暗い線）で、客席の段より細かい間隔の発光の線が写る。階段であることは、発光の線の間隔で分かる
  - 繰り返しの継ぎ目と伸び: 床・台・地面・スロープの上面では目立たない
- `./scripts/verify.sh </dev/null` は、反映の後と発光を足した後の 2 回とも終了コード 0

### 資源（surfaces）

| 項目 | 値 |
|---|---|
| ステージの床と台（`stage-surfaces-v1`） | 三角形 640（上面 128・ふち 256・台の側面 256）、頂点 1,331、mesh 3、材質 2、draw sections 3、警告 0 |
| 下段スタンド（`lower-tiers-v2`） | 三角形 55,880（区画ごとに 13,970）、頂点 99,168、mesh 4、材質 3、draw sections 12。v1 は三角形 37,632・頂点 66,192・材質 1・draw sections 4 |
| 三角形の増減 | 下段スタンドは +18,248（v1 の約 1.48 倍。設計の目安の v1 の 3 倍以内）。ステージは、宣言の円柱 2 つ（`CylinderMesh`、辺 128）を 640 の mesh に替えた。円柱の三角形は Resonite が作るので数えていない（側面を 2 × 128、上下の蓋を 128 ずつと数えると 2 つで 1,024 で、その場合は 384 減る。計算値） |
| draw sections | 下段スタンドは 4 → 12。ステージは、円柱の `MeshRenderer` 2 つから 3 |
| テクスチャ | 10 枚。2048 × 2048 が 4 枚（`stage-floor-*`・`arena-ground-*`）、1024 × 1024 が 6 枚。PNG の合計は 9,175,801 バイト（約 9.2 MB）、最大は `arena-ground-normal.png` の 3,838,609 バイト。RGBA8・ミップ込みとすると約 117.3 MiB（計算値。Resonite は取り込むときに webp に変えた。実機のメモリは測っていない） |
| ファイル | どれも 50 MB 未満。`lower-tiers-v2` は合計 28,082,094 バイト（約 28.1 MB）で、最大は `mesh_tiers-s_5df7f285.mesh.json` の 7,127,835 バイト（約 7.1 MB）。`stage-surfaces-v1` は合計 370,341 バイト |
| 宣言 | `resoloop validate content/main.json --json` の数は、Slot 768・Component 1135・参照 1169、issues 0。[警備ドローン（drones）](#警備ドローンdrones)の後（751・1120・1135）から +17・+15・+34。`limits.expandedNodes` は変えていない |
| Meshy | 使っていない。消費 0 |

- `resoloop blender export` は `lower-tiers-v2` に目安の警告を 1 つ出す（三角形が 5 万を超える）。設計の形（客席の段で 37,632、通路の階段・段鼻・発光の線・段の横で 18,248）のままにし、警告を消すために減らすことはしていない。`stage-surfaces-v1` の警告は 0

### 使わなくなったもの（surfaces）

- **bundle `lower-tiers-v1`:** `git rm` で消した（7 ファイル）。消したファイルは `main` の `9344933` までの履歴で辿れる。実機では、同じ key の mesh の asset の中身が v2 に替わった（Slot と Component は作り直されていない）
- **Blender の材質 `TierSeat`:** v1 のただ 1 つの材質。v2 の `blender/tiers.py` には無く、`TierConcrete`・`TierNosing`・`TierGlow` の 3 つになった。[断片への変換](#断片への変換)の `--material TierSeat=tier-mat` の行は、今は動かない
- **`floor`・`stage-base` の見た目:** `CylinderMesh`（`floor-cylinder-mesh`・`stage-base-cylinder-mesh`）と key の無い `MeshRenderer`。`--prune --yes` で実機から消えた
- **材質の prototype の行:** `stage-floor-mat`・`stage-base-mat`・`ground-mat`・`tier-mat`（prototype `material`）と `stage-ramp-mat`（prototype `material-emissive`）の 5 行を、同じ key・型・Slot の key（`<材質の key>-slot`）と名前の明示の宣言に書き直した。prototype の色で決めていた前の単色（`stage-floor-mat` [0.06, 0.06, 0.07, 1]、`stage-base-mat` [0.12, 0.12, 0.13, 1]、`ground-mat` [0.04, 0.04, 0.05, 1]、`tier-mat` [0.05, 0.06, 0.09, 1]、`stage-ramp-mat` [0.45, 0.45, 0.48, 1]）は使わない
- **形の prototype の行:** `floor`・`stage-base`（prototype `solid-cylinder`）と `arena-ground`（prototype `solid-box`）も、同じ key の明示の宣言に書き直した。`arena-ground` の Component の key と、key の無い `MeshRenderer` の形は prototype と同じ
- **使われなくなった prototype:** この子の後は、`main.json` の prototype `material`・`solid-cylinder`・`solid-box` を使う行が無い（`git grep` で確かめた）。この子では prototype を足すだけにしたので、`main.json` に残した。`material-emissive` は `tier-nosing-mat`・`tier-glow-mat` が使う

### 確かめていないこと（surfaces）

- **負荷（`finish`、#18）:** テクスチャ 10 枚のメモリ（RGBA8・ミップ込みとした計算値で約 117.3 MiB。Resonite は webp で取り込んだが、描くときの形式は調べていない）と、三角形（下段スタンドの +18,248 など）・draw sections の増えた分の負荷は測っていない
- **2 人以上での見え方（`show-sync`、#17）:** テクスチャと新しい mesh が、ほかのユーザーにも同じに見えるか。保存して開き直したとき（mesh と texture の URL は `local://`）と、開き直した後の宣言の diff。確かめたのは、1 人（このセッションのホスト）での撮影だけ（利用者の確認を待つ: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「利用者に確かめてほしいこと（show-sync）」。開き直した後に URL が `resdb:///` に移ったときの手順は、同じ節の「開き直した後にエージェントが行うこと（show-sync）」）
- **実機での見た目の好み:** 床板・パネル・目地・縞鋼板・コンクリートの見た目、台の赤紫に寄った見え方、下段スタンドの発光の明るさは、撮影で確かめただけで、VR で人が見てはいない（利用者の任意の確認）
- **見えにくかった所:**
  - 下段スタンドの型枠の線（`tier-mat` の画像の 1 m ごとの線）は、`surfaces-aisle` を含むどの撮影でも見分けられない（司令塔が受け入れた。上の「反映と撮影（surfaces）」）。見せる子は決まっていない
  - 段鼻の暗い黄色が分かるのは、いちばん下の段など一部だけ。段鼻は細く、すぐ隣に、より明るい発光の線がある
  - スロープの縞鋼板の凸は、真上の近くからだけ分かり、`surfaces-ramp` の距離ではほぼ分からない
  - アリーナの床の目地は、客電では光の筋の当たる所だけで写る
- **観客の揺れ:** `show-crowd-motion` が false のまま（作業の前からの値）で、揺れが動くことは確かめていない。この子は `flux/` と観客の宣言を変えていない。`Crowd`・`Lighting` が評価を続けていることは、`show-preset` の切り替えへの追従で確かめた
- **normal map の画質:** webp に変えたことで normal map の画質が変わるかは確かめていない（撮影では、目立つ崩れは見ていない）
- **台の材質の値:** `AlbedoColor` 2.5 は撮影でだけ確かめた。照明を変える子は、台の側面の見え方も見る
- **UV の伸び縮み:** ステージの台とふちで、画像 1 枚が覆う長さが約 0.58% 短いことは計算値で、撮影では見えない
- **この子の対象外:** 下段スタンドと階段を歩けるようにすること（衝突判定は付けていない）、アリーナの床の衝突判定の範囲を広げること、床を光らせる演出、10 人を超える負荷

## バックバンドの楽器と機材（backband）

ステージの中央にドラムライザーを置き、まわりにバンドの楽器と機材を並べ、スポーンを南へ動かした（Issue #41、子キー `backband`）。Meshy の生成と取り込みは Claude Code、ライザー・譜面台・ケーブルの束の mesh（`blender/band_props.py`）は Antigravity（Blender）、宣言・反映・スポーン・撮影とこの節は Claude Code が担当した。

- **宣言で変えたもの:** `content/megastage/band.json`（新しい。bundle 12 個の `include`、Slot `band`、材質 2 つ、ライザーの衝突判定 2 つ、置く行 29）、`content/main.json`（`include` に `megastage/band.json`、`cameras` に 4 つ）
- **作ったもの:** bundle 12 個（Meshy の 8 種類、`chorus-mic-stand-v1`、Blender の `band-riser-v1`・`music-stand-v1`・`cable-coil-v1`）、`blender/band_props.py`、`assets/meshy/models.json` の 8 つの要素と `assets/meshy/ledger.jsonl` の記録
- **変えていないもの:** `main.json` の `prototypes` と `limits`、`props.json`・`stage.json`・`venue.json`・`rig.json`・`screens.json`・`show.json`・`flux/`、既存のカメラ、既存の bundle（`mic-stand-v1`・`stage-monitor-v1` を含む）。今ある機材（`mic-stand`・`stage-monitor-*`・`holo-projector`・縁の演出機・操作卓）は動かしていない
- **宣言の外で変えたもの:** スポーン（`Root/SpawnArea`。下の「スポーン（backband）」）
- 楽器と機材は見た目だけで、音は出さず、つかめるようにもしていない。衝突判定はライザーだけ。角度 φ は北（+Z）から東（+X）へ測り、位置は (r sin φ, y, r cos φ)

### モデルの一覧（backband）

| id | 用途 | 作り方 | 採った試行 | 試行の数 | 消費（クレジット） | bundle |
|---|---|---|---|---|---|---|
| `drum-kit` | ライザーの上のドラムセット（敷物の上に胴・シンバル・ハイハットを載せた 1 つのモデル） | Meshy | a1 | 1 | 30 | `drum-kit-v1` |
| `electric-guitar` | スタンドに立てたエレキギター（2 本置く） | Meshy | a1 | 1 | 30 | `electric-guitar-v1` |
| `electric-bass` | スタンドに立てたエレキベース | Meshy | a1 | 1 | 30 | `electric-bass-v1` |
| `guitar-amp-stack` | ギターアンプ（ヘッドとキャビネット 2 段） | Meshy | a1 | 1 | 30 | `guitar-amp-stack-v1` |
| `bass-amp-stack` | ベースアンプ（ヘッドと縦長のキャビネット） | Meshy | a2 | 2 | 60 | `bass-amp-stack-v1` |
| `keyboard-stand` | X 字のスタンドに載せたキーボード | Meshy | a1 | 1 | 30 | `keyboard-stand-v1` |
| `pedalboard` | 床に置くエフェクターのボード | Meshy | a1 | 1 | 30 | `pedalboard-v1` |
| `equipment-rack` | キャスター付きのケースに入れた機材のラック | Meshy | a2 | 2 | 60 | `equipment-rack-v1` |
| `chorus-mic-stand` | コーラス用のマイクスタンド（つかめない） | 既存の `blender/local/mic-stand-v1.blend` から書き出し直し | — | 0 | 0 | `chorus-mic-stand-v1` |
| `band-riser` | ドラムライザーと南の段 | Blender（`blender/band_props.py`） | — | 0 | 0 | `band-riser-v1` |
| `music-stand` | キーボードの横の譜面台 | Blender（同じスクリプト） | — | 0 | 0 | `music-stand-v1` |
| `cable-coil` | 床に巻いて置いたケーブルの束 | Blender（同じスクリプト） | — | 0 | 0 | `cable-coil-v1` |
| `stage-monitor` | 足元のモニター | 既存の prototype（bundle `stage-monitor-v1`）を新しい key で置いた | — | 0 | 0 | （既存） |
| 合計 | | | | 10 | 300 | 新しい bundle 12 個 |

- 1 回の試行は preview 20 + refine 10 = 30 クレジット（`meshy-7.1`）。台帳（`assets/meshy/ledger.jsonl`）の 10 試行は、preview と refine がすべて `SUCCEEDED` で、失敗（`FAILED`・`CANCELED`）の記録は無い
- **消費の照合:** 台帳の累計（`plan`）は、着手のときの 540 から 840 になった（この子で 300。この子の上限 1,000、累計で 1,540 の内）。`balance` は 2,080 から 1,780 に 300 減り、台帳の `consumed_credits` の合計 300 と一致した
- **作り直した 2 種類（a1 を採らなかった理由。司令塔の裁定）:**
  - `bass-amp-stack`: a1 は、正面のスピーカーのコーン 8 つが、くしゃくしゃのとげ状に崩れた（Spec の採る基準の「とげ状の凹凸が目立たない」に当たらない。正面は客席の側を向く）
  - `equipment-rack`: a1 は、後ろの上 2 段に白と黒の大きな汚れがあり（置き方でドラムの演者の側を向く）、床の面積 0.87 × 0.84 m が `size_m` の 0.6 × 0.6 m より大きかった
  - 2 つとも a2 で崩れが無くなったので a2 を採った（下の「見た目の所見（backband）」）。3 回目は作っていない

**プロンプトの要点:** 8 つとも `in_world` true、`ai_model` `meshy-7.1`、`texture_resolution` `2k`（取り込むときに 1024 × 1024 に縮める）。プロンプトは英語で、実在のメーカー・機種の名前を入れず、文字やロゴが無いこと（`no text or logo anywhere`。ギターとベースは `plain headstock with no text or logo`）を書いた。全文は `assets/meshy/models.json` にある（`bass-amp-stack`・`equipment-rack` は a2 のプロンプト。a1 のプロンプトは commit `81a142a` の `models.json`）。

| id | `size_m`（x 幅・y 高さ・z 奥行き） | `target_polycount` | プロンプトの要点 |
|---|---|---|---|
| `drum-kit` | [2.2, 1.7, 1.9] | 12000 | 四角い黒い敷物の上の 5 点のドラムセット。無地の黒い前の皮のバスドラム、スネア、バスドラムの上のタム 2 つ、3 本脚のフロアタム、ハイハット、ブームスタンドのクラッシュとライド、後ろの丸い椅子。黒い光沢の胴と銀の金具 |
| `electric-guitar` | [0.45, 1.1, 0.5] | 5000 | 黒い折りたたみのスタンドに立てたソリッドボディのギター。深い赤の胴、黒いピックガード、ピックアップ 2 つ、弦 6 本、無地のヘッド |
| `electric-bass` | [0.45, 1.3, 0.5] | 5000 | 黒い折りたたみのスタンドに立てた 4 弦のベース。つや消しの濃い青の胴、黒いピックガード、長いネック、無地のヘッド |
| `guitar-amp-stack` | [0.76, 1.85, 0.40] | 3000 | 黒いヘッド（無地の銀のつまみ）と、黒い布の網の四角いキャビネット 2 段。金属の角 |
| `bass-amp-stack`（a2） | [0.62, 1.55, 0.50] | 3000 | 縦に細長い（`tall narrow`）形。ヘッドと、前面の全体が平らな黒い布の網でスピーカーを見せないキャビネット 1 つ。金属の角と横の取っ手。a1 は「黒い金属の網の奥に小さなスピーカー 8 つ」で、`tall narrow` が無かった |
| `keyboard-stand` | [1.25, 1.0, 0.55] | 5000 | 76 鍵の白黒の鍵盤と、つまみと小さな暗い表示の付いた暗い灰色の操作面。黒い X 字の折りたたみスタンド |
| `pedalboard` | [0.8, 0.12, 0.4] | 3000 | 平らな黒い板に、くすんだ色の小さなエフェクター 8 台を 2 列に並べる。つまみと金属のフットスイッチ、短い黒いパッチケーブル |
| `equipment-rack`（a2） | [0.6, 1.2, 0.6] | 3000 | 小さめ（`compact`）の黒いキャスター付きのケース。前のふたを外し、後ろは閉じた板（`a solid closed back panel`）、平らできれいな前面の機器（`flat clean front panels`）を積む。a1 には `compact`・後ろの板・平らな前面の指定が無かった |

### 作り方（backband）

すべて studio worktree の root で実行する。

**Meshy の 8 種類:** [ステージの機材（Meshy、`<id>-v1`）](#ステージの機材meshyid-v1)の「作り方」の手順 1（テクスチャを 1024 × 1024 に縮小）と手順 3（取り込み・書き出し・validate・断片のブロック）と同じ。ブロックをサブシェルと `set -euo pipefail` で動かすこと、書き出し直すときに古い bundle を `git rm -r -q`（`-f` は付けない）で消してから、その行だけで実行することも同じ。違うのは次の所だけ。

- 手順 1 で縮小するディレクトリ: `assets/local/meshy/{drum-kit,electric-guitar,electric-bass,guitar-amp-stack,keyboard-stand,pedalboard}/a1` と `assets/local/meshy/{bass-amp-stack,equipment-rack}/a2`（Git の追跡外）
- 手順 2（表記を塗る）は無い。8 種類とも文字・ロゴが見つからず、塗った所は無い（`clean/` は作っていない）
- 手順 3 の行（列は id、採った試行、テクスチャのディレクトリ、`size_m`、名前）:

```
drum-kit a1 1024 2.2,1.7,1.9 DrumKit
electric-guitar a1 1024 0.45,1.1,0.5 ElectricGuitar
electric-bass a1 1024 0.45,1.3,0.5 ElectricBass
guitar-amp-stack a1 1024 0.76,1.85,0.40 GuitarAmpStack
bass-amp-stack a2 1024 0.62,1.55,0.50 BassAmpStack
keyboard-stand a1 1024 1.25,1.0,0.55 KeyboardStand
pedalboard a1 1024 0.8,0.12,0.4 Pedalboard
equipment-rack a2 1024 0.6,1.2,0.6 EquipmentRack
```

- 行の値は、取り込みの担当の記録（取り込み元・`--size`・`--name`）から写した。`bass-amp-stack`・`equipment-rack` は、a1 の bundle（commit の前で、Git の追跡外）を退けてから a2 の行で実行した。取り込み・書き出し・validate・断片は、a1 の 8 行・a2 の 2 行とも 1 回で通った
- `blender/local/<id>-v1.blend`（Git の追跡外）は、`bass-amp-stack`・`equipment-rack` では a2 で上書きした。a1 に戻すときは、a1 を取り込み直す

**テクスチャの文字・ロゴの確認:** 2048 × 2048 の `base_color.png` を 512 px ごとに 16 枚に切り、2 倍に拡大して全部見た。紛らわしい所は、元の画素を 3〜7 倍に拡大し、明暗の幅を広げて（autocontrast・equalize）見直し、描画の拡大でも確かめた。8 種類（a2 を含む）とも、実在の名称・ロゴと読める文字や印は無かった。

- `keyboard-stand`: ボタンやつまみの横に、文字に似た小さな印がある（テクスチャの x 1260〜1520・y 250〜400 など 3 か所）。崩れた字形で、単語・名称・型番としては読めないので塗っていない（`mixing-console` の画面の中の小さな記号と同じ扱い）。描画では数 mm の点の並びに見える
- `electric-bass`: ナットの明るい帯の 4 つの汚れは、拡大すると弦の溝で、文字ではない
- `equipment-rack`: 暗い帯はブロック状の陰。a2 のスイッチの枠の中は電源の記号のような印で、文字ではない
- `bass-amp-stack`（a2）: 薄い帯の模様は、明暗の幅を広げると雑音で、文字ではない
- **形について:** ギターのヘッド（6 つが 1 列に並ぶペグ）と胴、ベースの胴は、よく知られた型の形に近い。名前・ロゴ・文字は無く、作り直していない（司令塔の裁定。Issue と制約が禁じるのは実在の名前・ロゴ・文字で、形を変えても別の型に似るだけ）。気になるかどうかは利用者の任意の確認

**コーラスのマイクスタンド（`chorus-mic-stand-v1`）:** 既存の prototype `mic-stand` には、[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)で `FrooxEngine.Grabbable`・`FrooxEngine.BoxCollider` と root の `managedFields` を足したので、そのまま置くとつかめる。Issue の「つかめるようにしない」に合わせ、同じ `.blend` から、つかむ Component の無い bundle を別の prefix で書き出した（司令塔の裁定。Meshy は使っていない）。

1. `resoloop blender export blender/local/mic-stand-v1.blend --output content/megastage/bundles/chorus-mic-stand-v1 --name ChorusMicStand --parent KisarazuMegaStage --pack-pbr --json`
2. `resoloop validate content/megastage/bundles/chorus-mic-stand-v1/model.apply.json --json` が valid
3. `uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/chorus-mic-stand-v1 --prefix chorus-mic-stand --prototype --relative-report`（つかむ Component と判定の引数は付けない）

- `fragment.json` に `Grabbable`・`Collider` の文字列は無い（grep で 0 件）。`$with` は `key`・`name`・`position`・`rotation` で、`mic-stand-v1` にある `managedFields` は無い
- asset の key は `chorus-mic-stand-` で始まり（例 `chorus-mic-stand-mesh_MicStand_795415c3`）、`mic-stand-v1` の `mic-stand-…` とぶつからない。root の名前は `ChorusMicStand`、中の mesh の Slot の名前は `.blend` の物の名前の `MicStand`
- mesh とテクスチャは `mic-stand-v1` と同じ中身を別の key で持つので、作業ツリーのファイルは約 6.0 MB（5,995,323 B、`du -b` で測った）増えた。mesh と PNG 3 枚は `mic-stand-v1` と Git の blob の hash が同じ（`git ls-tree` で並べて確かめた）で、Git で新しく増える blob は `fragment.json`・`model.apply.json`・`report.json` の 3 つ（計 9,481 B）だけ。`blender/local/mic-stand-v1.blend` の sha256 は書き出しの前後で同じで、bundle `mic-stand-v1` も変わっていない
- `blender/local/` は Git の追跡外。`.blend` が無いときは、[ステージの機材](#ステージの機材meshyid-v1)の「作り方」の手順 3 の `mic-stand` の行が、取り込みで同じ名前の `.blend` を作る（その行で作り直してから書き出せるかは確かめていない）

**Blender の 3 つ（`blender/band_props.py`）:** `--part` ごとに、次の 4 つを順に実行する（`blender/band_props.py` の docstring にある作り直しのコマンド）。書き出し先は新しいディレクトリでなければならないので、書き出し直すときは、先に古い bundle を `git rm -r -q`（`-f` は付けない）で消す。

1. `resoloop blender run blender/band_props.py --arg=--part --arg=<part> --arg=--output --arg=blender/local/<part>-v1.blend --json`（作った後に、寸法・法線・UV・三角形の上限をスクリプト自身が検査し、合わなければ例外で止まる）
2. `resoloop blender export blender/local/<part>-v1.blend --output content/megastage/bundles/<part>-v1 --name <名前> --parent KisarazuMegaStage --collection <名前> --json`
3. `resoloop validate content/megastage/bundles/<part>-v1/model.apply.json --json` が `ok: true`
4. `uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/<part>-v1 --prefix <part> --prototype <材質の引数> --relative-report`

| `<part>` | `<名前>`（root と collection） | `<材質の引数>` |
|---|---|---|
| `band-riser` | `BandRiser` | `--material RiserTop=stage-floor-mat --material RiserSide=stage-base-mat --material RiserGlow=tier-glow-mat` |
| `music-stand` | `MusicStand` | `--material BandMetal=band-metal-mat` |
| `cable-coil` | `CableCoil` | `--material BandCable=band-cable-mat` |

- 今の bundle の root の名前・親（`KisarazuMegaStage`）・prefix・材質の参照は、この引数の結果と合う（bundle の値を読んで比べた）。`music-stand` は、譜面台の法線の検査を足したときに作り直して書き出した mesh が、commit 済みの bundle とバイト単位で同じだった（修正の担当の記録）。ほかの 2 つは、実行して同じ出力になるかを確かめていない
- 譜面台の法線の検査は、面の向きが逆になると止まることを、修正の担当が確かめた

### 後の子が使う名前と値（backband）

- prototype の名前と asset の prefix は、どれも id と同じ（`--prefix <id> --prototype`）。含める断片は `bundles/<id>-v1/fragment.json`。`$prototype` に id を書き、`$with` に `key`・`name`・`position`・`rotation` を渡す（ほかの引数は無い）
- **Meshy の 8 種類と `chorus-mic-stand`:** root に `FrooxEngine.ObjectRoot`（`${key}-root`）が付き、その下に mesh の Slot が 1 つある（key は `${key}-object_<名前>_<8 桁の 16 進数>`）。材質（`FrooxEngine.PBS_Metallic` 1 つ。`Metallic` 1.0・`Smoothness` 1.0 にマップを掛ける）とテクスチャの provider 3 つは Slot `<id>-providers` に 1 組だけ書かれ、同じ種類を何台置いても共有する。形は[ステージの機材](#ステージの機材meshyid-v1)の「後の子が使う名前と値」と同じ
- **Blender の 3 つ:** 断片は材質を持たず、`MeshRenderer` の `Materials` が `$component:<材質の key>` を参照する（`band-riser` は `stage-floor-mat`・`stage-base-mat`・`tier-glow-mat`、`music-stand` は `band-metal-mat`、`cable-coil` は `band-cable-mat`）。使う宣言の中に、同じ key の材質の Component が要る（`stage-floor-mat`・`stage-base-mat` は `stage.json`、`tier-glow-mat` は `venue.json`、`band-metal-mat`・`band-cable-mat` は `band.json`）。断片の `<prefix>-providers` は中身の無い Slot になる（[ステージの床と台（surfaces）](#ステージの床と台surfaces)の `stage-surfaces-providers` と同じ）
- **`band.json` の材質:** `band-metal-mat`（名前 `Band metal`、色 [0.06, 0.06, 0.065, 1]）と `band-cable-mat`（`Band cable`、[0.03, 0.03, 0.03, 1]）。`main.json` の prototype `material` で作った（`Metallic` 0・`Smoothness` 0.1 のまま）
- **`stage-monitor`:** `band.json` に `stage-monitor-v1` の `include` を書かずに prototype `stage-monitor` を使い、`resoloop validate content/main.json --json` が `ok: true` だった
- **原点:** Meshy の 8 種類と `chorus-mic-stand` は底面の中心（mesh の x・z の範囲の中心が 0、一番低い点が y = 0）。`band-riser` は円の中心の底（南の段は z −3.5 まで出る）。`music-stand` は脚の中心の底。`cable-coil` は輪の中心の底で、直線の端が +X へ出る（x −0.203〜0.6）
- **正面の向き:** root の `rotation` が 0 のときに、使う面が向く局所の軸（Resonite の座標。北 = +Z、東 = +X）

| id | 正面の局所の軸 |
|---|---|
| `drum-kit` | +Z（バスドラムの前の皮。演者は −Z の側に座る形） |
| `electric-guitar`・`electric-bass` | −Z（胴の表と弦の側） |
| `guitar-amp-stack` | −Z（ヘッドの操作面とキャビネットの網） |
| `bass-amp-stack` | −Z（ヘッドのつまみ 8 つとジャック。キャビネットの網は無地の黒で、後ろの面とほぼ同じに見える） |
| `keyboard-stand` | −Z（鍵盤の手前。演者の側） |
| `pedalboard` | +Z（フットスイッチの側。演者の側。つまみは −Z の端） |
| `equipment-rack` | −Z（立体のつまみの付いた機器の前面。後ろにも平らな絵の機器が並ぶ） |
| `chorus-mic-stand` | −X（マイクの頭。`mic-stand` と同じ） |
| `music-stand` | +Z（板の表。読む人の側。板は鉛直から −Z の側へ 20° 倒れる） |
| `cable-coil` | 直線の端が +X |
| `band-riser` | 段が −Z（南） |

- **回し方:** yaw ψ の回転は [0, sin(ψ/2), 0, cos(ψ/2)] で、局所の +Z は (sin ψ, cos ψ)、局所の +X は (cos ψ, −sin ψ) を向く（φ と同じ測り方）。この子で使った yaw は下の「配置（backband）」

### 見た目の所見（backband）

Meshy の 8 種類と `chorus-mic-stand` は、取り込んだ `.blend` を Blender 5.0.1 の EEVEE で描いた（裏面を描かない設定。4 方向・真上・拡大）。画像は `artifacts/backband-orient-<id>-*.png`（a2 は `backband-orient-<id>-a2-*.png`。4 方向を並べたものは `-sheet.png`）、描画のスクリプトは `blender/local/` の `backband-render.py`・`backband-sheet.py`・`backband-measure.py` で、どれも Git の追跡外。Blender の 3 つは、Antigravity が Workbench（裏面を描かない設定）で描いた画像（`blender/local/backband-check/`、追跡外）で確かめた。

共通（Meshy の 8 種類と `chorus-mic-stand`）:

- `resoloop validate` は valid（bundle ごとに Slot 7・Component 6・参照 9）、`report.json` の警告は 0
- 一番低い点は y = 0、x・z の範囲の中心は 0。同じ位置で頂点をつないだときに、巻き方向が食い違う辺は 0
- つかむ Component（`Grabbable`）と判定（`Collider`）は無い

| id | 実寸 x × y × z（m） | `size_m` との差 | 取り込みの警告（10% を超える差） | つながり・細い部品・崩れ・床 |
|---|---|---|---|---|
| `drum-kit` | 2.482 × 1.700 × 1.972 | x +12.8%、z +3.8% | x | つながった部分 4: 本体（11,552 三角形）、胴の内側に隠れた小片 2 つ（246・130 三角形）、クラッシュシンバル（72 三角形。スタンドの上に載り、浮いては見えない）。シンバル 3 枚・ハイハット・スタンドの脚はそろう。スタンドの脚の付け根の何か所かに白いぎざぎざの塊、敷物の上にスティックが 1 本。椅子に当たる黒い円盤はラックタムの間（z ≈ +0.28）にあり、演者が座る所（中心の南）に椅子は無い。敷物の四隅と縁が床に付く |
| `electric-guitar` | 0.410 × 1.100 × 0.372 | x −8.8%、z −25.6% | z | 1 つ。弦 6 本・ペグ 6 つ。スタンドの脚は床に付く。胴の裏（+Z）にもピックガードとピックアップが写る（弦は無い） |
| `electric-bass` | 0.436 × 1.300 × 0.376 | x −3.2%、z −24.7% | z | 1 つ。弦 4 本・ペグ 4 つ。スタンドの脚は床に付く。胴の裏にもピックガードが写る |
| `guitar-amp-stack` | 0.856 × 1.850 × 0.412 | x +12.6%、z +3.0% | x | 1 つ。細い部品は無い。キャビネットの面は平らな黒い布。四隅が床に付く（0〜1.5 mm） |
| `bass-amp-stack`（a2） | 0.569 × 1.550 × 0.338 | x −8.3%、z −32.4% | z | 1 つ（開いた辺・多様体でない辺 0）。キャビネットの正面は平らな黒い布で、後ろの面とほぼ同じ見た目（前後はヘッドのつまみで見分ける）。四隅が床に付く（0〜0.7 mm） |
| `keyboard-stand` | 1.251 × 1.000 × 0.536 | x 0.0%、z −2.6% | なし | 1 つ。X 字のスタンドの脚 4 本が床に付く。鍵盤・表示部・つまみ・パッドがはっきりしている |
| `pedalboard` | 0.615 × 0.120 × 0.464 | x −23.1%、z +16.0% | x・z | 2 つ（もう 1 つは面積 0 の 4 三角形で、見えない）。上から見ると、色違いのエフェクター 8 台（2 列 × 4）とフットスイッチが分かる。横から見るとつまみがとがった円錐になり、パッチケーブルはくしゃくしゃ、フットスイッチの周りに銀色の破片がある。四隅が床に付く |
| `equipment-rack`（a2） | 0.884 × 1.200 × 0.802 | x +47.4%、z +33.7% | x・z | 1 つ（開いた辺・多様体でない辺 0）。前に立体のつまみ・LED・メーターの付いた機器 7 段、後ろにも平らな絵の機器 7 段（`a solid closed back panel` は効かなかった）。前の面は光沢が強く、反射の筋が出る。一番下の段の通気口が少し角張る（近くで分かる程度）。青いキャスター 4 つが床に付く（0〜6.6 mm） |
| `chorus-mic-stand` | 0.429 × 1.600 × 0.413 | （`mic-stand-v1` と同じ） | — | `mic-stand-v1` と同じ mesh（開いた辺 10・多様体でない辺 5 も同じ）。脚の輪が床に付く |

- **寸法の警告:** 8 種類のうち 7 種類で、幅か奥行きが `size_m` から 10% を超えて外れ、そのまま受け入れた（`blender/meshy_import.py` は高さで全体の倍率を決める。縦横の比の違いで、形の崩れではない）。`equipment-rack` の床の面積 0.884 × 0.802 m は `size_m`（0.6 × 0.6 m）より大きい（a2 で `compact` を足しても、a1 の 0.87 × 0.84 m とほぼ同じだった）。`bass-amp-stack` の奥行き 0.338 m は `size_m` の 0.5 m より薄い。置くときの間隔は実寸で取った（下の「配置（backband）」）
- **作り直す前（a1）の値:** `bass-amp-stack` の a1 は 0.799 × 1.550 × 0.462 m、多様体でない辺 33、脚の 1 つが 11 mm 浮く。`equipment-rack` の a1 は 0.872 × 1.200 × 0.837 m、つながった部分 4（キャスターの 1 つが別の塊）、多様体でない辺 67 で、正面の 5 段目の機器が崩れていた
- **ドラムセットの椅子:** 椅子が無いまま採った（司令塔の裁定。ドラムセットとして見分けられ、崩れではない）。作り直すなら、プロンプトの `a padded round drum throne at the back` を、置き場所（スネアの後ろの演者の側）をはっきり書いたものにする（30 クレジット）

Blender の 3 つ（Antigravity の確かめ）:

- `band-riser`: 円柱の台と南の段が床（z = 0）に付き、穴・すき間・裏面の抜けは無い。段の側面・上面と円柱の側面のつなぎ目に、すき間や面の重なりは無い。発光の線は、側面の上端と段の前面の上端だけにある。チェッカーの画像で、上面・側面・段のマス目が正方形で同じ縮尺（高さ 0.5 m に 2 マス、段の 0.25 m に 1 マス）
- `music-stand`: 3 本の脚が床に付き、板は後ろへ 20° 倒れ、表が読む人の側の斜め上を向く。板の裏の継ぎ目の箱に棒が刺さる
- `cable-coil`: 3 重にずれて重なった輪が床に寝て、下の輪から +X へ 0.6 m の直線がつながる
- 直していない小さな所（Blender の作業のレビューで出た指摘）: ケーブルの直線が 1 本目の輪と約 5 cm 重なる。ライザーの側面は面を滑らかにしていない（`smooth=False`）ので、64 分割の円柱が平らな面の並びに見える

### ドラムライザー（backband）

| 項目 | 値 |
|---|---|
| 置き方 | `band-riser`（prototype `band-riser`、名前 `Drum riser`）を (0, 1.8, 0) に、回転なしで置いた |
| 形 | 原点を中心とする円柱。半径 3.0 m（直径 6.0 m）、高さ 0.5 m（ステージの床の上面 y 1.8 から 2.3 まで）。円周は 64 分割 |
| 南の段 | 幅 1.2 m（x −0.6〜+0.6）、z −3.5〜−2.9（奥行き 0.6 m。ライザーの円に 0.1 m 食い込んで継ぎ目をふさぐ）、高さ 0.25 m（上面 y 2.05）。床から 0.25 m を 2 回でライザーの上面に上る |
| 発光の線 | 側面の上端の 0.03 m（y 2.27〜2.30）と、段の前面の上端の 0.03 m（y 2.02〜2.05） |
| mesh と材質 | `RiserTop`（上面）→ `stage-floor-mat`、`RiserSide`（側面）→ `stage-base-mat`、`RiserGlow`（側面の発光の線）→ `tier-glow-mat`、`RiserStep`（段。submesh 2 つ）→ 上面 `stage-floor-mat`・前面と側面 `stage-base-mat`、`RiserStepGlow` → `tier-glow-mat`。新しいテクスチャは作らず、既存の 3 つの材質を参照した（司令塔の裁定） |
| 三角形 | 330（上面 64・側面 128・発光の線 128・段 8・段の発光の線 2）、頂点 597、材質 3、draw sections 6 |

- **UV:** 1 UV 単位 = 1 m（[UV の決まり（surfaces）](#uv-の決まりsurfaces)）。上面は世界の (x, z)（u・v は −3〜3）。側面と発光の線は（弧の長さ, 高さ）で、1 周の u を T（2 m）の整数倍にそろえた: N = round(2π × 3.0 / 2) = 9、u は 0〜18。画像 1 枚が覆う弧の長さは 2π × 3 / 9 = 2.094 m で、T の 2 m より約 4.7% 長い（計算値）。段の面も 1 m 単位で、Antigravity がチェッカーの画像で伸びが無いことを確かめた
- **側面の UV の向き（直していない）:** 外から見て u が左へ増えるので、模様は左右の鏡像になる。#40 の `stage-surfaces-v1` の台の側面と同じ向きで（同じ材質 `stage-base-mat` なので、台とライザーの見た目がそろう）、`stage-base-albedo.png` は文字の無いパネルの模様なので、左右の反転は見分けられない（司令塔の裁定）。直すなら、`blender/stage_surfaces.py` と `blender/band_props.py` の両方で u の向きを反転し、2 つの bundle を書き出し直す（別の変更）
- **衝突判定（`band.json`）:**
  - Slot `band-riser-collider`（名前 `Riser collider`、位置 (0, 2.05, 0)）に `FrooxEngine.CylinderCollider`（key `band-riser-collider-cylinder`）: `Radius` 3.0・`Height` 0.5・`Type` `Static`・`CharacterCollider` true
  - Slot `band-riser-step-collider`（名前 `Riser step collider`、位置 (0, 1.925, −3.2)）に `FrooxEngine.BoxCollider`（key `band-riser-step-collider-box`）: `Size` [1.2, 0.25, 0.6]・`Type` `Static`・`CharacterCollider` true
  - 段の箱の奥行きは、Spec の 0.5 m（中心から 3.0〜3.5 m）ではなく、mesh の範囲（z −3.5〜−2.9 の 0.6 m）に合わせた。見た目と歩ける面を一致させるため（司令塔の裁定）。箱はライザーの円柱の判定にも 0.1 m 重なる。Spec の値に戻すなら、宣言だけで奥行き 0.5・中心 z −3.25 にする
  - 型・メンバー・`Type` の値（`ColliderType`）は `resoloop type query` で確かめた。`stage.json` のステージの床の判定は `Type` を書いていないので、実機の床の `CylinderCollider` を inspect して `Static`・`CharacterCollider` true であることを確かめ、同じ値を明示した
  - 楽器と機材には衝突判定を付けていない（bundle にも無い）
- **後の子へ（ライザーの大きさを変えるとき）:** 見た目は `blender/band_props.py` の定数（`RISER_RADIUS`・`RISER_HEIGHT`・`RISER_STEP_HALF_WIDTH`・`RISER_STEP_Y_FRONT`・`RISER_STEP_Y_BACK`・`RISER_STEP_HEIGHT` など）、衝突判定は `band.json` の 2 つの Slot の `position` と Component の値にある。片方だけを直すと見た目と歩ける面がずれ、エラーは出ない。ライザーの上の物（ドラムセット、y 2.3）の高さも合わせる

**譜面台（`music-stand`）とケーブルの束（`cable-coil`）:**

- 譜面台: 3 本の脚（6 角の断面、直径 0.012 m。床で半径 0.25 m に広がり、高さ 0.35 m で集まる）、高さ 0.35〜1.0 m の棒、0.50 × 0.35 m の板（下端の中心が高さ 1.0 m。鉛直から 20° 後ろへ倒す）と下の受け、板の裏の継ぎ目の箱。全体の高さ 1.33 m、上から見た最大の半径 0.268 m。Spec 2.3 の初期値は高さ 1.1 m の棒だが、実装の棒の上端は 1.0 m（`blender/band_props.py` の `STAND_POLE_Z_MAX`）で、変えた理由は記録に無い。三角形 136。Blender の材質 `BandMetal` → `band-metal-mat`
- ケーブルの束: 半径 0.18 m の輪を 3 重にずらして重ね（断面の半径 0.008 m）、下の輪から +X へ 0.6 m の直線を延ばした。高さ 0.044 m。三角形 2,380。`BandCable` → `band-cable-mat`

### 配置（backband）

宣言は `content/megastage/band.json`。Slot `band`（名前 `Band`、ObjectRoot `band-root`）を `KisarazuMegaStage` の直下に置き、その子に材質 2・衝突判定の Slot 2・置く行 29（計 33）を並べた。Slot の key はすべて `band-` で始まる。名前（`name`）は英語の短い名前（`Guitar 1 amp`・`Rack 1` など）。

**持ち場の考え方（Spec の決定）:**

- ドラムライザーをステージの中心に置き、ドラムセットをその上（y 2.3）に、バスドラムを北へ向けて置く
- 楽器は、ライザーを囲む 6 つの持ち場（φ 50° ギター 1、100° ベース、145° キーボード 1、215° キーボード 2、260° 機材、310° ギター 2）に、外向きに置く
- 北（φ 340°〜20°）は、今あるボーカルのマイクスタンド `mic-stand`（(0, 1.8, 6.0)）と `stage-monitor-w/e` の場所として空けた。南（φ 180°）は、ライザーの段へ上る通り道（幅 1.6 m、中心から 3.0〜6.0 m）として空けた
- 持ち場の中の r（中心からの距離）: アンプ 4.2 m、ギター・ベース 5.3 m（横へ 0.8 m ずらす）、エフェクターのボード 6.0 m、コーラスのマイク 6.6 m、足元のモニター 7.4 m、キーボード 5.5 m、ラック 4.4 m
- 位置は (r sin φ, y, r cos φ) に、持ち場の接線（φ が増える向き (cos φ, −sin φ)）への横のずれ t を足した

**向きの決め方:** 上の「後の子が使う名前と値（backband）」の正面の軸から、次の式で yaw を出した。

| 物 | 向けたい方向 | yaw |
|---|---|---|
| アンプ・ラック | 前面を外（φ の向き） | φ + 180° |
| ギター・ベース | 胴の表を外（客席の側。胴の裏の写りを見せない） | φ + 180° |
| エフェクターのボード | フットスイッチを内（演者の側） | φ + 180° |
| コーラスのマイク | マイクの頭を内 | φ − 90°（`mic-stand` の yaw −90° と同じ式） |
| 足元のモニター | 網を内（`stage-monitor-w/e` は回転なしで網が南を向く） | φ |
| キーボード | 鍵盤の手前を内 | φ |
| 譜面台 | 板の表を、キーボードの演者の立つ所（キーボードと同じ φ、r 4.9）へ | 譜面台からその点への向き |
| ケーブルの束 | 直線を持ち場の外へ（接線の向き） | 直線の向き − 90° |
| ドラムセット | バスドラムを北 | 0 |

**置いた物（`band.json` の 29 行）:** 回転は [0, sin(ψ/2), 0, cos(ψ/2)]（例: yaw −130° は [0, −0.90630779, 0, 0.42261826]）。

| key | prototype | 名前 | 位置 | yaw（°） |
|---|---|---|---|---|
| `band-riser` | `band-riser` | `Drum riser` | (0, 1.8, 0) | 0 |
| `band-drum-kit` | `drum-kit` | `Drum kit` | (0, 2.3, 0.8) | 0 |
| `band-gtr1-amp` | `guitar-amp-stack` | `Guitar 1 amp` | (3.2174, 1.8, 2.6997) | −130 |
| `band-gtr1-guitar` | `electric-guitar` | `Guitar 1 guitar` | (3.5458, 1.8, 4.0196) | −130 |
| `band-gtr1-pedals` | `pedalboard` | `Guitar 1 pedals` | (4.5963, 1.8, 3.8567) | −130 |
| `band-gtr1-mic` | `chorus-mic-stand` | `Guitar 1 chorus mic` | (5.0559, 1.8, 4.2424) | −40 |
| `band-gtr1-wedge` | `stage-monitor` | `Guitar 1 wedge` | (5.6687, 1.8, 4.7566) | 50 |
| `band-gtr1-amp-cable` | `cable-coil` | `Guitar 1 amp cable` | (4.0688, 1.8, 2.6962) | 50 |
| `band-gtr1-pedal-cable` | `cable-coil` | `Guitar 1 pedal cable` | (5.0784, 1.8, 3.2822) | 50 |
| `band-bass-amp` | `bass-amp-stack` | `Bass amp` | (4.1362, 1.8, −0.7293) | −80 |
| `band-bass-bass` | `electric-bass` | `Bass guitar` | (5.3584, 1.8, −0.1325) | −80 |
| `band-bass-pedals` | `pedalboard` | `Bass pedals` | (5.9088, 1.8, −1.0419) | −80 |
| `band-bass-mic` | `chorus-mic-stand` | `Bass chorus mic` | (6.4997, 1.8, −1.1461) | 10 |
| `band-bass-wedge` | `stage-monitor` | `Bass wedge` | (7.2876, 1.8, −1.285) | 100 |
| `band-bass-amp-cable` | `cable-coil` | `Bass amp cable` | (4.6808, 1.8, −1.3838) | 100 |
| `band-bass-pedal-cable` | `cable-coil` | `Bass pedal cable` | (5.7786, 1.8, −1.7805) | 100 |
| `band-gtr2-amp` | `guitar-amp-stack` | `Guitar 2 amp` | (−3.2174, 1.8, 2.6997) | 130 |
| `band-gtr2-guitar` | `electric-guitar` | `Guitar 2 guitar` | (−3.5458, 1.8, 4.0196) | 130 |
| `band-gtr2-pedals` | `pedalboard` | `Guitar 2 pedals` | (−4.5963, 1.8, 3.8567) | 130 |
| `band-gtr2-mic` | `chorus-mic-stand` | `Guitar 2 chorus mic` | (−5.0559, 1.8, 4.2424) | −140 |
| `band-gtr2-wedge` | `stage-monitor` | `Guitar 2 wedge` | (−5.6687, 1.8, 4.7566) | −50 |
| `band-gtr2-amp-cable` | `cable-coil` | `Guitar 2 amp cable` | (−4.0688, 1.8, 2.6962) | 130 |
| `band-gtr2-pedal-cable` | `cable-coil` | `Guitar 2 pedal cable` | (−5.0784, 1.8, 3.2822) | 130 |
| `band-key1-keyboard` | `keyboard-stand` | `Keys 1 keyboard` | (3.1547, 1.8, −4.5053) | 145 |
| `band-key1-stand` | `music-stand` | `Keys 1 music stand` | (2.2126, 1.8, −5.1649) | 27.447 |
| `band-key2-keyboard` | `keyboard-stand` | `Keys 2 keyboard` | (−3.1547, 1.8, −4.5053) | −145 |
| `band-key2-stand` | `music-stand` | `Keys 2 music stand` | (−2.2126, 1.8, −5.1649) | −27.447 |
| `band-rack-1` | `equipment-rack` | `Rack 1` | (−4.2411, 1.8, −1.286) | 80 |
| `band-rack-2` | `equipment-rack` | `Rack 2` | (−4.4252, 1.8, −0.2421) | 80 |

- 数は Spec のとおり: ライザー 1・ドラムセット 1・ギター 2・ベース 1・ギターアンプ 2・ベースアンプ 1・キーボード 2・コーラスのマイク 3・譜面台 2・足元のモニター 3・エフェクターのボード 3・ラック 2・ケーブルの束 6

**Spec の初期値から直した値と、Spec が決めていなかった値:**

- 持ち場の φ・r と yaw の決め方は、Spec の初期値のまま（下の「数値の確かめ（backband）」をすべて満たした）
- **ドラムセットを北へ 0.8 m（z = 0.8）ずらした:** Spec の位置（原点）では、既存のカメラ `center`（(0, 3.4, 0)）がドラムセットの中に入り（mesh の頂点まで 0.083 m）、タムの胴の内側が画面を占めた。`center` はこの子が足したカメラではないので動かさず、ドラムセットを動かした（司令塔の裁定。完了条件の `center` の撮影で写るようにするため）。モデルに椅子が無く、演者の立つ所（ライザーの南の部分）が広くなるので、Spec の「椅子が中心の南側」の意図に反しない。動かした後は、カメラから mesh まで 0.555 m、ドラムセットの凸包の最大の r 2.118 m、凸包の南の端は z ≈ −0.186 で、ライザーの南の部分（z −0.19〜−3.0）が空く（計算値）。戻すなら z を 0 にし、`center` を別の子で動かす
- **ベースの行の名前:** 初めの `Bass bass` を `Bass guitar` に直した（司令塔の裁定）。key `band-bass-bass` は変えていないので、key と名前が食い違う。参照するときは key で探す
- ギターとベースの横のずれ 0.8 m の向き: ギター 1 は北の側（t = −0.8）、ベースはギター 1 の側（t = −0.8）、ギター 2 は北の側（t = +0.8。ギター 1 の鏡像）
- ケーブルの束: ギター 1・ベース・ギター 2 の持ち場に 2 つずつ（アンプのそば: r 4.85・横 0.55 m、ボードのそば: r 6.0・横 0.75 m）。ギターの反対の側に置き、直線を持ち場の外の向き（接線）へ延ばした
- 譜面台: キーボードの横 1.15 m（キーボード 1 は南の通り道の側（t = +1.15）、キーボード 2 はその鏡像）、r 5.5。読む側を演者の立つ所へ向けた（yaw ±27.447°）
- ラック 2 台: 持ち場の中心から横 ±0.53 m（2 台の間 0.176 m）、どちらも yaw 80°（φ 260° + 180°）で 1 列に並べた。間隔はラックの実寸（0.884 × 0.802 m）で取った

### 数値の確かめ（backband）

bundle の mesh（`content/megastage/bundles/<id>-v1/*.mesh.json`）の頂点を宣言の位置と回転で置き、上から見た (x, z) の凸包で計算した（[円形のステージ（round-stage）](#円形のステージround-stage)の「数値の確かめ」と同じ方法）。ライザーは円（半径 3.0）と段の箱（x −0.6〜0.6、z −3.5〜−2.9）。今ある機材は、`props.json` の `$prototype` の 85 行（サブウーファー・ラインアレイ・ドローンを含む全部）を、その行の位置と回転で置いた。計算のスクリプトは Git に入れていない。値は、ドラムセットを北へずらした後（commit `91d56da` の宣言）の計算値。

| 項目 | 条件 | 最小（m） | どこで |
|---|---|---|---|
| 一番低い点 | 床の物 y = 1.8、ライザーの上の物 y = 2.3（差 1e−3 以内） | 差の最大 0.0 | 29 行すべて |
| ライザーの上の物が半径 2.9 m の円の内 | r ≤ 2.9 | 2.1175（凸包の最大の r） | `band-drum-kit` |
| 床の物とライザー（円と段） | 0.3 以上 | 0.9941 | `band-gtr1-amp`・`band-gtr2-amp` |
| 今ある機材: `mic-stand`（宣言の位置） | 1.0 以上 | 2.7856 | `band-riser` |
| 今ある機材: `stage-monitor-w/e` | 0.3 以上 | 3.5247 | `band-gtr1-guitar` と `stage-monitor-e` |
| 今ある機材: `holo-projector` | 0.3 以上 | 5.761 | `band-key1-stand` |
| 今ある機材: ほか | 0.3 以上 | 13.0164 | `band-bass-wedge` と `broadcast-camera-e` |
| 同じ持ち場の物 | 0.15 以上 | 0.1537 | `band-gtr1-pedals` と `band-gtr1-mic`（ベース・ギター 2 も同じ値）。次は `band-rack-1` と `band-rack-2` の 0.176 |
| 持ち場どうし | 0.8 以上 | 1.9858 | `band-drum-kit` と `band-gtr1-amp`（次は `band-gtr2-amp` の 2.0046） |
| 南の通り道（x −0.8〜+0.8、z −6.0〜−3.0） | 重ならない | 1.1458 | `band-key1-stand`・`band-key2-stand` |
| 南のスロープの上端の前（x −1.5〜+1.5、z −24.95〜−21.0） | 重ならない | 15.6404 | `band-key1-stand` |
| 北の扇（φ 340°〜20°、中心から 8.5 m の内）の床の物 | 重ならない | 1.6394 | `band-gtr1-amp` |
| ステージの床の内 | 床の mesh の辺の中点（24.9925 m）より内 | 最大 r 7.6787 | `band-bass-wedge` |
| スポーンの円（中心 (0, −17.0)、半径 2.5）と、ライザー・楽器・今ある機材 | 0.5 以上 | 1.4265 | `holo-projector`。次は `line-array-3`（2.7848。高さ 14.42 m の宙の物）、`broadcast-camera-s`（3.6973）。バンドの物では `band-key1-stand`（9.3523） |
| スポーンの円が床の内 | 中心からの r + 半径 < 24.9925 | 19.5 | — |

- どの項目も条件を満たした
- **北の扇は、床の物だけで確かめた。** ライザーとドラムセットは中心に置く物なので、対象から外した。ドラムセット（z 0.8 が中心で、凸包の最大の r は約 2.1 m）は北の扇の内にある。正面を北へ向けて中心に置くのが Spec の意図で、北のボーカルの `mic-stand` にいちばん近いバンドの物はライザー（2.7856 m）で、ドラムセットはそれより遠い
- **同じ持ち場のボードとコーラスのマイクの間は 0.1537 m**（条件 0.15 の余裕は 3.7 mm）。Spec の初期値（ボード r 6.0、マイク r 6.6）のまま。広げるなら、マイクを r 6.65 にする
- ドラムセットを動かす前（原点）は、ライザーの上の物の最大の r が 1.5077、持ち場どうしの最小が 2.1412（`band-gtr2-amp-cable` と `band-rack-2`）で、ほかの項目は同じ値だった

### スポーン（backband）

ライザー（半径 3.0 m）が、それまでのスポーンの円（中心 (0, 1.81, 0)、半径 4 m）を覆い、スポーンした人がライザーの中に入るので、円を南のホログラム投影機とスロープの間へ動かし、半径を小さくした（Spec の決定。Issue が許した変更）。

| 対象 | 前 | 後 |
|---|---|---|
| `Root/SpawnArea` の位置 | (0, 1.81, 0) | (0, 1.81, −17) |
| `CirclePointGenerator` の `Radius` | 4 | 2.5 |
| `Root/SpawnArea` の回転 | (0, 0, 0, 1) | 変えていない |

- 円の範囲は z −19.5〜−14.5（x −2.5〜+2.5）。ライザー・楽器・今ある機材から 1.4265 m 以上離れ、床の内にある（上の「数値の確かめ（backband）」。計算値）
- 子の `Visual` の光る円盤も新しい中心へ動き、半径 2.5 になった（テンプレートの `ValueCopy` が `Radius` を写す。書いたのは位置と `Radius` だけ）
- 宣言の管理の外の書き込みで、diff には出ない（変えた後の diff は 0 件）。ID・コマンド・前後の値・戻し方は [world-setup.md の「南への移動（2026-12-04）」](world-setup.md#南への移動2026-12-04)
- 向き: 回転 (0, 0, 0, 1) で局所の +Z が北を向き、`OrientUser` が true なので、スポーンした人は北（ホログラム投影機と、その先のライザー・バンド）を向く見込み。実際にスポーンして確かめていない

### カメラ（backband）

`content/main.json` の `cameras` に 4 つ足した（`fieldOfView` 60、1280 × 720。`drones-view` と同じ形）。既存のカメラは変えていない。

| key | 位置 | 狙い | 写すもの |
|---|---|---|---|
| `band-overview` | (0, 7.5, −15.0) | (0, 2.3, 0) | 南の上から、ライザーとまわりの持ち場の全体 |
| `band-drums` | (2.8, 3.6, 6.5) | (0, 2.6, 0) | 北東から、ドラムセットの正面 |
| `band-ring-e` | (9.85, 3.6, 1.7) | (3.0, 2.3, −0.3) | 東から、ギター 1・ベース・キーボード 1 |
| `band-ring-w` | (−9.85, 3.6, 1.7) | (−3.0, 2.3, −0.3) | 西から、ギター 2・機材のラック・キーボード 2 |

- `band-overview`・`band-drums` は Spec の初期値のまま
- `band-ring-e` の Spec の初期値（位置 (9.5, 3.2, −1.0)、狙い (3.0, 2.4, 1.0)）では、`band-bass-wedge`（2.2 m 先）の背が画面の下を大きく塞ぎ、キーボード 1 が左の端で切れた。カメラを φ ≈ 80°（ギター 1 とベースの間）へ移すと、ギター 1・ベース・キーボード 1 が塞がれずに入った。`band-ring-w` は東と対称にした（初期値 (−9.5, 3.2, −1.0)・狙い (−3.0, 2.4, 1.0) では、キーボード 2 が右の端で切れた）
- **今あるカメラとの位置（計算値。この節を書くときに、bundle の頂点を宣言の位置と回転で置いて求めた）:**
  - `center`（(0, 3.4, 0)）と `screens-view-center-n`（同じ位置）は、ドラムセットの外接する箱（x −1.24〜+1.24、y 2.3〜4.0、z −0.186〜1.786）の中にあり、mesh の頂点まで 0.555 m。`center` の撮り直しの所見は下の「反映と撮影（backband）」。上を向く `screens-view-center-n` は撮り直していない。計算値では、その視野（(0, 3.4, 0) から (0, 40.1, 28.8) を向く、縦の画角 90°、16:9）にドラムセットの頂点が約 990 個入り、最も近い頂点まで 0.74 m で、ドラムセットが写り込む見込み（全体レビューの計算。撮り直していない）
  - スクリーンのライブ映像の横の 4 台（`cam-north` など）の狙い (0, 3.3, 0) も、ドラムセットの外接する箱の中にある。ライブ映像は撮り直していない
  - `lighting-view-mic`（(2.4, 3.2, 2.6)）にいちばん近い物は `band-gtr1-amp`（0.491 m）で、物の外接する箱には入らない。撮り直していない
  - `rig-view-corner-sw`（(−4.9497, 3.4, −4.9497)）は `band-key2-keyboard` から 1.494 m で、キーボードはカメラの後ろの側（カメラは南西の支柱を向く）。`band-drums` は `band-gtr1-guitar` から 2.638 m。ほかのカメラは、バンドの物から 3.88 m 以上離れる

### 反映と撮影（backband）

手順は前の子と同じ。`studio_worktree.py run` の `--mode diff` で期待どおりかを見て、`--mode apply` で反映し、もう一度 `--mode diff` で 0 件を確かめた。

**接続先:** `resoloop status` は接続済み（Resonite 2026.11.30.1384、ResoniteLink 0.13.1.0）。`resoloop discover` は 0 件で、セッション名 `Mega Stage` は discover では確かめられなかった。URL で接続し、hierarchy で `Root/KisarazuMegaStage`（`Reso_478A`）と、直下の 31 個の名前が前の子までの記録と同じことで、接続先を確かめた。

**直下の子:** 反映の前に hierarchy で 31 個を確かめた（[ステージの床と台（surfaces）](#ステージの床と台surfaces)の後と同じ）。足す 13 個（`Band` と 12 個の `<prefix>-providers`）は、今ある名前とも、モジュールの名前（`Init`・`Lighting`・`ScreenDrive`・`Crowd`・`Drones`）とも重ならない。反映の後は 44 個で、消えた・名前の変わった子は無く、同じ名前の子も無い。増えた 13 個は、末尾に `band-riser-providers`・`music-stand-providers`・`cable-coil-providers`・`drum-kit-providers`・`electric-guitar-providers`・`electric-bass-providers`・`guitar-amp-stack-providers`・`bass-amp-stack-providers`・`keyboard-stand-providers`・`pedalboard-providers`・`equipment-rack-providers`・`chorus-mic-stand-providers`・`Band` の順に並ぶ。Blender の 3 つの `<prefix>-providers` は中身の無い Slot。

| 変更 | apply の前の diff | apply | apply の後の diff |
|---|---|---|---|
| bundle 12 個・`band.json`・`main.json` の `include` | 作成 333・更新 0・名前の変更 0・削除 0、変更なし 2159 | asset 43 を取り込み、Slot 124・Component 166 を作った（更新 0） | 0 件（変更なし 2492） |
| カメラの直し（`band-ring-e/w`） | 0 件 | Slot・Component・asset とも 0 | 0 件 |
| ドラムセットの位置とベースの名前（commit `91d56da`） | 更新 2（うち名前の変更 1）・作成 0・削除 0、変更なし 2490 | Slot の更新 2 | 0 件（変更なし 2492） |

- 作成 333 の内訳: asset 43（Meshy の 8 種類と `chorus-mic-stand` の mesh とテクスチャ 3 枚で 9 × 4、ライザーの mesh 5、譜面台 1、ケーブルの束 1）、Slot 124、Component 166。Slot と Component は、すべて `Root/KisarazuMegaStage/` の下。今ある Slot・Component の更新・削除・名前の変更は 0
- `main.json` のカメラは宣言の Slot ではないので、カメラを直しても diff には出ない
- 3 つ目の更新 2 件は、どちらもこの子が作った `Band` の下の Slot（`Drum kit` の位置、`Bass guitar` の名前）。`Band` の外の更新は 0 で、2 つの Slot の ID（`Reso_56FFF`・`Reso_57011`）は変わらず、作り直されていない（この子の Slot の更新だけを許した司令塔の裁定の範囲）
- `resoloop validate content/main.json --json`: `ok: true`、issues 0（数は下の「資源（backband）」）。apply が作った Component 166 と、validate の Component の増分 136 の差 30 は、apply が root に足す `AI_GeneratedContent` の数（30）と同じ
- `./scripts/verify.sh </dev/null` は、反映の前・カメラを直した後・ドラムセットを動かした後の 3 回とも終了コード 0

**inspect（作った後）:**

- `Band` は `Reso_56FF4`、子 33（宣言どおり）
- 作った Component 166 個（`Band` の下 130: `ObjectRoot` 30・`AI_GeneratedContent` 30・`PBS_Metallic` 2・`CylinderCollider` 1・`BoxCollider` 1・`StaticMesh` 33・`MeshRenderer` 33。providers の下 36: `StaticTexture2D` 27・`PBS_Metallic` 9）の `Enabled` は、すべて true
- 衝突判定: `CylinderCollider`（`Reso_5705F`）は `Radius` 3・`Height` 0.5・`Offset` (0, 0, 0)・`Type` `Static`・`CharacterCollider` true で、Slot の位置 (0, 2.05, 0)。`BoxCollider`（`Reso_57060`）は `Size` (1.2, 0.25, 0.6)・`Offset` (0, 0, 0)・`Type` `Static`・`CharacterCollider` true で、Slot の位置 (0, 1.925, −3.2)
- 29 行の Slot の位置と回転は宣言の値（float の丸めの差だけ）。つかむ Component は 0
- `MeshRenderer` 33 個の `Mesh` と `Materials` の参照は、どれも null でない。譜面台 2 つは `band-metal-mat`、ケーブルの束 6 つは `band-cable-mat` を参照する。`StaticMesh` 33 個の `URL` はすべて入っている
- diff で `stage-monitor-providers` は変更なしで、`stage-monitor` を新しい key で置いても、provider は重複して作られない

**撮影:** studio worktree の root で `resoloop capture content/main.json --camera <カメラ> --output artifacts/backband-<カメラ>.jpg --url <URL>`。画像は Git の追跡外。ドラムセットを動かした後に、`center`・`band-drums`・`band-overview` を撮り直した。夜の照明のままでも見分けられたので、`show-preset` は使っていない（書いていない）。`show-url`・`show-crowd-motion` にも触れていない。

| 画像 | 写ったもの |
|---|---|
| `backband-center.jpg`（ドラムセットを動かした後） | 演者の座る所から北を見る絵。手前の左右にスネアとフロアタムの胴と皮、中央にバスドラムの裏の皮と、その上にラックタム 2 つ（間に黒い円盤）、左上と右上にシンバル。画面の両端にギター 1・2 のアンプ、右の奥に赤いギターが小さく見え、その先に北の客席と照明の光の筋が写る。北のボーカルのマイクスタンドと `stage-monitor-w/e` は、ドラムセットの陰で見えない。動かす前は、カメラがドラムセットの中に入り、タムの胴の内側が画面を占めた |
| `backband-overhead.jpg` | 120 m の上から。ステージの中央に点がまとまって見えるだけで、種類は見分けられない（1 px が約 0.25 m） |
| `backband-rig-view-stage.jpg` | 南から北を見上げる。ホログラム投影機の先に、ライザー・ドラムセット・アンプ・キーボード・譜面台・マイクが横に並んで写る（小さい）。スクリーンの輪の裏の映り込みにも並びが写る |
| `backband-band-overview.jpg`（動かした後） | 南の上から全体。ライザーと南の段、ドラムセット、ギターアンプ 2、ベースアンプ、ラック 2、キーボード 2 と譜面台、マイク・モニター・ボード・ケーブルの束が、持ち場ごとに輪になって並ぶ。北はボーカルの場所として空いている。ドラムセットはライザーの北の側に寄り、ライザーの南の部分（段の側）が空いて見える |
| `backband-band-drums.jpg`（動かした後） | 北東から。ドラムセットがライザーの北の側にあり、敷物はライザーの上面の内にある。バスドラム・タム・シンバル・ハイハットがはっきり分かる。手前にギターアンプ 2 台（横の取っ手）・赤いギター 2 本・青いベース、奥にラック 2 台 |
| `backband-band-ring-e.jpg`（カメラを直した後） | ベース（青、胴の表と弦が見える）、ベースアンプ（前面と操作面）、ギター 1 のアンプ・赤いギター・ボード・マイク・モニター、キーボード 1 と譜面台、ケーブルの束が塞がれずに写る |
| `backband-band-ring-w.jpg`（カメラを直した後） | ラック 2 台（前面の機器・青いキャスター）、ギター 2 のアンプ・赤いギター・ボード・マイク・モニター、キーボード 2 と譜面台が写る |

- 向きと浮き・沈みの確かめは、追跡外の撮影用の文書（`artifacts/backband-b-cameras.json`、カメラだけを書いたもの）の近くのカメラで撮った（`artifacts/backband-b-<カメラ>.jpg`。どれもドラムセットを動かす前）:
  - 持ち場を横から（`chk-gtr1-side`）: アンプの前面（平らな黒い布）が外（北東）を向き、マイクの頭とモニターの網の斜面が内（ライザーの側）を向く。ボード・ケーブルの束・ギターのスタンドの脚が床に付く
  - 外から（`chk-bass-front`）: ベースアンプの前面と操作面、ベースの胴の表が外を向き、マイクの頭が内を向く
  - 演者の立つ所から外を見る（`chk-gtr2-player`）: ボードのフットスイッチの列が演者の側にあり、マイクの頭とモニターの網が演者を向く
  - キーボードの演者の後ろから（`chk-key1-player`）: 鍵盤と譜面台の板が演者の方を向く。X 字の脚と譜面台の 3 本脚が床に付く
  - 南の上から（`chk-drums-top`）: 敷物がライザーの上面にある。左（西）にハイハット、右（東）にフロアタムで、演者は南に座る向き、バスドラムは北を向く
  - 西の外から（`chk-rack-front`）: ラック 2 台の前面（立体のつまみ・LED）が外を向き、キャスター 4 つずつが床に付く。2 台の間が空いている
  - 真上（`overhead-close`。(0, 22, 0) から真下、画角 50°、1920 × 1080）: 上が北、右が東。6 つの持ち場が輪に並び、北（今あるマイクスタンドとモニター 2 台）と南の通り道は空いている。重なっている物は無い
- 浮き・沈み・重なり・向きの誤りは見つからなかった（ドラムセットを動かした後の撮り直しでも見つからなかった）
- **今ある `stage-monitor` の背の面:** 近くから見ると、網と同じくしゃくしゃの模様に見える（`band-ring-e` の初期値の撮影、`chk-bass-front` の手前）。バンドのモニター 3 台は網を内へ向けたので、客席の側には背が向く。モデル（`stage-monitor-v1`）は変えていない
- **スポーンの光る円盤:** この節を書くときに、`backband-overhead.jpg` の明暗の幅を広げ、#40 の `surfaces-fix1b-overhead.jpg` と比べた。前の画像の中央にあった薄い円は無く、ホログラム投影機の南（中心から南へ約 17 m）に、半径約 2.5 m の小さな薄い円が写る（動かしたスポーンの円盤と見られる）

### 資源（backband）

`report.json` の値。ファイルの大きさは 1 MB = 10^6 B。

| id | 置いた数 | 三角形 | 頂点 | 材質 | draw section | テクスチャ | mesh のファイル | bundle 全体 |
|---|---|---|---|---|---|---|---|---|
| `band-riser` | 1 | 330 | 597 | 3 | 6 | なし | 0.16 MB | 0.17 MB |
| `music-stand` | 2 | 136 | 256 | 1 | 1 | なし | 0.07 MB | 0.08 MB |
| `cable-coil` | 6 | 2,380 | 1,388 | 1 | 1 | なし | 0.50 MB | 0.50 MB |
| `drum-kit` | 1 | 12,000 | 22,052 | 1 | 1 | 3 枚、各 1024 × 1024 | 7.63 MB | 12.13 MB |
| `electric-guitar` | 2 | 5,000 | 5,428 | 1 | 1 | 3 枚、各 1024 × 1024 | 1.92 MB | 5.49 MB |
| `electric-bass` | 1 | 5,000 | 4,928 | 1 | 1 | 3 枚、各 1024 × 1024 | 1.75 MB | 5.32 MB |
| `guitar-amp-stack` | 2 | 3,000 | 2,829 | 1 | 1 | 3 枚、各 1024 × 1024 | 1.00 MB | 4.15 MB |
| `bass-amp-stack` | 1 | 3,000 | 2,790 | 1 | 1 | 3 枚、各 1024 × 1024 | 0.99 MB | 4.12 MB |
| `keyboard-stand` | 2 | 5,000 | 6,499 | 1 | 1 | 3 枚、各 1024 × 1024 | 2.27 MB | 5.12 MB |
| `pedalboard` | 3 | 3,000 | 5,681 | 1 | 1 | 3 枚、各 1024 × 1024 | 1.97 MB | 5.31 MB |
| `equipment-rack` | 2 | 2,942 | 5,234 | 1 | 1 | 3 枚、各 1024 × 1024 | 1.82 MB | 4.31 MB |
| `chorus-mic-stand` | 3 | 6,027 | 7,372 | 1 | 1 | 3 枚、各 1024 × 1024 | 2.59 MB | 6.00 MB |
| `stage-monitor`（既存） | 3 | 5,973 | 8,038 | 1 | 1 | 3 枚、各 1024 × 1024（既存） | — | — |

- **置いた合計（計算値。1 台の値 × 置いた数の和）:** 三角形 111,766、頂点 142,460、draw sections 34（ライザー 6、ほかの 28 行が 1 ずつ）
- **テクスチャ:** 新しいのは Meshy の 8 種類と `chorus-mic-stand` の 27 枚（base color・ORM・normal × 9）。推定メモリ（RGBA8、ミップ込み）は 1 枚 5,592,406 B、1 種類 16.0 MiB で、27 枚で 150,994,962 B（約 144.0 MiB。計算値）。同じ種類を何台置いても増えない。Blender の 3 つはテクスチャを持たず、既存の材質（ライザー）と `band.json` の単色の材質を使う。`stage-monitor` は既存の bundle で、新しい asset は無い
- `chorus-mic-stand` は、`mic-stand` と同じ画像を別の asset として取り込んだ。Resonite が同じ中身を 1 つにまとめるかは確かめていない（まとめないなら、`mic-stand` と同じ 16.0 MiB が別に要る）
- **ファイル:** 新しい 12 個の bundle の合計は 52,698,775 B（約 52.7 MB）、そのうち mesh のファイルが 22.68 MB。最大は `drum-kit` の mesh の 7.63 MB で、どのファイルも 50 MB 未満。書き出しの警告は 12 個とも 0
- **宣言:** `resoloop validate content/main.json --json` の数は、Slot 892・Component 1271・参照 1323、issues 0。[床と段の質感（surfaces）](#床と段の質感surfaces)の後（768・1135・1169）から +124・+136・+154。`limits.expandedNodes`（20000）は変えておらず、上限の issue は出なかった
- **Meshy:** 10 試行で 300（累計 840）

### 確かめていないこと・後の子へ（backband）

- **2 人以上での見え方とスポーン（`show-sync`、#17）:** 楽器・機材・ライザーが、ほかのユーザーにも同じに見えるか。新しいスポーンの円（半径 2.5 m）に、2 人以上が重ならずにスポーンするか。保存して開き直したときのスポーンの位置と、宣言の diff。確かめたのは、1 人（このセッションのホスト）での撮影だけ（利用者の確認を待つ: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「利用者に確かめてほしいこと（show-sync）」）
- **負荷（`finish`、#18）:** 置いた三角形 111,766・draw sections 34・新しいテクスチャ 27 枚（約 144.0 MiB。計算値）の負荷は測っていない。`chorus-mic-stand` の画像が `mic-stand` と別に読み込まれるかも確かめていない
- **スポーンした人の向きと位置:** 実際にスポーンして、北を向くか、円の中の床の上に出るかは確かめていない（回転と `OrientUser` からの見込み）
- **ライザーの段:** 衝突判定の値は inspect で確かめたが、実機で歩いて上ってはいない
- **実機での見た目の好み（利用者の任意の確認）:** ギターとベースの形がよく知られた型に近いこと（名前・ロゴ・文字は無い）、ドラムセットの演者の座る所に椅子が無いこと、ラックの前の面の強い光沢と、後ろにも機器の絵が並ぶこと、ベースアンプの網が後ろの面と同じに見えること。撮影と Blender の描画で確かめただけで、VR で人が見てはいない
- **見えにくかった所・残した所:**
  - 今ある `stage-monitor` の背の面が近くで崩れて見え、バンドのモニターは背を客席へ向ける（上の「反映と撮影（backband）」）
  - `equipment-rack` の a2 も後ろに機器が並ぶ（`a solid closed back panel` が効かなかった）。床の面積 0.884 × 0.802 m は `size_m` より大きい
  - ライザーの側面の UV は外から見て左へ増える（`stage-surfaces-v1` と同じ向き。模様で左右の反転は見分けられない）
  - `pedalboard` のつまみのとがりとくしゃくしゃのパッチケーブル、`drum-kit` のスタンドの付け根の白い塊とスティックが、近くの撮影で目立つかは確かめていない
  - `overhead` ではバンドの物の種類が見分けられない（1 px が約 0.25 m）。近くのカメラ（`band-*`）で確かめた
  - 同じ持ち場のボードとコーラスのマイクの間は 0.1537 m（余裕 3.7 mm）。北の扇の確かめは、ドラムセットを対象から外した
  - key `band-bass-bass` と名前 `Bass guitar` が食い違う
- **今あるカメラと確かめの点:** `center` は、ドラムセットの演者の座る所からの絵になり、北のボーカルのマイクスタンドと `stage-monitor-w/e` はドラムセットの陰で見えない。`screens-view-center-n`、スクリーンのライブ映像（横の 4 台と `cam-top`）、`lighting-view-mic` は撮り直していない（計算値は上の「カメラ（backband）」）。[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の床のむらの 33 点のうち、中心の点はライザーとドラムセットの上になり、半径 6 m の点のうち φ 45°・90°・135°・225°・315° の 5 点は、楽器と機材の mesh の頂点から 0.22〜0.49 m（計算値）。測り直すときは、物にかかる点を替える
- **`resoloop discover`:** 0 件で、セッション名を discover では確かめられなかった（URL と hierarchy の中身で確かめた）
- **この子の対象外:** 楽器を鳴らすこと・つかんで動かすこと・演奏の動き、演奏する人物のモデル、今ある機材の置き直し、音楽の再生と会場の音響、10 人を超える負荷

## 持ち運べる演出パネル（portable-panel）

子 Issue #34（子キー `portable-panel`）。操作卓のパネル（`panel`）とは別に、つかんで持ち運べる演出パネル（`panel-portable`）を作った。担当は Claude Code で、宣言と反映までを行った。宣言は `content/megastage/show.json` の Slot `show` の子（`panel` の後ろ）に足し、`content/main.json` は `limits.expandedNodes` とカメラ 1 つだけを変えた。どちらのパネルも同じ設定値（`show-*`）を読むので、片方で操作するともう片方の表示も変わる。

変わったこと: [持ち運び用のパネルの出し直し（panel-respawn）](#持ち運び用のパネルの出し直しpanel-respawn)で、`panel-portable` を非アクティブのひな形にした（`panel-portable` の宣言は変えず、`panel` の下の `ValueCopy<bool>` が `IsActive` を false に駆動する）。会場で持ち運ぶのは、操作卓のパネルのボタンでモジュール `PanelRespawn` がひな形から複製したパネル（名前 `Panel portable spawned`、宣言の管理の外）で、この節の中身・つかみ方・つなぎ方はそのパネルにも当てはまる。

### 後の子が使う名前と値（portable-panel）

| 項目 | 値 |
|---|---|
| Slot の key・名前 | `panel-portable`・`Panel portable`（`show` の子。`KisarazuMegaStage` の直下の子の数は 44 のまま） |
| 置き場所 | 操作卓の右手の側の、操作卓の外の手前。世界の (−14.49565, 3.15, −15.69773)（下の「位置と管理の外（portable-panel）」） |
| 大きさ | Canvas `Size` 1200 × 800、Slot の scale 0.0005（1 単位が 0.5 mm）で 0.6 × 0.4 m。`panel` の半分 |
| Component の key | root: `panel-portable-rect`（RectTransform）・`panel-portable-canvas`（Canvas）・`panel-portable-root`（ObjectRoot）・`panel-portable-grabbable`（Grabbable） |
| key の決まり | Slot と Component の key は `panel-portable-` で始める（`panel` の木の `panel-` で始まる key は `panel-portable-` に替え、それ以外は頭に `panel-portable-` を付けた。例: `panel-logic-preset` → `panel-portable-logic-preset`、`row-preset` → `panel-portable-row-preset`） |
| recipe の `$with` の key | 頭に `pp-` を付ける（`pp-preset-0`〜`pp-preset-7`・`pp-brightness`・`pp-source-0`〜`pp-source-3`・`pp-camera-0`〜`pp-camera-4`・`pp-url`・`pp-mute`・`pp-crowd-motion`・`pp-bpm`）。生成される key は `uix-choice--pp-preset-0`・`uix-slider--pp-brightness-slider` のようになり、`panel` の `uix-choice--preset-0` と重ならない |

- 付け替えた key どうしが重ならないこと、付け替えた key が `show.json` の既存の key（`panel` を含む）と 1 つも同じでないことを、宣言を作ったときに確かめた
- 後の子が `panel-portable` の下に足すときも、key は `panel-portable-`、`$with` の key は `pp-` で始める
- 見出しは「演出パネル（持ち運び）」。文字の大きさ・行の高さは `panel` と同じ Canvas の単位のままで、実寸は半分になる（`Size` 22 の選択肢は約 11 mm。手に持って 30〜50 cm で読む前提の見込みで、読めるかは確かめていない）

### パネルの木とつなぎ方（portable-panel）

中身は、[演出の設定値と操作パネル（show-panel）](#演出の設定値と操作パネルshow-panel)の「パネル」と、[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「パネル（lighting-presets）」と同じ 8 項目・同じ選択肢・同じつなぎ方（recipe・`ValueCopy<T>`・強調表示の `boolean-state`・消音と揺れの `ValueMultiDriver<bool>`）。選ばれた選択肢の青 (0.10, 0.45, 0.85)・灰色 (0.16, 0.18, 0.24)、文字の大きさと色も同じ。`panel` との違いは次の表のとおり。

| 項目 | `panel` | `panel-portable` |
|---|---|---|
| Slot の scale | 0.001 | 0.0005 |
| Slot の `managedFields` | 無し | `["scale"]`（位置と回転を apply の管理から外す） |
| root の Component | RectTransform・Canvas・ObjectRoot | 同じ 3 つと Grabbable |
| 子 Slot の順 | `Assets`・`Logic`・`Backdrop`・`Content` | `Assets`・`Logic`・`Backdrop`・`Grip`（つかむ所の帯。新しい）・`Content` |
| 見出し | 「演出パネル」 | 「演出パネル（持ち運び）」 |
| `Content` の余白（`OffsetMin`・`OffsetMax`） | (32, 24)・(−32, −24) | (32, 20)・(−32, −92) |
| `Content` の VerticalLayout の `Spacing` | 10 | 6 |
| 見出しの行の高さ（`MinHeight`・`PreferredHeight`） | 56 | 52 |
| まとまりの見出し（照明・スクリーン・観客）の行の高さ | 44 | 40 |

- 帯の分だけ中身の上の余白が 24 → 92 になり、`panel` の行の高さと間隔のまま（12 行で 738）では中身の高さ 688（800 − 92 − 20）に入らないので、上の 4 つの値だけを詰めた。操作の行（プリセット 68・明るさ 52・映すもの 56・カメラ 56・URL 52・消音 52・揺れ 52・BPM 52）の高さは変えず、ボタン・スライダーの当たりの大きさは `panel` と同じ。合計は 52 + 40 × 3 + 68 + 52 + 56 + 56 + 52 + 52 + 52 + 52 + 間隔 6 × 11 = 678（計算値）で、余りは 10
- **同じ設定値を読む:** 2 つのパネルは、どちらも同じ `show-*` の Component（`$member:show-preset.Value` など）を読む。プリセット・映すもの・カメラ・消音・揺れの選択肢とトグルは `state` に同じ設定値を指し、明るさ・BPM・URL は `ValueCopy<T>`（WriteBack true）が同じ設定値から別々の写し先（それぞれのパネルのスライダー・Text）へ写す。写し先は重ならない（変わったこと: [動画の音量のバー（screen-volume）](#動画の音量のバーscreen-volume)で、消音の行（`panel-portable-row-mute`）の子の末尾に、`panel` と同じ形の音量の名前・スライダー（`$with` の key `pp-volume`）・数字を足した。`panel-portable-volume-copy` が同じ `show-volume` を、このパネルのスライダーへ写す。高さ・Canvas の大きさ・帯は変えていない）
- **`panel` の Component を参照しない:** 背景の材質も `panel-portable-front-material`・`panel-portable-rear-material` として、`panel` と同じ値で別に作った。`panel-portable` の下の参照は、`panel-portable-`・`pp-`・`show-`・`uix-…--pp-` のどれかで始まるものだけで、`panel` の key や Component を指すものは 0 件（宣言を作るときの確かめと grep）。`panel` を消したり作り直したりしても持ち運べるパネルは壊れず、8 項目を変えるときは 2 つのパネルの両方を直す
- 宣言は `panel` の木を写して key を付け替える使い捨てのスクリプト（Git に入れていない）で作った。足した行は 816 行で、`panel` とその下、`show-*` は変えていない

### つかむ所（portable-panel）

Canvas の上の端に、つかむ所の帯（key `panel-portable-grip`、名前 `Grip`）を置いた。帯は目印で、操作の要素は置いていない。

| key | 型 | 値 |
|---|---|---|
| `panel-portable-grip-rect` | RectTransform | `AnchorMin` (0, 1)・`AnchorMax` (1, 1)・`OffsetMin` (0, −80)・`OffsetMax` (0, 0)。Canvas の上の端の高さ 80 単位（4 cm）、幅いっぱい（1200 単位 = 0.6 m） |
| `panel-portable-grip-image` | Image | `Tint` (0.30, 0.24, 0.10, 1)（暗い琥珀色。背景・選択肢の灰色・青のどれとも違う色）、`InteractionTarget` false。材質は指定しない |
| `panel-portable-grip-collider` | BoxCollider | `Type` `NoCollision`、`CharacterCollider` false、`Size` (1200, 80, 10)、`Offset` (0, 360, 0)（Canvas の単位。帯の中心は Canvas の中心から上へ 400 − 40 = 360。厚さ 10 単位 = 5 mm で、Canvas の面の前後に 2.5 mm ずつ出る）。作った後の inspect で `IgnoreRaycasts` false・`Mass` 1 |
| 子 `panel-portable-grip-label`（`Label`） | RectTransform・Text | 「つかむ所」、`Size` 26、色 (1.0, 0.88, 0.55)、中央 |
| `panel-portable-grabbable`（root） | `FrooxEngine.Grabbable` | `ReparentOnRelease` true、`Scalable` false（`mic-stand` と同じ）。宣言していない値は、作った直後の inspect で `PreserveUserSpace` true・`DestroyOnRelease` false・`GrabPriority` 0・`EditModeOnly` false・`AllowSteal` false・`DropOnDisable` true・`ActiveUserFilter` `Disabled`・`Receivable` true・`AllowOnlyPhysicalGrab` false（マイクスタンドの節の既定値と同じ） |

- 帯とボタン・スライダー・入力欄の間は 10 単位以上離した。`Content` の上の端は Canvas の上の端から 92 単位で、帯の下の端（80）から 12 単位離れる
- Grabbable は root の `panel-portable` に付けたので、つかむと Canvas ごと動く。この形のため、検証の `uix audit '$slot:panel-portable'` と `capture --frame '$slot:panel-portable'` がそのまま Canvas を指す
- 型・メンバーは Reflection（`type describe`）で確かめた。Grabbable に形や大きさのメンバーは無い。BoxCollider は `Offset`・`Type`・`Mass`・`CharacterCollider`・`IgnoreRaycasts`・`Size` を持ち、`ColliderType` の enum は 11 個（`NoCollision` 0・`Static` 1 など）でマイクスタンドの節と同じ。Canvas は当たりに関わるメンバーとして `AcceptRemoteTouch`・`AcceptPhysicalTouch`・`AcceptExistingTouch`・`IgnoreTouchesFromBehind`・`BlockAllInteractions`・`LaserPassThrough` と、collider を指す `Collider` を持つ
- **Canvas の当たり（inspect で確かめたこと）:** `panel` の Slot には、宣言に無い BoxCollider（`Type` `Static`、`CharacterCollider` false、`IgnoreRaycasts` false、`Size` (1200, 800, 0)、`Offset` (0, 0, 0)）がある。Canvas の `Collider` メンバーが指す collider を Canvas が自分の Slot に足し、`Size` を Canvas の大きさに駆動していると読んだ。`panel-portable` でも、apply の直後の inspect で、root の Slot に同じ値の BoxCollider が Canvas によって足されたことを確かめた（宣言には無く、diff にも出ない）。Canvas の当たりのメンバーは `AcceptRemoteTouch` true・`AcceptPhysicalTouch` true・`IgnoreTouchesFromBehind` true・`LaserPassThrough` false・`BlockAllInteractions` false（`panel` と同じ）
- **Spec の 2 つの場合のうち、「Canvas の collider からもつかめる場合」とした:** Canvas の collider は Grabbable と同じ Slot にあるので、つかむ物は当たった collider の Slot から Grabbable を探して決まると読めば（マイクスタンドの節と同じ読み方）、面のどこからでもつかめる見込み。Resonite ではつかむ入力（グリップ）とボタンを押す入力（トリガー）は別のボタンなので、レーザーで操作するときは、つかんでいる手で誤ってボタンを押すことは起きにくいと読んだ。ただし Canvas の `AcceptPhysicalTouch` が true で、Grabbable の `AllowOnlyPhysicalGrab` は false なので、手を近づけてつかむこともできる見込み（実機では確かめていない）。手で面をつかんだときに指が触れたボタン・選択肢・スライダーが反応するか（手で触れて押す経路）は確かめていない。このため、帯を目印として残し、Canvas の当たりを外す仕組みは足していない。**つかめる範囲は実機で確かめていない。** 帯は目印にとどまり、面のどこをつかめるかは Canvas の `Static` の collider によると読んだだけである。帯の `NoCollision` の collider がレーザーを受けるかも確かめていない
- 帯の collider を Canvas の面の前後にまたがる厚さにしたのは、前からレーザーを当てたときに、帯の所で Canvas の面より先に帯の collider に当たるようにするため（意図）。帯から 10 単位以上離れた要素に、帯の collider の下の面が当たるのは、面の法線から約 63° より傾けて、上から浅い角度（面から約 27° 以下）で当てたときだけ（計算値: 前へ 5 単位出た collider の下の面の端と、10 単位下の要素の点を結ぶ線で tan θ = 10 / 5）
- **帯の collider が `NoCollision` なのは、アバターがぶつからないようにするため:** マイクスタンドの節で、`NoCollision` の collider のアイテムがつかめると判断した根拠（同じセッションの画像のアイテムが同じ形）を、そのまま引いた。実機でつかんではいない。面全体を覆う Canvas の collider は `Static` だが、`CharacterCollider` が false（`panel` と同じ）なので、これもアバターはぶつからない見込み（未確認）

### 位置と管理の外（portable-panel）

- `panel-portable` の Slot に `managedFields` `["scale"]` を書き、位置と回転を apply の管理から外した（`mic-stand` の root と同じ形）。宣言の `position`・`rotation` は、最初の apply で新しく作ったときに宣言の値になったことを inspect で確かめた（下の「反映と撮影（portable-panel）」の表）。消して作り直したときは確かめていない
- **最初の位置:** 操作卓（key `console`、世界の (−14.8492, 1.8, −14.8492)、yaw 45°）の、操作する人（局所の (0, 1.65, −0.75) のあたり）の右手の側（局所の +X）。腰から胸の高さに浮かせ、表を操作する人の側へ向け、上を奥へ少し倒す。局所の (+0.85, **1.35**, −0.35) で、局所から世界へは[パネルの位置](#パネルの位置)の式（cos 45° = 0.70710678）で直した
  - X = −14.8492 + 0.70710678 × 0.85 + 0.70710678 × (−0.35) = −14.49565
  - Y = 1.8 + 1.35 = 3.15
  - Z = −14.8492 − 0.70710678 × 0.85 + 0.70710678 × (−0.35) = −15.69773
- **高さ 1.35 にした理由:** Spec の目安の局所の高さ 1.2 では、操作卓（`mixing-console`）の外接する箱（局所の x ±0.7467・y 0〜1.1・z ±0.4463）と重なった。向きを持った箱どうしの判定と、世界の軸にそろえた外接する箱（AABB）どうしの判定のどちらでも重なる（パネルの下の縁の左の端が、箱の右手前の上の角に入る）。操作卓のそばという条件を保つため、高さだけを 1.35 に上げた（司令塔の裁定）。重ならないことを確かめるために動かしたのは高さだけで、水平の位置と向きは目安のまま
- **回転:** 操作卓の yaw 45°（[0, 0.38268343, 0, 0.92387953]）に、X 軸まわり +30°（[sin 15°, 0, 0, cos 15°] = [0.25881905, 0, 0, 0.96592583]）を yaw × pitch の順に掛けた [0.23911762, 0.36964381, −0.09904576, 0.8923991]（`panel` の 15° と同じ掛け方。15° で同じ計算をすると `panel` の宣言の値と一致した）。表の法線（Canvas の −Z）は、操作卓の局所で (0, 0.5, −0.866)
- 四隅（計算値、世界）: (−14.7785, 2.9768, −15.5563)・(−14.6371, 3.3232, −15.4149)・(−14.3542, 2.9768, −15.9806)・(−14.2128, 3.3232, −15.8392)

重ならない確かめ（計算値。実機の mesh では測っていない）:

- 方法: `props.json` と `band.json` の `$prototype` の行 114 件（props 85・band 29。`material` の行を除く）について、bundle の mesh の頂点の範囲を外接する箱にし、行の `position`・`rotation` で置いた。`panel` は 1.2 × 0.8 の板（厚さ 0）、`panel-portable` は 0.6 × 0.4 で厚さ 5 mm（帯の collider の厚さ）の板とした。上の 2 つの判定の両方で調べた。計算のスクリプトは Git に入れていない
- 決めた位置では、114 件のどれとも、2 つの判定のどちらでも重ならない。操作卓との間は、AABB の y の間が 0.0755 m（パネルの下の縁 2.9755、箱の上 2.9）、箱までの最短が 0.0756 m。余裕は小さい。パネルの下の縁は操作卓の局所の z −0.45・高さ 1.177 で、その下は操作卓の手前の縁（高さ 0.79〜0.81）なので、mesh との実際の間は約 0.35 m 以上の見込み（文書の値からの計算値）
- `panel` とは、AABB の z の間が 0.352 m、最短 0.633 m。そのほか中心の近い物（`spark-machine-s-1`・`subwoofer-14`・`flame-unit-w-0`・`fog-machine-sw`）とは 3.31〜6.04 m 以上離れる。`band.json` の物でいちばん近いのは `band-key2-keyboard`（原点の間 15.99 m）
- ステージの床（y 1.8）より上: いちばん低い角は y 2.9768 で、床より 1.1768 m 上（0.8 m 以上）。ステージの縁の内側: 四隅の中心からの水平の距離の最大は 21.4807 m（半径 25 m の内側）
- 操作する人（局所の (0, 1.65, −0.75)）から、`panel` の四隅と操作卓の画面の面の端への視線は、`panel-portable` の局所の x の範囲（0.55〜1.15）を通らない（視線が z −0.35 の面を横切る x は 0.19〜0.34。計算値）。持ち運べるパネルは、操作卓の画面と `panel` を隠さない

元の位置へ戻す操作は足していない。人がつかんで動かせば足りる（Spec の決め。`mic-stand` と同じ）。

### カメラ（portable-panel）

`content/main.json` の `cameras` に `portable-panel-view` を足した。

| カメラ | 位置 | 狙い | fov | 写すもの |
|---|---|---|---|---|
| `portable-panel-view` | (−16.1927, 3.65, −15.6977) | (−14.6017, 3.2, −15.026) | 60（1280 × 720） | 操作卓（手前の下）、`panel`（左）、`panel-portable`（右）が 1 枚に写る |

- 位置は、操作卓の局所の (−0.35, 1.85, −1.55)（操作する人の目の局所の (0, 1.65, −0.75) から 0.8 m 後ろ・0.35 m 左・0.2 m 上）、狙いは局所の (0.3, 1.4, 0.05)（2 つのパネルの間）を、[パネルの位置](#パネルの位置)の式で直した計算値。1 回目の撮影で 3 つが写ったので、値は変えていない
- カメラの位置は、ステージの中心から水平に 22.5 m（縁の内側）で、操作卓の外接する箱の外（局所の z −1.55 は箱の手前の端 −0.4463 より 1.1 m 手前）
- パネルの表の確かめは、カメラを足さずに `resoloop capture content/main.json --frame '$slot:panel-portable' --view front` で撮った（`panel` と同じ撮り方）

### ノード数（portable-panel）

- `panel-portable` を足した後の `resoloop validate content/main.json --json` は、`APPLY_EXPANDED_NODE_LIMIT` で失敗した（展開後の JSON のノード数 21634、上限 20000）
- `content/main.json` の `limits.expandedNodes` を **20000 から 24000** に上げた。決め方は Spec のとおり、超えた数 21634 に 1 割（2163）を足して 23797、1000 単位に切り上げて 24000。include するファイルには `limits` を書いていない。`main.json` の変更は、この 1 値と `cameras` の 1 項目だけ
- 上げた後の `resoloop validate content/main.json --json`（`--strict` なし）は ok で、Slot 995・Component 1576・参照 1441、issues 0。[バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)の後の記録（892・1271・1323）から +103・+305・+118。`APPLY_COMPONENT_IDENTITY_RISK` を含め、警告は出なかった
- `--strict`（接続先を渡した）も ok（Slot 995・参照 1441、issues 0）で、Component は 1738 と数えられた。`--strict` なしの 1576 と違う理由は調べていない。このため、上の数は `--strict` なしの値を使う
- `./scripts/verify.sh </dev/null` は終了コード 0

### 反映と撮影（portable-panel）

反映の diff・apply は、ワークスペースの main worktree から `studio_worktree.py run`（`--mode diff`・`--mode apply`）で実行した。

- **反映の前の diff:** 作成 409（Slot 103・Component 306。Component には resoloop が root に足す `AI_GeneratedContent` 1 を含む）、asset の作成 0、更新 0・名前の変更 0・削除 0。作成 409 はすべて `Root/KisarazuMegaStage/Show/Panel portable` とその下で、そのパスの外の作成が 0 件であることを grep で確かめた。`Root`・ユーザー・システムの Slot、ほかの Slot は出なかった。カメラは宣言の Slot ではないので diff に出ない
  - 内訳の照合: `panel` の木は今 Slot 101・Component 300（`AI_GeneratedContent` を含む）。`panel-portable` はそれに、帯の Slot 2（`Grip`・`Label`）と Component 6（Grabbable 1・帯の 5）を足した Slot 103・Component 306 で、diff と一致した
- **apply:** `--prune` なし。Slot 103・Component 306 を作り、更新 0。**apply の後の diff は作成 0・更新 0・名前の変更 0・削除 0**
- **直下の子の数:** `KisarazuMegaStage` の直下の子は、反映の前も後も 44 個
- **`Enabled`:** `panel-portable` の下の Component は 308 個（apply が作った 306 のほかに、宣言に無い 2 つ。Canvas の BoxCollider と、URL の入力欄の 2 つ目の TextEditor）で、すべて true（false・欠けは 0）
- **宣言に無い TextEditor:** URL の入力欄（`uix-text-input--pp-url`）に、recipe の `uix-text-input--pp-url-editor` のほか、`Text` が null の TextEditor がもう 1 つある。`panel` の入力欄（`uix-text-input--url`）にも同じ形の 2 つ目があり、作り方の違いではない。どちらも diff には出ない
- **root の Slot（inspect）:** 位置と回転は宣言の値と float の精度で一致し、scale は (0.0005, 0.0005, 0.0005)、`IsActive` true
- **uix audit:** `resoloop uix audit '$slot:panel-portable' --state .resoloop/state/world-kisarazu-megastage.json --strict --depth 8 --max-slots 256` が成功した（指摘 0、観測した Slot 103、`truncated` false。`structuralOnly` true・`verification` partial で、操作は確かめていない）。報告は `artifacts/portable-panel-audit.json`（Git の追跡外）

撮影の所見（画像は `artifacts/`。Git の追跡外）:

- `portable-panel-front.jpg`（`--frame '$slot:panel-portable' --view front`）: 上の端に暗い琥珀色の帯と「つかむ所」の文字が欠けずに写る。その下に見出し「演出パネル（持ち運び）」、照明・スクリーン・観客の見出し、8 項目がすべて Canvas の中に写り、どれも欠けずに読める。プリセットの 8 つも読め（「ゆっくりした明滅」は `panel` と同じく 3 行）、日本語の欠けは無い。BPM の行の下に余白があり、帯と見出しの間も空く。選ばれた選択肢は客電・ライブ映像・北が青、消音「オン」、揺れ「オフ」、明るさ 100%、BPM 120。URL の行には、実機の `show-url` の今の値が表示される（値はここに写さない）
- `portable-panel-rear.jpg`（`--view rear`）: 背面は暗い色の一枚の面で、裏返った文字・操作・帯は見えない。後ろの物は透けない
- `portable-panel-fixed-p0.jpg`（`--frame '$slot:panel' --view front`、比べるため）: 選ばれた選択肢と表示は `panel-portable` と同じ
- `portable-panel-portable-panel-view.jpg`（カメラ `portable-panel-view`）: 操作卓、`panel`、操作卓の右手前に浮く `panel-portable`（上の端の帯が見える）が 1 枚に写る。持ち運べるパネルは操作卓の画面と `panel` に重ならず、隠さない。ステージの中心の方も写る
- これらの画像の URL の行には実機の `show-url` の今の値が写るので、画像を PR や文書に貼らない

**2 つのパネルの一致の確かめ:** observe で、`show-preset`・`show-brightness` の `Value`、2 つのスライダーの `Value`、2 つの数字の表示の `Content`、2 つのパネルのプリセット 8 つの `selected` と面の `Tint` を読んだ。書いたのは `resoloop component set` による `show-preset` と `show-brightness` の `Value` だけ（Component の ID は observe の出力から取った）。`show-url`・`show-crowd-motion`・`show-screen-source` は読んでも書いてもいない（`show-screen-source` を 1・2 にするとスクリーンが `show-url` の外部の URL を読み込むので書かなかった）。

| 段階 | `show-preset` | `show-brightness` | 2 つのパネルの表示（observe） | diff |
|---|---|---|---|---|
| 書く前 | 0 | 1 | どちらも `preset-0` だけが選ばれて青、ほかの 7 つは灰色。スライダーは 1 と 1、数字は「100%」と「100%」 | （apply の後の 0 件） |
| `show-preset` を 6 に | 6 | 1 | どちらも `preset-6` の面だけが青、ほかの 7 つは灰色 | 0 件 |
| `show-brightness` を 0.5 に | 6 | 0.5 | スライダーの `Value` は 0.5 と 0.5、数字は「50%」と「50%」。プリセットは 6 のまま | 0 件 |
| 変えたまま apply し直した | 6 | 0.5 | apply は書き込み 0。apply の後の observe でも 6・0.5・「50%」・`preset-6` だけが青（設定値を既定値へ戻さない） | （apply は書き込み 0） |
| 書く前の値へ戻した | 0 | 1 | 書く前と同じ | 0 件 |

- 6 のときの撮影（`portable-panel-front-p6.jpg`・`portable-panel-fixed-p6.jpg`）でも、どちらも「全体照明」だけが青で、ほかの行も同じ
- 「変えたまま apply し直した」は、受け入れ条件（apply し直しても設定値を既定値へ戻さない）を直接見るために足した段階。diff が 0 件の状態での apply なので、書き込みは 0。パネルの操作（実際のつかむ・押す）で値を変えた後ではない

**管理の外の確かめ:** `panel-portable` の Slot を `resoloop slot set` で動かした。

| 段階 | 位置 | 回転 | diff・apply |
|---|---|---|---|
| 宣言の初期値（apply の直後の inspect） | (−14.49565, 3.15, −15.69773) | (0.23911765, 0.36964384, −0.099045776, 0.8923992) | — |
| 動かした（x を +1 m、回転を yaw −30°） | (−13.49565, 3.15, −15.69773) | (0, −0.25881907, 0, 0.96592593) | diff 0 件 |
| apply（`--prune` なし） | のまま | のまま | 更新 0。元の位置へ戻らない。apply の後の diff 0 件 |
| 宣言の初期の位置と回転へ戻した | (−14.49565, 3.15, −15.69773) | (0.23911765, 0.36964384, −0.099045776, 0.8923992) | diff 0 件 |

- scale は全段階で (0.0005, 0.0005, 0.0005)
- 一時的に書いたのは、`show-preset`・`show-brightness` の `Value` と、`panel-portable` の Slot の位置・回転だけ。すべて書く前の値へ戻し、observe・inspect・diff 0 件で確かめた。作業の最後の状態は diff 0 件、`KisarazuMegaStage` の直下の子 44 個

### 確かめていないこと（後の子へ）（portable-panel）

- **実機でつかむ・離す・レーザーで操作すること（利用者の確認）:** ResoniteLink ではつかめず、UIX のボタンも押せない。確かめる項目: パネルをつかんで動かせるか、面のどこからつかめるか（帯の所だけか、面のどこでもか。上の「つかむ所（portable-panel）」は Canvas の collider によると読んだだけ）、手で面をつかんだときに、指が触れたボタン・選択肢・スライダーが動かないか（帯をつかんだときと、操作の行の上をつかんだときの両方。レーザーでつかむ場合と、手を近づけてつかむ場合を分ける）、離したとき（`ReparentOnRelease` による）に元の親へ戻るか、アバターがパネル（Canvas の `Static` の collider と帯の collider）にぶつからないか、レーザーでの各操作（選択肢・スライダー・入力欄・トグル）、片方のパネルの操作でもう片方の表示が変わること。2 つのパネルの一致は、`component set` で設定値を書いて確かめただけ
- **`show-sync`（#17）:** 2 人での操作と、2 つのパネルの同期。保存して開き直した後の `panel-portable` の位置と値、diff が 0 件か。パネルを操作して値を変えた後の再 apply の diff が 0 件で値が残るか（上の再 apply は、操作ではなく `component set` で書いた値で確かめた）。1 人がつかんでいる間に、ほかの人が操作したとき（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)で、2 つのパネルが同じ 8 つの設定値を読み書きすることと、パネルが書くのは操作したときだけであることを、グラフと宣言から読んだ（読んだ結論。入室時の WriteBack だけは決まっていない）。`show-preset` 9 のときに、2 つのパネルとも選択肢が選ばれない表示になることを実機で確かめた。2 人での操作、パネルで変えた値の再 apply（保存の前の diff）、保存して開き直した後は、利用者の確認を待つ。1 人がつかんでいる間のほかの人の操作は、同じ節の利用者の一覧の任意の項目に入れた）
- **負荷（`finish`、#18）:** パネルが 2 つになり、Slot が 103・Component が 306 増えた。負荷は測っていない
- **手に持ったときの読みやすさ:** 実寸 0.6 × 0.4 m、`Size` 22 の選択肢が約 11 mm で、30〜50 cm で読めるか。撮影の画像で判断しただけで、VR では見ていない
- **ステージの内側からの位置:** 最初の位置が操作する人から使いやすいか、操作卓の mesh との実際の間（約 0.35 m 以上の見込み）は、計算値のままで実機では見ていない
- **見えにくかった所（Task A の報告から）:**
  - 帯の `NoCollision` の collider がレーザーを受けるか。受けるなら帯の所でも、`Static` の Canvas の collider と同じ Grabbable に届く
  - `--strict` の Component の数が 1738 で、`--strict` なしの 1576 と違う理由
  - 「ゆっくりした明滅」は `panel` と同じく 3 行に折り返し、面の上下に約 2.4 単位はみ出す見込み（上下の間隔 6 より小さいので隣の行とは重ならない計算）。撮影では読めた
  - 撮影の画像の URL の行に実機の `show-url` の今の値が写る（画像を貼らない）
  - 宣言に無い Component（Canvas の BoxCollider、URL の入力欄の 2 つ目の TextEditor）が 2 つあり、保存して開き直した後も diff に出ないかは確かめていない（変わったこと: 開き直した後の diff には出なかった。[利用者の確認の結果（show-sync）](#利用者の確認の結果show-sync)）
- **つかんでいる間の diff・apply:** つかむと Slot の親が手の側の Slot に移る。`panel-portable` もマイクスタンドと同じ形（root に Grabbable、`ReparentOnRelease` true、`managedFields` `["scale"]`、`runtimeRelocatable` なし）なので、つかんでいる間に apply すると、宣言の親（`Show`）へ戻される見込み。`relocationTransform` の既定が `local` なら、手に対する局所の位置のまま移るので、パネルが遠くへ飛ぶ見込み（未確認）。位置と回転は管理の外なので、apply し直しても戻らない。diff・apply は、誰も `panel-portable` をつかんでいないときに行う。宣言に `runtimeRelocatable` は付けていない（付けるかどうかは後の子で検討する。付けるときは、同じ Slot の管理する Component に変わらない `identityFields` が要る）
- **手で触れて押す経路の誤操作が出たときの直し方の候補（宣言は変えていない）:** `panel-portable-canvas` の `AcceptPhysicalTouch` を false にして、レーザーだけで操作する。または Canvas の当たりからはつかめないようにして、帯だけをつかむ所にする。どちらも、利用者の実機の確認の結果で判断する
- **この子の対象外:** 複数のユーザーが同時に操作したときの競合、操作できる人の制限、人数分の複製、インベントリへの保存と別のワールドでの利用

### 後の子に持ち越すこと（portable-panel）

- **`show-sync`（#17）:** diff・apply は誰も `panel-portable` をつかんでいないときに行う。diff に `Panel portable` の親の違い（`relocate`）が出たら apply しない。上の「確かめていないこと（後の子へ）（portable-panel）」の 2 人での操作・保存して開き直した後。`panel-portable` の位置は `managedFields` で管理の外なので、保存した位置が開き直した後に残るかは、このときに確かめる（変わったこと: [同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の diff は、`relocate` が出ない状態で行い、apply はしていない。位置が残るかは、利用者の確認を待つ。開き直した後は、宣言の位置と違う所にあったが、保存した位置と同じかは確かめていない。[利用者の確認の結果（show-sync）](#利用者の確認の結果show-sync)）
- **`finish`（#18）:** パネルが 2 つになった分の Slot・Component の数。`limits.expandedNodes` は 24000 で、宣言が超えたら `main.json` のこの値を上げる
- **`panel` を作り直すとき:** `panel-portable` は `panel` の Component を参照しないので、独立して直せる。8 項目を変えるときは、2 つのパネルの両方を直す
- **`console` を動かすとき:** `panel` と同じく、`panel-portable` も `console` を動かしても付いてこない（位置と回転は管理の外で、人がつかんで動かす）。動かした後は、`panel-portable` が操作卓の外接する箱と重ならないか、操作卓の局所の位置で確かめる
- **resoloop を上げるとき:** `panel-portable` も、入っている CLI（resoloop 0.2.0）の recipe から作られる。CLI を上げたら、`panel` と同じく diff に作り直し（`recreate`）が出ないかを確かめる

## 同期と保存後の確認（show-sync）

子 Issue #17（子キー `show-sync`）。利用者は離席中のため、この節は 1 人での構造の確認だけ（エージェントがグラフと宣言を読み、実機を observe・inspect で読んだ）。2 人での確認と、保存して開き直す確認は、利用者の確認を待つ。宣言・`flux/` は変えていない。（変わったこと: 利用者が戻った後、2 人目は用意できず、2 人での確認は行っていない。開き直す確認は利用者が行った（保存したかは聞いていない）。結果は[利用者の確認の結果（show-sync）](#利用者の確認の結果show-sync)）

この節の書き分け: 「実機で確かめた」は observe・inspect・diff の結果、「読んだ結論」はグラフと宣言を読んだ結論、「計算値」は式から求めた値。どれにも当たらないものは「確かめていない」と書く。

### 設定値を書く経路（show-sync）

8 つの設定値について、値を書くものを挙げた（読んだ結論）。パネルの列は、`panel` と `panel-portable` の両方に同じ形である（`panel-portable` の recipe の key は頭に `pp-` が付く）。

| 設定値 | 宣言（`show.json`） | ProtoFlux で書くもの | パネルで書くもの |
|---|---|---|---|
| `show-preset` | `initialFields` 0 | `Init`（0〜7 の外のときだけ 0） | 選択肢 8 つ（`ValueRadio<int>`）。押したとき |
| `show-brightness` | `initialFields` 1.0 | `Init`（0〜1 の外・NaN のときだけ 1.0） | スライダー。`ValueCopy<float>`（WriteBack true）が、スライダーの `Value` が書かれたとき（ドラッグしたとき）に書き戻す |
| `show-screen-source` | `initialFields` 0 | `Init`（0〜3 の外のときだけ 0） | 選択肢 4 つ。押したとき |
| `show-camera` | `initialFields` 0 | `Init`（0〜4 の外のときだけ 0） | 選択肢 5 つ。押したとき |
| `show-url` | `initialFields` 空の文字列 | 無い | 入力欄。`ValueCopy<string>`（WriteBack true）が、Text の `Content` が書かれたとき（打ったとき）に書き戻す |
| `show-mute` | `initialFields` true | 無い | トグル（`ButtonToggle`）。押したとき。表示の `ValueCopy<bool>` は WriteBack false |
| `show-crowd-motion` | `initialFields` true | 無い | トグル。押したとき。表示の `ValueCopy<bool>` は WriteBack false |
| `show-bpm` | `initialFields` 120 | `Init`（60〜180 の外・NaN のときだけ 120） | スライダー。`ValueCopy<float>`（WriteBack true）が、ドラッグしたときに書き戻す |

- **宣言:** 8 つとも値は `initialFields` だけにあり、`fields` には無い。apply が値を書くのは作るときだけ（resoloop の文書の挙動）。値を変えたまま apply し直しても書き込みが 0 で値が残ることは、[持ち運べる演出パネル（portable-panel）](#持ち運べる演出パネルportable-panel)の「2 つのパネルの一致の確かめ」で実機で確かめた（`component set` で書いた値で。パネルの操作で変えた値ではない）。apply はエージェントが行うもので、後から入ったユーザーの操作ではない
- **ProtoFlux:** 設定値を `mutable` で受けるのは `Init` だけ（入力 5 つ。manifest の `init` の binding 5 つ）。入口は `OnStart`（`OnlyHost` = true）で、ホストでグラフが始まるときに 1 回だけ動き、範囲外の値だけを書く。`Lighting`・`ScreenDrive`・`Crowd` は設定値を読むだけ（`mutable` なし）で、`Drones` は設定値を読まない。`ScreenDrive` が同期する値に書くのは、ホストの動画の再生（`vision-video.Playback`）だけで、設定値ではない
- **パネル:** 選択肢とトグルは押したときに、スライダーと入力欄は動かしたとき・打ったときに書く。どれも操作したユーザーの手元から書かれる。表示の driver（`ValueTextFormatDriver<float>`・`BooleanValueDriver<T>`・強調表示の `boolean-state`）と `CheckVisual` は設定値を読むだけ。`ValueCopy<T>` の WriteBack は、写し先（スライダーの `Value`・Text の `Content`）に書き込みがあったときだけ写し元へ書く。スライダーの recipe の `initial`（1.0・120）は、作るときだけの値（`resoloop uix recipe describe slider` の説明）
- **それ以外:** `git grep` で 8 つの key を参照する所を探すと、`docs/` の外では `content/megastage/show.json`・`flux/*.pg`・`flux/resoloop.flux.json` だけだった。実機の `Show` の下の 8 つの Slot は、どれも `ValueField<T>` を 1 個だけ持つ（inspect）。`show-preset` は、9 を書いた約 8 秒後と約 17 秒後に observe し、どちらも 9 のままだった。ほかのものに駆動されてはいない（実機。下の「実機で確かめたこと（show-sync）」）
- **結論（読んだ結論。2 人で確かめたことではない）:** 後から入ったユーザーが、入ってきただけで設定値を初期値に戻す経路は、宣言とグラフには見つからなかった。宣言とグラフの中で設定値に書くのは、パネルを操作したユーザー（後から入ったユーザーも、操作すれば書く）、ホストの `Init`（範囲外のときだけ）、エージェントの apply（作るときだけ）だけである。ほかに、ResoniteLink からの直接の書き込み（`component set`。この節の確認で使った）と、権限のあるユーザーが Inspector で値を書き換える経路がある。入室時の WriteBack は、下の項目のとおり決まっていない
- **読むだけでは決められないこと:** 写し先（スライダーの `Value`・Text の `Content`）は、入ってきたユーザーの手元でも `ValueCopy<T>` が駆動する。入ってきたときに写し先へ書き込みが起き、WriteBack で写し元へ書き戻るか（たとえばスライダーの `initial` の値）は、読んだだけでは決められない。入力欄の Text（`url-text`・`panel-portable-url-text`）の `Content` は宣言で値を持たない（作るときは空）ので、書き戻ると `show-url` が空になり、利用者が入れた URL が消える。下の「利用者に確かめてほしいこと（show-sync）」で、明るさ・BPM・プリセットを既定値以外にしてから 2 人目に入ってもらい、`show-url` が空にならないかも見るのは、このため

### 保存して開き直すとき（show-sync）

読んだ結論と、前の子が実機で確かめたことを分けて書く。開き直しは試していない。（変わったこと: 利用者が開き直した（保存したかは聞いていない）。結果は[利用者の確認の結果（show-sync）](#利用者の確認の結果show-sync)）

- **設定値:** 8 つとも `initialFields` なので、開き直した後に apply し直しても値を戻さない（開き直した後の diff で作成が 0 件のとき。読んだ結論。re-apply の挙動は portable-panel で、開き直す前の同じセッションの中で実機で確かめた）。保存した値が、同期される `ValueField<T>` の値として保存され、開き直した後に残るかは確かめていない
- **位置（管理の外）:** マイクスタンドの root と `panel-portable` の Slot は `managedFields` が `["scale"]` で、apply は位置と回転を書かない。apply し直しても戻らないことは、`slot set` で動かして確かめた（[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)の「つかめるマイクスタンド（lighting-presets）」、[持ち運べる演出パネル（portable-panel）](#持ち運べる演出パネルportable-panel)の「反映と撮影（portable-panel）」）。位置と回転は Slot のふつうの同期される値なので、保存した時の値が開き直した後に残る見込み（確かめていない）。つかんでいる間は親が手の側の Slot に移るので、保存は誰もつかんでいないときに行う
- **`Init.pg`:** 開き直した後、ホストがワールドを始めるときに `OnStart` がホストで 1 回動き、範囲外の値だけを書く。今の値（`show-preset` 7・`show-brightness` 1・`show-screen-source` 0・`show-camera` 0・`show-bpm` 120）はどれも範囲内なので、このまま保存して開き直すと、`Init` は何も書かない（読んだ結論）。範囲外を直す書き込みの経路は、まだ一度も通していない（下の「開き直した後にエージェントが行うこと（show-sync）」）
- **モジュールと駆動:** 5 つのモジュールの Slot は `IsPersistent` true で（hierarchy）、保存に含まれる見込み（変わったこと: 開き直した後も 5 つとも残っていた。[利用者の確認の結果（show-sync）](#利用者の確認の結果show-sync)）。駆動された値（受け口・材質の色・観客の位置）は、開き直した後に各ユーザーの手元で計算し直される（読んだ結論）。表示が動画のときは、ホストの手元で待ちの後に動画の Uri が null から変わるので、`Play` が 1 回書かれる見込み（[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「ProtoFlux（show-screens）」の「動画の再生の状態」）
- **宣言に無い Component:** Canvas が足した BoxCollider と、URL の入力欄の 2 つ目の TextEditor は、今の diff には出ない。開き直した後も出ないかは確かめていない（変わったこと: 開き直した後の diff にも出なかった。代わりに、宣言にある URL の入力欄の TextField 2 つが作成として出た。[利用者の確認の結果（show-sync）](#利用者の確認の結果show-sync)）
- **asset の URL:** 保存して開き直すと、取り込んだ asset の URL が `local://` から `resdb:///` に移ることがある。state に `assetFields` の記録がある Component では、resoloop が移った URL を保てる（同梱スキル `resonite-build` の記述）。今の state で、asset の URL を持つ Component は StaticMesh 266・StaticTexture2D 86・VideoTextureProvider 1 で、そのうち `assetFields` に URL の記録が無いのは、`vision-image`（StaticTexture2D）と `vision-video`（VideoTextureProvider）の 2 つだけ（state を読んで数えた。書き換えていない）。この 2 つは、宣言では URL を持たず（`initialFields` で null）、URL は `ScreenDrive` が駆動する。このため、開き直した後に記録の無い URL で止まる見込みは低い（読んだ結論）。記録の無い asset の URL が移っていたときは、diff か apply が `APPLY_ASSET_MIGRATION_UNVERIFIED` で、書き込みの前に止まる（スキルの記述は「書き込みの前に止まる」だけで、どのコマンドで出るかは書いていない）。止まったときの手順は下の「開き直した後にエージェントが行うこと（show-sync）」（変わったこと: 開き直した後の diff では `APPLY_ASSET_MIGRATION_UNVERIFIED` は出なかった。apply はしていない）

### ユーザーごとに計算するもの（show-sync）

5 つのモジュールのうち、各ユーザーの手元で値を計算するもの（読んだ結論）。食い違いの値は計算値で、2 人では確かめていない。Δt は、2 人の手元のワールドの時刻（`WorldTimeFloat`）の差で、大きさは調べていない。

| モジュール | 手元で計算するもの | 元にする値 | 2 人の見え方の食い違い（見込み） |
|---|---|---|---|
| `Lighting` | 受け口 27 個の Drive | 設定値と `WorldTimeFloat` | プリセット 0・1・5・6・7 は時刻で変わる値が無く、設定値が同じなら同じ値。2・3・4 は Δt に比例し、Δt 0.1 秒あたり、水平の首振りの角が最大約 1.0°（2）・2.4°（3）、上下の首振りの角が最大約 1.2°（3）、明るさの波（`_levelWave` の項）が最大 0.067（3）・0.071（4）、色相が 4.5°（3）ずれる（計算値） |
| `ScreenDrive` | Drive 10 個と、選択・URL の待ち（ユーザーごとの Store） | 設定値、`WorldTimeFloat`（模様の波）、`WorldTimeDouble`（待ち） | 表示・カメラ・URL は、設定値が同じなら同じ。切り替わるのは、各ユーザーの手元に設定値の変化が届いてから 0.4 秒（URL は 1.5 秒）後で、届いた時刻の差だけずれる。模様の波は Δt 0.1 秒あたり最大 0.008（0.8〜1.0 の幅の中。計算値）。途中で入ったユーザーの手元では、待ちの Store が 0 と空から始まるので、設定値が 0 でなければ、最初の 0.4 秒は表示 0（ライブ映像）・カメラ 0（北）・プリセット 0 の模様の色で、その後に今の設定値の表示になる。動画・画像は約 1.5 秒後から映る。動画の再生の書き込みはホストだけなので、途中で入ったユーザーが動画を先頭へ戻すことは無い（読んだ結論）。動画の再生位置が 2 人でそろうかは確かめていない |
| `Crowd` | 拍の数と選択の待ち（ユーザーごとの Store）、Drive 12 個 | 各ユーザーの `DeltaTime` の積み上げ、設定値 | 拍の数は、そのユーザーの手元でグラフが始まったときに 0 から積み上がるので、位相はユーザーごとにそろわない（設計どおり）。食い違いは最大で、上下 0.06 m、左右の回転の角 0.00088 rad（片側 0.00044 rad の逆向きどうし。下段の客席の後ろの壁（半径 113.2 m）で約 10 cm）、ペンライトの明るさの波 0.8（0.2 と 1.0）（計算値）。今は `show-crowd-motion` が false で揺れと波が止まっているので、食い違わない。途中で入ったユーザーの手元では、最初の 0.4 秒だけ揺れてから止まる（読んだ結論） |
| `Drones` | Drive 32 個（16 台の位置と向き） | `WorldTimeFloat` だけ | 時刻が同じなら同じ位置。Δt 0.1 秒あたり、水平に最大 0.30 m、上下に最大 0.05 m（速さの上限 3.0 m/s・0.5 m/s からの計算値） |
| `Init` | 無い（ホストだけが、始まるときに 1 回） | — | — |

- UIX の表示（選ばれた選択肢の青、スライダーの位置、数字）も、各ユーザーの手元で、同期される設定値から駆動される。設定値が同じなら同じ表示になる（読んだ結論）

### 実機で確かめたこと（show-sync）

確かめたのは 2026-12-04、このセッションのホスト 1 人。接続先はセッション `Mega Stage`。observe・inspect・hierarchy は studio worktree の root で、`--state .resoloop/state/world-kisarazu-megastage.json --url ws://localhost:<ポート>` を付けて実行した。

- **反映前の diff:** ワークスペースの main worktree から `studio_worktree.py run` の `--mode diff`。作成 0・更新 0・名前の変更 0・削除 0、変更なし 2901。`relocate` は出なかった（マイクスタンドと `panel-portable` を誰もつかんでいない）
- **8 つの設定値（observe）:** `show-preset` 7・`show-brightness` 1・`show-screen-source` 0・`show-camera` 0・`show-url` 空でない（作業の前からの値。値はここに写さない）・`show-mute` true・`show-crowd-motion` false・`show-bpm` 120
- **モジュール（hierarchy・inspect）:** `KisarazuMegaStage` の直下の子は 44 個（portable-panel の後と同じ）。そのうち 5 つが `Init`・`Lighting`・`ScreenDrive`・`Crowd`・`Drones` の Slot で、どれも親が `KisarazuMegaStage`、`IsActive` true、`IsPersistent` true。各モジュールの Slot の直下の子は `Init` 52・`Lighting` 825・`ScreenDrive` 205・`Crowd` 284・`Drones` 1075 個で、どのモジュールも、子の `Assets: Templates` だけが `IsActive` false だった
- **`Show` の下（inspect）:** 8 つの設定値の Slot は、どれも `ValueField<T>` を 1 個だけ持つ。`Panel`・`Panel portable` も `Show` の直下にあり、`IsActive` true

範囲外のプリセットの表示（書いたのは `show-preset` の `Value` だけ。`resoloop component set <ID> Value <値> --url ws://localhost:<ポート>`、Component の ID は observe の出力から取った）:

- 選んだ受け口: 照明の受け口のうち、プリセットで値が変わり、プリセット 0 では時刻で変わらないもの 3 つ（`beam-material.TintColor`（光の筋の位相 0 の色）・`light-yoke-0.Value`（ヨークの回転）・`stage-light-color.Value`（実際のライトの色））。`Lighting.pg` のプリセット 0 は、首振りの速さ・明るさの波・虹色がどれも 0 なので、3 つとも時刻で変わらない。書く前のプリセット 7 とも値が違うので、9 を書いたときの変化が見える
- 足して読んだもの: ペンライトの材質 `penlight-material-0.TintColor`（`Crowd` の範囲外の扱い。`show-crowd-motion` が false なので時刻で変わらない。`Crowd.pg` は 7 もプリセット 0 として扱うので、7 と 9 の区別には使えない）と、2 つのパネルのプリセットの選択肢 16 個の `selected`
- 各段階は、書いてから 3 秒以上待って observe で読んだ（`Crowd` の選択の待ち 0.4 秒より長く）。色は Linear で、`a` はどれも 1

| 段階 | `show-preset` | `beam-material.TintColor` | `light-yoke-0.Value` | `stage-light-color.Value` | `penlight-material-0.TintColor` | 選ばれた選択肢（`panel`・`panel-portable`） |
|---|---|---|---|---|---|---|
| 書く前 | 7 | (0, 0, 0) | [0, 0, 0, 1] | (0.06, 0.058, 0.055) | (3.4, 3.4, 3.2) | どちらも `preset-7` だけ |
| 9 を書いた（2 回読んだ） | 9 | (0.165, 0.15675, 0.14025) | [0, 1, 0, −4.37 × 10⁻⁸] | (1, 0.95, 0.85) | (3.4, 3.4, 3.2) | 16 個とも false（どれも選ばれていない） |
| 0 を書いた | 0 | (0.165, 0.15675, 0.14025) | [0, 1, 0, −4.37 × 10⁻⁸] | (1, 0.95, 0.85) | (3.4, 3.4, 3.2) | どちらも `preset-0` だけ |
| 7 に戻した | 7 | (0, 0, 0) | [0, 0, 0, 1] | (0.06, 0.058, 0.055) | (3.4, 3.4, 3.2) | どちらも `preset-7` だけ |
| プリセット 0 の計算値（明るさ 1） | — | (0.165, 0.15675, 0.14025) | [0, 1, 0, 0]（β = 180°） | (1, 0.95, 0.85) | (3.4, 3.4, 3.2)（0 の色 × 4.0） | — |

- 9 のときの 4 つの受け口の値は、プリセット 0 を書いたときの値と同じで、`Lighting.pg`・`Crowd.pg` のプリセット 0 の計算値とも合った（ヨークの w の −4.37 × 10⁻⁸ は cos 90° の float の誤差）。2 つのパネルでは、どの選択肢も選ばれていない表示になった
- 不具合は見つからなかった
- 戻したこと: 最後に `show-preset` を書く前の 7 に戻した。observe で、21 の値（`show-preset`・4 つの受け口・16 個の `selected`）が書く前とすべて同じになり、8 つの設定値も書く前と同じだった（`show-url` は空でないまま）。戻した後の diff も作成・更新・名前の変更・削除 0、変更なし 2901
- 書かなかったもの: `show-preset` のほかの設定値と、Slot の位置。この子の制約で、書いてよいのは `show-preset` の `Value` だけだったため、スクリーンの模様（`show-screen-source` 3）の色の範囲外の扱いと、範囲外の `show-screen-source`・`show-camera`・`show-bpm` は試していない。グラフでは、`show-screen-source` の範囲外の値は 0（ライブ映像）として扱われ、URL を provider に渡すのは 1・2 のときだけなので、範囲外の値と 3 は URL を渡さない（読んだ結論。`ScreenDrive.pg` の `_srcIn`・`_videoUri`・`_imageUri`）

### 確かめていないこと（show-sync）

この節で確かめていないことを、行き先ごとに分ける。`finish`（#18）は、この一覧を引き継ぐ。

利用者の一覧に入れたもの（下の「利用者に確かめてほしいこと（show-sync）」）:

- 入室時の WriteBack: 2 人目が入っても、明るさ・BPM・プリセットが初期値に戻らず、`show-url` が空にならないか
- パネルの各操作（選択肢・スライダー・入力欄・トグル）がもう 1 人にも見えることと、2 つのパネルの表示が食い違わないこと
- パネルで変えた値の再 apply（保存の前の diff が 0 件か）と、保存して開き直した後の値・位置・diff（変わったこと: 開き直した後の diff・値・位置は読んだが、保存の前の値・位置を記録していないので、保存したものが残ったかは確かめていない。[利用者の確認の結果（show-sync）](#利用者の確認の結果show-sync)）
- `Init.pg` が範囲外の値を直すこと（保存の前に `show-preset` 9・`show-bpm` 0 を書く。台帳の裁定で許された場合だけ）（変わったこと: 範囲外の値を書かずに開き直したので、確かめていない）
- マイクスタンドと持ち運べるパネルの位置が 2 人に同じに見えること、開き直した後も残ること、マイクスポットの光が付いてくること（変わったこと: 開き直した後、どちらも宣言の位置と違う所にあった。2 人での見え方と光は確かめていない）
- 歩行とスポーン（縁から落ちて戻れる、スロープ、ライザーや楽器の中に入り込まない）と見た目（スピーカーの近くからの見え方を含む）を、2 人で見ることと、開き直した後に見ること（変わったこと: 開き直した後は、利用者が問題無いと伝えた。見た項目の内訳は聞いていない。2 人では見ていない）
- ドローンが 2 人に同じ辺りに見えること

任意の確認として一覧に足したもの:

- 観客の揺れとペンライトの波の 2 人での見え方と、BPM のスライダーをドラッグしたときに揺れが跳ばないこと
- 動画: 2 人目の手元でも再生されること、途中で入ったユーザーの再生位置、実際の動画での 8 面の左右・上下の向き、URL 欄を打ったときの 1.5 秒の待ち
- 1 人が持ち運べるパネルをつかんでいる間に、もう 1 人が操作したとき

この子では扱わず残すもの:

- **範囲外の `show-screen-source`・`show-camera` と、模様（`show-screen-source` 3）での範囲外のプリセットの色:** この子の制約で、書いてよいのは `show-preset` だけだった。グラフでは、範囲外の値と 3 は URL を渡さない（読んだ結論）
- **`show-bpm` の NaN と 180 を超える値:** 保存の前に書く値は 0 だけにした（パネルのスライダーの範囲は 60〜180）。NaN を ResoniteLink で書けるかは確かめていない。`Init.pg`・`Crowd.pg` は、どちらも「60 以上かつ 180 以下」でないときに 120 にするので、NaN と 180 を超える値は 0 と同じ枝を通る（読んだ結論）
- **`ScreenDrive`・`Drones`・`Crowd` が動いていること:** `ScreenDrive`・`Drones` は、Slot の `IsActive` までしか確かめていない（駆動された値の変化は見ていない）。`Crowd` は、ペンライトの色が計算値と合ったが、試した 7・9・0 は `Crowd` ではどれもプリセット 0 なので、値の変化は見ていない。プリセットを変えて受け口の値が変わることを見たのは `Lighting` だけ。開き直した後に、エージェントが `Drones`・`ScreenDrive` を見る（下の「開き直した後にエージェントが行うこと（show-sync）」）。`Crowd` は、利用者の確認（パネルの操作で観客が変わること、揺れを ON にしたときの揺れ）で分かる（変わったこと: 開き直した後、`drone-pos-0` が 2 回の observe で変わり、`Drones` が動いていることを確かめた。`ScreenDrive` の駆動された値は、今の表示では既定の値と区別できず、確かめていない。`Crowd` は今もプリセット 0 の値を見ただけ）
- **モジュールの Slot の ID の形:** 5 つのモジュールの Slot の ID は、宣言から作った Slot（`Reso_` で始まる）と形が違う（Flux の deploy が作ったもの）。同期と保存への影響は分からない。開き直した後の hierarchy で、5 つが残ることを見る（変わったこと: 開き直した後も 5 つとも残っていた。[利用者の確認の結果（show-sync）](#利用者の確認の結果show-sync)）
- **Δt の大きさ:** 2 人の手元のワールドの時刻の差は測っていない。上の「ユーザーごとに計算するもの（show-sync）」の食い違いは、Δt 0.1 秒あたりの計算値
- **ホストが抜けたときの動画の再生の書き込み:** 新しいホストで書かれるかは確かめていない。この子の Spec に入っていない

### 利用者に確かめてほしいこと（show-sync）

実行する順に並べる。各項目の後ろに、何を見れば確かめたことになるかを書く。デスクトップでは、つかむのは右クリック（左クリックではつかめない）。

手順 1（2 人目が入る前の準備。1 人で）:

- パネルで、明るさを 100% 以外、BPM を 120 以外、プリセットを 0 以外にする。URL 欄は今のまま（空でない）にしておく。エージェントが observe で 8 つの値を記録する（`show-url` は空でないことだけ）

手順 2（2 人で確かめる）:

- **後から入ったユーザーが設定を初期値に戻さない:** 2 人目が入った後も、2 人のパネルが手順 1 の値のままで、URL 欄が空にならない。エージェントが observe で、8 つの値が手順 1 と同じで、`show-url` が空でないままかを確かめる（値は写さない）
- **パネルの操作がもう 1 人にも見える:** 1 人が、2 つのパネルのどちらかでプリセット・明るさ・カメラを変え、揺れのトグルを押すと、もう 1 人の手元でも、2 つのパネルの青い選択肢・数字・トグルの表示と、照明・スクリーン・観客が同じに変わる
- **入力欄:** 表示がライブ映像のまま、1 人が URL 欄の末尾に 1 文字足すと、もう 1 人のパネルの URL 欄にも同じ文字が出る。見たら、足した文字を消して元に戻す（ライブ映像の間は、URL は読み込まれない。読んだ結論）
- **2 つのパネルの表示:** 1 人が操作卓のパネル、もう 1 人が持ち運べるパネルを操作しても、2 つのパネルの表示が食い違わない（同時に押したときの競合は対象外）
- **マイクスタンドと持ち運べるパネルの位置:** 1 人がつかんで動かして離した位置が、もう 1 人にも同じ所に見え、プリセット 7（マイクスポット）の光が動かした位置に付いてくる
- **ドローン:** 2 人で同じドローンを見て、同じ辺りに見える
- **歩行とスポーン:** 2 人とも円形の床の縁まで歩け、落ちたらアリーナの床で止まり、スロープで戻れる。スポーンしたときに、ライザーや楽器の中に入り込まず、2 人が重ならない
- **見た目:** スクリーン・観客とロープ・スピーカー・トラスと照明・床の質感・バックバンドの楽器と機材が、2 人に同じに見える。スピーカーは近くからも見て、すき間・面の向き・底面の浮きが気にならない
- **（任意）観客の揺れ:** 揺れを ON にすると、2 人の手元で揺れとペンライトの波が動く（位相がそろわないのは設計どおり）。BPM のスライダーをドラッグしても、揺れが跳ばない
- **（任意）動画:** 動画を映すと 2 人目の手元でも再生され、2 人の再生位置がおおむね合う。実際の動画で、8 面の左右・上下の向きが正しい。動画を映している間に URL 欄を打つと、打ち終えて約 1.5 秒たってから切り替わる
- **（任意）つかんでいる間の操作:** 1 人が持ち運べるパネルをつかんでいる間に、もう 1 人がそのパネルを操作しても、操作が効き、2 つのパネルの表示が合う

手順 3（保存の前の準備）:

- パネルで、明るさを 50%、カメラを 2 にする。開き直した後に値が残ることの確かめに使う。パネルで変えるので、次の diff が、パネルで変えた値の再 apply の確かめを兼ねる
- マイクスタンドと持ち運べるパネルを、元と違う所へ動かして離す
- 誰もつかんでいないときに、エージェントが diff を実行する。作成・更新・名前の変更・削除・作り直しが 0 件なら、apply し直しても、パネルで変えた値と動かした位置を戻さない
- （台帳の裁定で許された場合だけ）エージェントが `component set` で `show-preset` を 9、`show-bpm` を 0 にする。`Init.pg` の確かめに使う。保存までの間、照明はプリセット 0、観客は BPM 120 として動く
- 誰もつかんでいないときに保存する

手順 4（保存して開き直して確かめる）:

- **エージェントに伝える:** 開き直したら、パネルを操作する前にエージェントに伝え、diff と observe を確かめさせる（下の「開き直した後にエージェントが行うこと（show-sync）」）。`Init.pg` が直した値を、パネルの操作で上書きする前に読むため
- **設定値が残る:** 明るさ 50%・カメラ 2 が、2 つのパネルに出る
- **位置が残る:** マイクスタンドと持ち運べるパネルが、手順 3 で置いた所にある。エージェントが `Init.pg` の確かめ（下の「開き直した後にエージェントが行うこと（show-sync）」）を終えた後に、プリセット 7（マイクスポット）を選ぶと、光がマイクスタンドに付いてくる
- **見た目:** 手順 2 の「見た目」のものが、開き直す前と同じに見える
- **歩行とスポーン:** 縁まで歩け、落ちたらアリーナの床で止まり、スロープで戻れる。スポーンしたときに、ライザーや楽器の中に入り込まない
- **パネルの操作と演出:** 2 つのパネルの選択肢・スライダー・トグルが効き、照明・スクリーン・観客・ドローンが動く

2 人目を用意できないときは、手順 1・2 を飛ばして手順 3・4 だけを行い、下の「利用者の確認の結果（show-sync）」に「1 人での構造の確認だけ」と記録したままにする。

### 開き直した後にエージェントが行うこと（show-sync）

- **接続先:** Resonite を起動し直すとポートが変わることがあるので、`resoloop discover` で探し、セッション名と `KisarazuMegaStage` の中身で確かめる
- **diff:** 誰もマイクスタンドと `panel-portable` をつかんでいないことを利用者に確かめてから（変わったこと: panel-respawn の後は、`panel-portable` は非アクティブのひな形で誰もつかめないので、確かめるのはマイクスタンドだけ。下の「変わったこと（panel-respawn）」）、ワークスペースの main worktree で `studio_worktree.py run` の `--mode diff` を実行する。作成・更新・名前の変更・削除・作り直し（`recreate`）が 0 件で、`STABLE_COMPONENT_AMBIGUOUS` が出ないことを確かめる。`relocate`（`Mic stand`・`Panel portable` の親の違い）が出たら、apply せずに止まる。`STABLE_COMPONENT_AMBIGUOUS` が出たら、apply せず、state を変えずに止まって報告する（同梱スキル `resonite-build` にある、state をバックアップしてキーを消す手順は行わない）。そのほかの変更が出たときも、apply せずに中身を報告する（変わったこと: 1 回目の開き直しでは、URL の入力欄の TextField 2 つの作成が出た。この 2 件だけが出たときの戻し方は、下の「利用者の確認の結果（show-sync）」の「次に開き直したとき」）
- **asset の URL が `resdb:///` に移って止まったとき（`APPLY_ASSET_MIGRATION_UNVERIFIED`）:** state を消さない・手で書き換えない。変えた `$asset:` の宣言から対応を推測しない。止まった asset の identity を inspect で確かめ、確かめた `resdb:///` の URI を宣言の asset の source に明示してから、diff をやり直す（同梱スキル `resonite-build` の記述）。宣言の変更になるので、直す前に司令塔に報告して止まる。書き込みが途中で止まったときは、checkpoint を残したまま、同じ宣言でやり直す
- **observe・inspect:** パネルが操作される前に読む。8 つの設定値が保存の前の値のままか（上の「利用者に確かめてほしいこと（show-sync）」の手順 3 で変えた明るさ 0.5・カメラ 2 を含む。範囲内の値。手順 3 で書いた範囲外の値（`show-preset` 9・`show-bpm` 0）を除く。それらは次の項目で確かめる）と、`show-url` が空でないままか（値は写さない）。`KisarazuMegaStage` の直下の子の数と、5 つのモジュールの Slot（`IsActive`）。`drone-pos-0.Value` を 2 回読んで値が変わることと、`vision-material.TintColor` が今の表示に合うこと（ライブ映像なら白）。上の「実機で確かめたこと（show-sync）」の受け口が、今のプリセットの値に従うこと。マイクスタンドと `panel-portable` の位置が、利用者が置いた所のままか
- **`Init.pg` が範囲外の値を直すことの確かめ:** 範囲外の値を書いてから保存しないと確かめられない。保存の前に（上の手順 3）、エージェントが `component set` で `show-preset` を 9、`show-bpm` を 0 にし（そのときの台帳の裁定で許された場合だけ。この子では `show-bpm` を書いていない）、利用者が保存して開き直した後に、パネルが操作される前に observe で 0・120 に直ったことを確かめる。直っていなければ `Init` の不具合として報告する（`Lighting`・`ScreenDrive`・`Crowd` は範囲外を 0・120 として表示するので、見た目には出にくい）。範囲外の値を書かずに開き直したときは、確かめていないまま残す
- **変わったこと（panel-respawn）:** [持ち運び用のパネルの出し直し（panel-respawn）](#持ち運び用のパネルの出し直しpanel-respawn)の後、持ち運ぶパネルは宣言の外の `Show/Panel portable spawned`（diff に出ない）で、`panel-portable` は非アクティブのひな形（誰もつかめず、位置も変わらない）になった。上の observe・inspect の位置の確かめと、上の「利用者に確かめてほしいこと（show-sync）」の「持ち運べるパネル」は、ひな形ではなくこの Slot（hierarchy・find で名前から ID を探す）で見る（diff の前の「つかんでいない」の確かめは、マイクスタンドだけでよい。読んだ結論）。開き直したときに `PanelRespawn` の `FireOnValueChange<int>` が発火すると、出したパネルは最初の位置へ呼び戻されるので、手順 4 の「位置が残る」は出したパネルについては成り立たないことがある（発火するかは確かめていない）。下の「次に開き直したとき」の `__text` の戻し方が直すのは宣言の TextField だけ（`$slot:uix-text-input--pp-url` はひな形に解決される）なので、戻した後に、出したパネルの URL の入力欄の TextField の `__text` も inspect で確かめる。空なら、利用者の許可を得て出したパネルを消し、ボタン（または `panel-respawn-request`）で出し直せば、直したひな形から作り直せる（戻す前に出し直すと、`__text` が空のひな形が複製される。どちらも読んだ結論）。今のモジュールの Slot は、上の 5 つと `ScreenSpin`・`PanelRespawn` の 7 つ

### 利用者の確認の結果（show-sync）

確かめたのは 2026-12-04。利用者はデスクトップで 1 人。

- **2 人での確認:** 行っていない。2 人目を用意できなかったので、1 人での構造の確認だけ（利用者の判断）
- **開き直す確認（利用者）:** 利用者がワールドを開き直し、問題は無いと伝えた。保存したか、どの保存を開いたか、見た項目の内訳は聞いていない。手順 3 の準備のうち、明るさ 50%・カメラ 2 は開き直した後の値（下）に出ておらず、範囲外の値は書いていない
- **接続先:** 開き直した後、ResoniteLink のポートが変わった。`resoloop discover` で探し、セッション名 `Mega Stage` で確かめた

開き直した後にエージェントが確かめたこと（実機）:

- **diff（1 回目）:** 作成 2・更新 0・名前の変更 0・削除 0、変更なし 2899。`relocate`・`recreate`・`STABLE_COMPONENT_AMBIGUOUS`・`APPLY_ASSET_MIGRATION_UNVERIFIED` は出なかった。作成の 2 件は、2 つのパネルの URL の入力欄の TextField（`uix-text-input--url-input`・`uix-text-input--pp-url-input`）。apply はしていない（apply すると、TextField が 1 つの Slot に 2 つになる見込み。読んだ結論）
- **作成が出た理由（inspect と、読んだ結論）:** TextField と TextEditor の ID は、state に記録した ID から振り直されていた。TextField は残っていて、`Editor` も宣言の TextEditor を指していたが、`__text`（入力欄の Text への参照）が空になっていた（inspect）。`__text` が空になった理由は確かめていない。型の情報（`resoloop type describe`）には保存の対象かの印が無く、保存されない値かも分からない。resoloop は、ID が変わった Component を探し直すときに、state に記録した参照（`Editor`・`__text`）の先がすべて合う Component だけを候補にする（ResoLoop のソースを読んだ結論）ので、`__text` が空の TextField を宣言の TextField と見なさなかったと読める。`__text` は、同梱スキル `resonite-uix` の recipe の定義（`recipes/text-input.json`）が TextField の `fields` に書く参照で、state の記録では `$component:url-text`（持ち運べるパネルは `$component:panel-portable-url-text`）を指す。宣言の recipe を同じ key の Component の明示に書き換え、TextField の `fields` から `__text` を外しても、diff は作成 2 件のままだった（state の記録で探すため。試した後に宣言を戻した）
- **戻したこと:** 利用者の決定で、エージェントが `resoloop component set <TextField の ID> __text <Text の ID> --url ws://localhost:<ポート>` で、2 つの TextField の `__text` を、TextField の `Editor` が指す TextEditor の `Text` の参照先（入力欄の子の Slot `Text` にある Text。`url-text`・`panel-portable-url-text`）へ戻した。書く前の値は、どちらも空。inspect で `__text`・`Editor` の参照先を確かめ、diff が作成・更新・名前の変更・削除 0、変更なし 2901 に戻った
- **8 つの設定値（observe）:** `show-preset` 0・`show-brightness` 1・`show-screen-source` 0・`show-camera` 0・`show-url` 空でない（値は写さない）・`show-mute` false・`show-crowd-motion` false・`show-bpm` 120。どれも範囲内。`show-preset`・`show-mute` は、作業の前（上の「実機で確かめたこと（show-sync）」の 7・true）から変わっていた。保存したか、どの保存を開いたか、開き直した後に利用者がパネルを操作したかを確かめていないので、保存した値が残ったことの確かめにはしない
- **モジュール（hierarchy）:** `KisarazuMegaStage` の直下の子は 44 個で、同じ名前の子は無い。5 つのモジュールの Slot は、どれも `IsActive` true
- **値（observe）:** `drone-pos-0.Value` を 2 回読むと値が変わった（`Drones` が動いている）。`vision-material.TintColor` は白で、今の表示（ライブ映像）に合うが、既定の値と区別できないので、`ScreenDrive` が駆動したかは確かめていない。上の「実機で確かめたこと（show-sync）」の受け口 3 つとペンライトの材質の色は、プリセット 0 の計算値と同じだった（`Lighting`・`Crowd` は、プリセット 0 の値だけを見た）
- **位置（inspect）:** マイクスタンドと `panel-portable` は、どちらも宣言の位置とは違う所にあった。開き直す前の位置は記録していないので、保存した位置と同じかは確かめていない
- **`Init.pg` が範囲外の値を直すこと:** 範囲外の値を書かずに開き直したので、確かめていない

次に開き直したとき:

- 同じ作成 2 件が出る見込み（2 回目の開き直しは確かめていない）。（変わったこと: 2026-12-04 の 2 回目の開き直しでも、同じ作成 2 件が出た。そのとき、出したパネル（`Show/Panel portable spawned`）の URL の入力欄の TextField も `__text` が空だった。出したパネルは宣言の外なので、diff には出ない。hierarchy で `Show/Panel portable spawned` の下の URL の入力欄（ひな形と同じ名前の Slot）を探し、下の 1〜3 と同じ手順（`Editor` が指す TextEditor の `Text` の参照先へ戻す）で戻す。2026-12-04 は、利用者の許可（「3 つともつなぎ直す」）を得て、司令塔が 3 つとも戻した。[仕上げの確認（finish）](#仕上げの確認finish)の「開き直した後に読んだこと（finish）」）apply はしない。2026-12-04 の利用者の決定は、その日の開き直しで戻すことへの決定なので、次に戻すときは、書く前に利用者の許可を得る。許可を得たら、上の「戻したこと」の手順で戻す。戻すのは、diff の作成・更新・名前の変更・削除がこの 2 件の作成だけで、`recreate`・`relocate`・`STABLE_COMPONENT_AMBIGUOUS`・`APPLY_ASSET_MIGRATION_UNVERIFIED` が出ないときに限る。誰も入力欄を使っていないときに行う
  1. `$slot:uix-text-input--url`・`$slot:uix-text-input--pp-url` を inspect（`--members`）し、TextField の ID と、`__text` が空であること、`Editor` が指す TextEditor を確かめる
  2. その TextEditor の `Text` の参照先（子の Slot `Text` にある Text）の ID を確かめる。同じ Slot にある 2 つ目の TextEditor（`Text` が空のもの）は使わない
  3. `component set` で `__text` をその ID にし、inspect で参照先を確かめ、diff が 0 件に戻ることを確かめる
- ほかの変更が混じっているとき、`__text` が空でないとき、TextField が 1 つの Slot に 1 つでないとき、`Editor` が指す TextEditor の `Text` が空のときは、書かずに止まって報告する
- recipe・探し直し方の直しは、この子では扱わない。ResoLoop の Issue（usaturn/resoloop の #35。recipe `text-input` の入力欄を、開き直した後の diff が作り直そうとしないようにする）で扱う

`finish`（#18）へ引き継ぐもの:

- 2 人での確認（上の「利用者に確かめてほしいこと（show-sync）」の手順 1・2 と、「確かめていないこと（show-sync）」の 2 人で見る項目）（変わったこと: `finish` でもしていない（利用者は 1 人だけ）。未確認のまま残す。[仕上げの確認（finish）](#仕上げの確認finish)）
- `Init.pg` が範囲外の値を直すこと（変わったこと: `finish` でも確かめていない（範囲外の値を書いて保存していない）。[仕上げの確認（finish）](#仕上げの確認finish)）
- 保存した値と位置が、開き直した後に残ること（保存の前の値・位置を記録してから、保存して開き直す）（変わったこと: `finish` の開き直しでは、出したパネルが最初の位置と回転にあった（開き直しで戻ったのか、置いたままだったのかは分からない）。保存の前の値・位置と比べる確認は、確認の項目に入れていない。[仕上げの確認（finish）](#仕上げの確認finish)の「開き直した後に読んだこと（finish）」）
- 開き直した後の歩行・見た目の項目ごとの確認（今回は内訳を聞いていない）と、`ScreenDrive` が駆動した値（変わったこと: `finish` の利用者の確認 8 で、開き直した後に、アリーナの外へ歩いてもスロープからステージへ戻れることを確かめた。見た目は、確認 4〜6（パネルの文字・ライブ映像のカメラ「南」・スピーカーと機材の近くからの見え方）だけ。`ScreenDrive` が駆動した値は読んでいない。[仕上げの確認（finish）](#仕上げの確認finish)）
- 開き直すたびに出る見込みの、URL の入力欄の TextField の作成 2 件の扱い（上の「次に開き直したとき」。直しは usaturn/resoloop の #35）（変わったこと: `finish` の開き直しでも出て、出したパネルの TextField も空だった。利用者の許可を得て 3 つとも戻した。[仕上げの確認（finish）](#仕上げの確認finish)の「開き直した後に読んだこと（finish）」）

## 上空のスクリーンの回転（screens-spin）

上空のスクリーン（Slot `vision`。bundle `vision-frame-v2` の枠 `VisionFrame` と画像の面 `VisionScreen`）を、会場の中心を通る鉛直の軸のまわりに、上から見て時計回りに 1 周 300 秒でゆっくり回した（Issue #49、子キー `screens-spin`）。回転は、ProtoFlux（`flux/ScreenSpin.pg`、module `ScreenSpin`）がワールドの時刻から各ユーザーの手元で計算し、`Screens` の下の受け口を通して `vision` の回転を駆動する。形は[警備ドローン（drones）](#警備ドローンdrones)と同じ。Meshy は使っていない（消費 0）。

- **宣言で変えたもの:** `content/megastage/screens.json`（`Screens` の最後の子に、受け口をまとめる Slot `vision-spin-drivers` を足した）、`content/megastage/bundles/vision-frame-v2/fragment.json`（`scripts/bundle_fragment.py` の既存の引数 `--root-unmanaged rotation` を足して作り直した）
- **ProtoFlux で変えたもの:** `flux/ScreenSpin.pg`（新しく作った）、`flux/resoloop.flux.json`（`screen-spin` の行を足した）
- **変えていないもの:** `screens.json` の `vision` の行（`$with` の `rotation` [0, 0, 0, 1] は、新しく作るときの値として残した）、`vision-display` の下（材質・映すもの・音の出口・ライブ映像のカメラ `cam-*`）、`blender/vision_frame.py`、`vision-frame-v2` の mesh・`model.apply.json`・`report.json`、`flux/` のほかの `.pg` と manifest のほかの行、`content/main.json`（カメラと `limits`）、ほかの宣言のファイル、`scripts/`
- 角度 φ は北（+Z）から東（+X）へ測り（ほかの節と同じ）、回転は [x, y, z, w]。t はワールドの時刻（秒）

### 後の子が使う値（screens-spin）

子キー `screens-rim`（縁を逆向きに回す）・`finish`（#18）と、スクリーンの方位を使う子が使う。

| 項目 | 値 |
|---|---|
| 回るもの | Slot `vision`（名前 `Center hung vision`、`Screens` の下）。子の `VisionFrame`・`VisionScreen` は、`vision` の中では回転なしのまま、`vision` と一緒に回る |
| 軸 | `vision` の原点を通る Y 軸。`Screens` と `vision` の位置は (0, 0, 0)、`Screens` の回転は無いので、会場の中心を通る鉛直の軸 |
| 周期と角速度 | T = 300 秒（1 周）、ω = 2π / 300 rad/s = 1.2°/s |
| 向き | 上から見て時計回り（北 +Z から東 +X へ。φ が増える向き） |
| 角度 | a(t) = 2π × frac(t / T)（frac は小数部分。t = 0 で 0） |
| 回転 | [0, sin(a/2), 0, cos(a/2)]（Y 軸まわりだけ） |
| 時刻の読み方 | `WorldTimeDouble` で読み、t / T の小数部分を double のまま求めてから float にする（下の「時刻の読み方と桁落ち（screens-spin）」） |
| 継ぎ目と面の中心の方位 | 継ぎ目は φ = 45° + 90°k + a(t)、面の中心は φ_c + a(t)（φ_c = 0°・90°・180°・270°）。止まっていたときの値（[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「後の子が使う値（round-screens）」）に a(t) を足す |
| 速さ | 内向きの面（r 28.80）で 0.603 m/s、外向きの面（r 29.40）で 0.616 m/s、枠の外側（r 29.50）で 0.618 m/s（計算値） |
| 管理の外の値 | `vision` の root の回転。root の `managedFields` は `position`・`scale` だけで、apply は回転を書かない |
| 受け口をまとめる Slot | key `vision-spin-drivers`（名前 `Vision spin drivers`）。`Screens` の最後の子 |
| 向きの受け口 | `$member:vision-spin-rot.Value`。Component `vision-spin-rot`（`[FrooxEngine]FrooxEngine.ValueMultiDriver<floatQ>`）を、`vision-spin-drivers` の子の Slot `vision-spin-rot-slot`（名前 `Vision spin rot`）に置いた。`Drives`（`fields`）は `$slot-member:vision.Rotation` の 1 つ。`Value` は `initialFields` で [0, 0, 0, 1] |
| モジュール | manifest の行 `screen-spin`（`source` `ScreenSpin.pg`、`module` `ScreenSpin`）。入力は無い。出力は `Rot`（floatQ）の 1 つで、binding は `$member:vision-spin-rot.Value` を `mode` `drive` で駆動する。この `Value` は `ScreenSpin` だけが駆動する |
| 回らないもの | `vision-display` の下（`vision-material` などの映すもの、音の出口 `vision-video-slot`、ライブ映像のカメラ `cam-*`）、トラス、ムービングライト、ドローン。どれも `vision` の外にある（hierarchy） |

`screens-rim` が縁を逆向きに回すとき（読んだ結論。作っていない）:

- 同じ T と同じ時刻の読み方で、角度の符号を逆にする: a_rim(t) = −a(t)、回転 [0, −sin(a/2), 0, cos(a/2)]。スクリーンと縁の見かけの角速度の差は 2.4°/s（計算値）（変わったこと: 縁は同じ T ではなく、1 周 15 秒・毎秒 24° で逆向きに回した。下の注記）
- 縁の Slot を `vision` の子に置くと、`vision` の回転が加わるので、縁の Slot には −2a を与えることになる。`vision` の外に置けば −a のまま
- `vision-spin-rot.Value` を別のモジュールから駆動しない（1 つの member を駆動するモジュールは 1 つだけ）。縁の受け口は別の key で足す

（変わったこと: [スクリーンの縁の虹色のリング（screens-rim）](#スクリーンの縁の虹色のリングscreens-rim)で、縁のリング `vision-rim` を `vision` の外（`Screens` の子）に置き、同じ時刻の読み方で、利用者の指示によりスクリーンの 20 倍の速さで逆向きに回した（a_rim(t) = −2π × frac(t / 15)、毎秒 24°、1 周 15 秒。見かけの角速度の差は 25.2°/s）。受け口は別の key の `vision-rim-rot` で、`vision-spin-rot` は変えていない。その節の「後の子が使う値（screens-rim）」）

### 式と向き（screens-spin）

- a(t) = 2π × frac(t / T)、T = 300 秒。t = 0 で a = 0 で、宣言の `rotation` [0, 0, 0, 1] と同じ（φ0 = 0）
- 回転 [0, sin(a/2), 0, cos(a/2)]。Y 軸まわりに a 回すと、+Z が (sin a, cos a) へ移る（[警備ドローン（drones）](#警備ドローンdrones)の「向き（drones）」と同じ決まり）ので、a が増えると北が東の側へ回り、上から見て時計回りになる
- 向きは撮影でも確かめた: 真上から撮る `overhead` の画像で、継ぎ目の方位が画像の上から時計回りに増えた（下の「反映と撮影（screens-spin）」）
- a が 2π から 0 に戻るとき、四元数の符号が変わる（[0, 0, 0, −1] から [0, 0, 0, 1] へ）が、同じ回転なので、回転は途切れない
- 明るさは変えない。継ぎ目がある方位を通るのは 75 秒に 1 回（継ぎ目 4 か所、1.2°/s。計算値）で、点滅にはならない

### 時刻の読み方と桁落ち（screens-spin）

- `WorldTimeFloat`（`Lighting.pg`・`Drones.pg` の時刻）をそのまま ω 倍すると、時刻の float の刻みが角度の刻みになる。刻みは 131,072 秒（約 36.4 時間）から 0.0156 秒、262,144 秒（約 72.8 時間）から 0.031 秒、524,288 秒（約 145.6 時間）から 0.0625 秒で、0.0625 秒は 0.075° に当たる（[警備ドローン（drones）](#警備ドローンdrones)の「決めたこと（drones）」の時刻の精度と同じ数え方）
- `ScreenSpin.pg` は、時刻を `WorldTimeDouble` で読み、t / T を double で求め、`Floor_Double` で引いた小数部分（0〜1）を `Cast_double_To_float` で float にし、π を掛けて a/2 にする。float にする値はいつも 0〜1 なので、その刻みは 2^−24 以下（角度にして約 0.00002°）。π を掛けた a/2 の float の丸めも加わり、1 フレームの差の誤差は、1 周（300 秒）を 10 秒ずつ 30 の窓に分けて 90 fps のフレームで見た最大で 0.000037°（計算値。下の表の後）
- 計算値: `ScreenSpin.pg` の式を double と float の型のとおりに写し、90 fps で隣り合うフレームの角度の差を、10 秒（900 フレーム）ずつ求めた（計算のスクリプトは Git に入れていない）。比べた式は `WorldTimeFloat` × ω

| t（秒） | `ScreenSpin.pg` の式: 1 フレームの角度の差 | ω / 90 との差の最大 | 比べた式: 1 フレームの角度の差 | 比べた式で動かないフレーム |
|---|---|---|---|---|
| 0 | 0.013332〜0.013335° | 0.000002° | 0.013332〜0.013335° | 0 / 900 |
| 86,400（24 時間） | 0.013332〜0.013335° | 0.000002° | 0.006993〜0.020983° | 0 / 900 |
| 604,800（1 週間） | 0.013332〜0.013335° | 0.000002° | 0〜0.111907° | 740 / 900 |
| 1,000,000 | 0.013315〜0.013351° | 0.000019° | 0〜0.111910° | 793 / 900 |

- ω / 90 = 0.013333°。`ScreenSpin.pg` の式の刻みの誤差は、どの時刻でも 0.001° 以下だった。a が 2π から 0 に戻るフレーム（604,800 秒の近く）でも、差は 0.013323° だった
- 86,400・604,800 は T の整数倍なので、表のこの 2 行の 10 秒は、t = 0 の行と同じ位相（frac 0〜0.033）しか見ていない。位相を変えると誤差は大きくなり、a/2 が π に近い所（290・86,690・604,795・605,090 秒からの 10 秒）で 0.000029°、86,400 秒からの 1 周を 10 秒ずつ 30 の窓で見た最大は 0.000037°（計算値）。0.001° 以下は変わらない
- 比べた式の 1 週間での刻みの最大（0.1119°）が 0.075° より大きいのは、時刻の刻みに、float の角度（約 12,667 rad）の丸めが加わるため（計算値）

### ProtoFlux（screens-spin）

manifest `flux/resoloop.flux.json` の行 `screen-spin`（`source` `ScreenSpin.pg`、`module` `ScreenSpin`）。`KisarazuMegaStage` の直下に Slot `ScreenSpin` として置かれる。ノードは 14 個（deploy の後の inspect で数えた。モジュールの Slot の直下は、ノード 14 と `Assets: Heap`・`Assets: Templates` の 16）。

| name | source | 入口 | 処理するユーザー | 値の種類 |
|---|---|---|---|---|
| `screen-spin` | `ScreenSpin.pg`（module `ScreenSpin`） | 無い（データフローだけ。出力の Drive が消費者） | 各ユーザーが手元で評価する | 入力は無い。出力 1 つは Drive。Local・Store・impulse は無く、同期する値には書かない |

（変わったこと: [スクリーンの縁の虹色のリング（screens-rim）](#スクリーンの縁の虹色のリングscreens-rim)で、出力 `RimRot`（floatQ。binding は `$member:vision-rim-rot.Value` を `mode` `drive` で駆動）とその計算（t / 15 の小数部分）を足し、出力は Drive 2 つになった。`Rot` とその計算は変えていない。ノードは 30 個。その節の「回転の式と仕組み（screens-rim）」）

- 使ったノード: `WorldTimeDouble`・`Floor_Double`・`Cast_double_To_float`・`Sin_Float`・`Cos_Float`・`Pack_FloatQ` と、double・float の四則（`resoloop flux node search`・`flux node describe` で確かめた）。式と向きは `ScreenSpin.pg` の冒頭のコメントに書いた
- モジュールの名前: [照明の演出（show-lighting）](#照明の演出show-lighting)の「ProtoFlux」の決まりのとおり、`KisarazuMegaStage` の直下に `ScreenSpin` という名前の Slot を宣言で足さない。Flux-SDK はファイル名とモジュールの名前が同じことを求めるので、ファイル名も `ScreenSpin.pg` にした。最初の deploy の前に、直下の子が 44 個で、`ScreenSpin` という名前の子が無いことを hierarchy で確かめた
- 1 つの member を駆動するモジュールは 1 つだけ。`vision-spin-rot` の `Value` は `ScreenSpin` だけが駆動し、`ScreenSpin` はほかのモジュールの受け口を駆動しない
- `flux validate-manifest` は ok（`init` port 5・binding 5、`lighting` 29・29、`screens` 17・17、`crowd` 15・15、`drones` 32・32、`screen-spin` 1・1）。`flux check flux/ScreenSpin.pg --project flux` は診断 0
- 最初の deploy（宣言の apply の後）: `screen-spin` が `create`（理由「module has no deploy state」。`moduleSlotIdBefore` は無い）。ほかの 5 つ（`init`・`lighting`・`screens`・`crowd`・`drones`）は、前例の `no-op` ではなく `update`（理由「source or transitive dependency changed」）になり、モジュールの Slot が作り直された（理由は下の「決めたこと（screens-spin）」）。bindings はすべて member に解決され、`screen-spin` の `Rot` は floatQ の `vision-spin-rot` の `Value` に解決された
- 最初の deploy の後（実機）: `KisarazuMegaStage` の直下は 45 個になり、増えたのは `ScreenSpin` だけで、消えた子は無い（hierarchy）。6 つのモジュールの Slot は、どれも `IsActive` true。`ScreenSpin` の下の Slot は 19 個、Component は 26 個（`Assets: Templates` の下を含む。inspect の `--depth 4`）で、Component はすべて `Enabled` true、非アクティブな Slot は `Assets: Templates` の 1 つだけ（`Drones` と同じ形）。出力の Drive の参照の先は、deploy の結果の binding の `targetId` と一致した（inspect）。作り直された 5 つのモジュールは、下の「作り直された 5 つのモジュール（screens-spin）」
- コメントだけを直した後の deploy（最終レビューの指摘で、`ScreenSpin.pg` の冒頭のコメントの時刻の精度の文を直したとき。変えた行がコメントだけであることは `git diff` で確かめた）: `screen-spin` だけが `update`（理由「source or transitive dependency changed」）で、ほかの 5 つは `no-op`（理由「source and transitive dependency hashes match deploy state」。モジュールの Slot の ID は前と後で同じ）。`ScreenSpin` の Slot は作り直され（ID が変わった）、`KisarazuMegaStage` の直下は 45 個のまま（名前の集合も同じ。hierarchy）。新しい `ScreenSpin` は `IsActive` true で、直下 16・Slot 19・Component 26（すべて `Enabled` true）、Drive の参照の先は `vision-spin-rot` の `Value`（binding の `targetId` と一致。inspect）。直した後も、受け口の値は変わり続けた（observe 2 回で、1.72 秒に 2.04°。ω × 1.72 秒 = 2.06°）

### 作り直された 5 つのモジュール（screens-spin）

- **起きたこと（実機）:** 最初の deploy で、`init`・`lighting`・`screens`・`crowd`・`drones` の 5 つが、前例の `no-op` ではなく `update`（理由「source or transitive dependency changed」）になり、モジュールの Slot が作り直された（Slot の ID が変わった）。5 つのソースと manifest のその行は変えていない（`git diff`）。消えた子は無く、bindings はすべて解決され、deploy は成功した。同じセッションでの 2 回目の deploy（コメントだけを直した後）では、5 つとも `no-op` だった（上の「ProtoFlux（screens-spin）」）
- **理由（ResoLoop のソースを読んだ結論）:** `src/RLoop.Flux/FluxManifestOrchestrator.cs` では、deploy の状態に記録するハッシュは、ソースのハッシュに、解決した binding（target の ID を含む）を足して求め、記録と違えば作り直す。記録した親の Slot の ID が今の親と違うときと、（モジュールの Slot を探し直す手段が無いときは）記録したセッションの ID が今と違うときも作り直す。理由の文字列「source or transitive dependency changed」は、記録があるときの作り直しのどれにも同じものが出る。[同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)でワールドを開き直した後、target の ID が振り直された（例: state に記録した `vision` の ID と、今の実機の ID は違う）。親の Slot の ID とセッションの ID も変わった見込みで、どの条件で作り直しになったかは、deploy の前の記録を残していないので分からない。読んだソースが、使った CLI（0.2.0）と同じ版かは確かめていない
- **作り直しの後に確かめたこと（実機。どれも読むだけで、書き込みはしていない）:**
  - モジュール（hierarchy・inspect の `--depth 4 --members`）: 6 つのモジュールの Slot は、どれも親が `KisarazuMegaStage`、`IsActive` true。非アクティブな Slot は、どのモジュールも `Assets: Templates` の 1 つだけ。Component の `Enabled` は 6 つとも全部 true（`Init` 79・`Lighting` 947・`ScreenDrive` 280・`Crowd` 350・`Drones` 1209・`ScreenSpin` 26 個）。直下の子の数は `Init` 52・`Lighting` 825・`ScreenDrive` 205・`Crowd` 284・`Drones` 1075 で、[同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「実機で確かめたこと（show-sync）」（作り直しの前）と同じ
  - Drive の参照: 各モジュールの下の Drive の参照の先は、deploy の結果の drive の binding の `targetId` と全部一致した（`Lighting` 27・`ScreenDrive` 10・`Crowd` 12・`Drones` 32・`ScreenSpin` 1。`Init` は drive が無い）
  - 照明（`Lighting`）: 受け口 27 個（`light-yoke-<p>`・`light-head-<p>` の `Value`、`beam-material`・`beam-material-<p>` の `TintColor`、`stage-light-color`・`wash-light-color`・`mic-spot-color` の `Value`）を、06:00:46 と 06:01:13（UTC）から 2 回 observe した。今のプリセットは 0（明るさ 1）で、`Lighting.pg` のプリセット 0 には時刻で変わる値が無い（首振りの速さ・明るさの波・虹色が 0）ので、2 回とも同じ値だった。値はプリセット 0 の計算値と合った: ヨーク 8 つが [0, 1, 0, −4.37 × 10⁻⁸]（β = 180°）、ヘッド 8 つが [0.34202012, 0, 0, 0.9396926]（φ = +40°）、光の筋の色 8 つが (0.165, 0.15675, 0.14025)（色 × 0.3 × 0.55）、実際のライトが (1, 0.95, 0.85)、床のライトとマイクスポットが (0, 0, 0)。プリセット 0 では、作り直した `Lighting` が駆動している値と、前の駆動の最後の値が残っている場合とを、値からは見分けられない。駆動していることは、上の Drive の参照の一致で確かめた
  - ドローン（`Drones`）: `drone-pos-0`・`-4`・`-8`・`-12` を、06:00:55 と 06:01:22（UTC）から 2 回 observe した。4 台とも位置が変わった（2 回の間の距離は 74.0・58.5・10.0・51.7 m）。外周の台 0 と内周の台 4 は、2 回とも中心から 58.000 m・38.000 m で、方位の差（+79.29°・−100.72°）を「経路（drones）」の角速度で割った経過時間は 26.75 秒・26.72 秒で、読んだ時刻の差（約 26.8 秒）と合う（計算値）
  - スクリーン（`ScreenDrive`）: 下の「反映と撮影（screens-spin）」の撮影で、8 面に今の表示（ライブ映像）が写った
  - 設定値: 下の「決めたこと（screens-spin）」の observe（8 つとも、show-sync の開き直した後の値と同じ）
- **確かめていないこと:** 観客の動き（`Crowd`。`show-crowd-motion` が false なので動きが見えず、書いていない）と、設定値を変えたときの動き（プリセット・表示・カメラなど。`Lighting` の時刻で変わる値も、プリセット 0 では見えない）。`ScreenDrive`・`Crowd` の Store（ユーザーごとの値）は、作り直しで初期値に戻った見込み（読んだ結論）。`finish`（#18）に持ち越す（下の「後の子に持ち越すこと（screens-spin）」）

### 断片の作り直し方（screens-spin）

`vision-frame-v2` を書き出し直したときは、[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「作り直し方（round-screens）」の手順 3 の代わりに、studio worktree の root で次のコマンドを実行する。

```bash
uv run --no-project python scripts/bundle_fragment.py content/megastage/bundles/vision-frame-v2 \
    --prefix vision-frame --prototype --material VisionScreen=vision-material \
    --relative-report --root-unmanaged rotation
```

- 手順 3 の引数に `--root-unmanaged rotation` を足しただけ。`--material VisionScreen=vision-material` を落とさない。`--root-unmanaged` の説明は[つかめるマイクスタンド（lighting-presets）](#つかめるマイクスタンドlighting-presets)
- 作り直した結果（`git diff`）: 変わったのは `fragment.json` だけで、prototype の root に `managedFields`（`position`・`scale`）が足された。`model.apply.json`・`report.json`・mesh は変わらなかった。`VisionScreen` の `MeshRenderer` の `Materials` は `$component:vision-material` だけを指す
- 手順 3 の行のまま実行すると、root の `managedFields` が消え、受け口が駆動する回転を宣言が管理する形に戻る。その場合は、diff に毎回 `vision` の更新が出て、apply は値を戻せない見込み（[照明の演出（show-lighting）](#照明の演出show-lighting)の「駆動と宣言の管理」）

### 反映と撮影（screens-spin）

手順: 宣言を先に apply して受け口を作り、その後に Flux を deploy する（binding の target が解決できるように。drones と同じ）。

1. 宣言: ワークスペースの main worktree で `studio_worktree.py run` の `--mode diff` で期待どおりかを見て、`--mode apply` で反映し、もう一度 `--mode diff` で 0 件を確かめる。消すものが無いので、`--prune` は付けていない
2. Flux: studio worktree の root で `resoloop flux validate-manifest flux/resoloop.flux.json --json`、`resoloop flux check flux/ScreenSpin.pg --project flux --json`、`resoloop flux deploy-manifest flux/resoloop.flux.json --url ws://localhost:<ポート> --json`

反映の前の確かめ（実機）: 宣言の diff は作成・更新・名前の変更・削除 0（変更なし 2901）。`KisarazuMegaStage` の直下は 44 個で、`ScreenSpin` は無い（hierarchy）。`vision` の回転は [0, 0, 0, 1]、子は `VisionFrame`・`VisionScreen` の 2 つだけ（inspect）。`Screens` の位置・回転・倍率は、原点・回転なし・1（hierarchy）。

| 段階 | 宣言の diff と結果 |
|---|---|
| apply の前の diff | 作成 3（Slot `Screens/Vision spin drivers`・`Vision spin drivers/Vision spin rot`、Component `vision-spin-rot`）。更新・名前の変更・削除 0、警告なし、変更なし 2901。すべて `Root/KisarazuMegaStage/Screens/` の下。`vision` の管理の変更（`managedFields` から回転を外したこと）は、今の回転が宣言と同じなので、diff には出なかった |
| apply | Slot 2・Component 1 を作った。更新 0 |
| apply の後の diff | 0 件（変更なし 2904） |
| Flux の deploy の後の diff | 0 件（変更なし 2904）。駆動される `vision` の回転と受け口の `Value` は diff に出ない |
| 撮影の後の diff | 0 件（変更なし 2904） |
| コメントだけを直した後の deploy の後の diff（最後） | 0 件（変更なし 2904） |

- 受け口の Slot の並び（実機）: `Vision spin drivers` は、`Screens` の子の並びの最後（`Center hung vision`・`Vision display` の後）に作られ、宣言の並びと同じになった
- inspect（deploy の前）: `vision-spin-rot` の `Enabled` は true、`Value` は [0, 0, 0, 1]、`Drives` は 1 要素で、`vision` の Slot の `Rotation` の member を指す
- validate の数（`resoloop validate content/main.json`）: Slot 995 → 997、Component 1576 → 1577、参照 1441 → 1442。issues 0。`--strict` も ok。`limits.expandedNodes` は変えずに足りた

Flux の deploy は上の「ProtoFlux（screens-spin）」。

実機の読み取り（deploy の後。時刻は手元の UTC、2026-12-04）: 1 回の読み取りは、`$member:vision-spin-rot.Value` の observe と、`$slot:vision` の inspect（`vision` の Slot と子の回転）。

| | 1 回目 | 2 回目 |
|---|---|---|
| observe の時刻 | 05:49:31.03〜05:49:32.68 | 05:50:41.88〜05:50:43.56 |
| 受け口の `Value` | [0, 0.04829066, 0, 0.9988333]（a = 5.536°） | [0, 0.71071905, 0, 0.70347595]（a = 90.587°） |
| inspect の時刻 | 05:49:32.68〜05:49:34.28 | 05:50:43.56〜05:50:45.43 |
| `vision` の回転 | [0, 0.065016516, 0, 0.9978842]（a = 7.456°） | [0, 0.72430843, 0, 0.68947613]（a = 92.823°） |
| `VisionFrame`・`VisionScreen` の回転 | [0, 0, 0, 1] | [0, 0, 0, 1] |

- x・z の成分は 4 つの値とも 0（傾きは無い）
- 2 回の差（読んだ時刻は、各コマンドの始まりと終わりの中点とした）: 受け口は 85.051° で、ω × 70.864 秒 = 85.037° との差は +0.014°。`vision` は 85.367° で、ω × 71.010 秒 = 85.212° との差は +0.155°。どちらも許す差の 2° の内
- 同じ読み取りの中で、`vision` の a は受け口の a より約 1.9°（1 回目）・2.2°（2 回目）大きい。inspect は observe の 1.625・1.775 秒後（各コマンドの始まりと終わりの中点の差）に読むので、その分（1.2°/s × 1.625・1.775 秒 = 1.95°・2.13°）と合う
- この前に読んだ 1 回（05:48:32.51 からの observe。受け口の a = 295.369°）から上の 1 回目までの 58.493 秒で、差は 70.166°。ω × 58.493 秒 = 70.192° と、0.025° の差で合った
- 回らないもの（実機）: 撮影の後の hierarchy で、`Screens` と、その下で `vision` の外にある Slot 12 個（`Vision display`・`Vision assets`・`Vision sources`、音の出口 `Vision video`、`Live cameras` と `Camera N`・`E`・`S`・`W`・`top`、受け口の 2 つ）と、`Rig` とその直下の 38 個（`Truss`・ムービングライト 32 台の root を含む）の位置と回転は、deploy の前と同じだった。ドローン 16 台の Slot の親は `Props`（回転なし）で、回転は Y 軸まわりだけ（`Drones` が駆動する）

撮影: `resoloop capture content/main.json --camera <カメラ> --output artifacts/screens-spin-<カメラ>-<n>.jpg --url ws://localhost:<ポート>`（画像は Git の追跡外）。表示は今の設定のまま（ライブ映像。`show-screen-source` 0、`show-camera` 0）で、書き込みはしていない。既存のカメラで継ぎ目のずれが見えたので、カメラは足していない。

| カメラ | 撮り始めた時刻（UTC） | 見えたこと |
|---|---|---|
| `overhead`（1 枚目） | 05:49:34.30 | 真上から、スクリーンの輪の継ぎ目 4 か所が、短い放射の暗い線に写る。継ぎ目の方位は、画像の上から時計回りに 58.0° + 90°k |
| `overhead`（2 枚目） | 05:50:04.09 | 継ぎ目の方位は 93.7° + 90°k（画像の上・右・下・左の近く） |
| `screens-view-center-n`（1・2 枚目） | 05:49:39.96・05:50:09.66 | ステージの中心から北の内向きの面を見上げる。1 枚目は継ぎ目が中央の少し左と右の上に、2 枚目は中央の少し右と左の上にあり、右へ（北から東の向きへ）動いた。面にはライブ映像（床・観客・光の筋）が欠けずに写る |
| `screens-view-stage-ne`（1・2 枚目） | 05:49:46.12・05:50:15.75 | 南西の内向きの面を見上げる。継ぎ目 2 本が右へ動いた。トラス・ラインアレイ・光の筋・背景の看板は、2 枚で同じ所に写る |
| `screens-view-stage-sw` | 05:50:21.94 | 北東の内向きの面。ライブ映像が欠けずに写る |
| `screens-view-arena-ne` | 05:50:28.15 | 外から、外向きの 2 面と、下の開口から向こう側の内向きの面。どれもライブ映像が欠けずに写り、継ぎ目は細い縦の帯 |
| `screens-view-arena-sw` | 05:50:34.65 | 同じく、外向きの 2 面と向こう側の内向きの面 |

- 継ぎ目の方位の測り方（計算）: `overhead` は会場の中心の真上から真下を見るので、画像の中心が会場の中心になる。中心から 150〜200 画素の輪の上で、方位ごとの明るさの平均を 0.1° ごとに取り、90° ずつ重ねて最も暗い方位を継ぎ目とした（計算のスクリプトは Git に入れていない）
- 2 枚の差は 35.7° で、ω × 29.75 秒（2 枚の撮影の中点の差）= 35.70° と合う。4 か所の継ぎ目は 90° ごとに同じ形なので、差が 45° を超えると見分けられない。このため 30 秒あけて撮った。試しに撮った 1 枚（05:49:06.21、24.3° + 90°k）から 1 枚目までも、差 33.7° が ω × 28.05 秒 = 33.66° と合った
- 継ぎ目の方位は、読み取りから求めた値（45° + a(t)。撮影の中点の時刻で 56.9°・92.6°）より、2 枚とも約 1.1° 大きい。capture が撮った瞬間がコマンドの約 5.6 秒の中のどこかは分からない。画像の上を北、右を東として比べた（`overhead` の画像の向きの決まりは確かめていない。画像の上から時計回りに増えたことは、上から見て時計回りに回ったことと同じ）
- 8 面: 内向きの 4 面は `screens-view-stage-ne`・`-stage-sw`・`-center-n` と `-arena-*` の下の開口から、外向きの 4 面は `screens-view-arena-ne`・`-sw` で見た。今の表示（ライブ映像）が、どの面にも欠けずに写った

### 決めたこと（screens-spin）

- **受け口の Slot を `Screens` の子の並びの最後に足した:** 司令塔の裁定（`vision` と同じ階層に、`drone-drivers` と同じ形で置く。並びの末尾か `vision` の直後かは、既存の Slot の順番を崩さない方を選ぶ）で、末尾にした。apply は新しい Slot を親の子の並びの最後に作る（実機の hierarchy）ので、末尾に書けば宣言の並びと実機の並びがそろい、既存の 2 つの Slot（`vision`・`vision-display`）の並びの位置も変わらない。`vision` の直後に書くと、宣言では `Vision display` の前、実機では後になる見込み。state は Slot を key ごとに ID とパス（名前の列）で記録している（state を読んだ）ので、並びの位置は照合に使われない見込み（読んだ結論。`vision` の直後に書いた diff は試していない）。`drone-drivers`（`Props` の最後の子）と同じ置き方
- **受け口を子の Slot に置いた:** Component は 1 つなので、同じ型の Component が 1 つの Slot に並ぶ `APPLY_COMPONENT_IDENTITY_RISK`（「決めたこと（drones）」の理由）は起きないが、`drone-drivers` と同じ形（まとめる Slot と、受け口ごとの子の Slot）にした。後の子が同じ型の受け口を足すときに、同じ形で足せる
- **時刻を `WorldTimeDouble` で読んだ:** 長い時間がたったワールドで角度がかくつかないようにするため（設計の決定。司令塔の裁定）。`Lighting.pg`・`Drones.pg` の `WorldTimeFloat` と違う。上の「時刻の読み方と桁落ち（screens-spin）」
- **小数部分は `Floor_Double` で引いた:** frac(t / T) を、t / T から `Floor_Double` の値を引いて求めた。`Repeat01_Double` もあるが、`flux node describe` で分かるのは入力（`Value: double`）だけで、何を返すかを確かめていないため
- **カメラを足していない:** 既存の `overhead`・`screens-view-center-n`・`-stage-ne` で、継ぎ目のずれが見えた（司令塔の裁定）
- **ほかの 5 つのモジュールが作り直されたことを受け入れた:** deploy で 5 つが `update` になって作り直された（上の「作り直された 5 つのモジュール（screens-spin）」）。宣言の diff が 0 件で、消えた子が無く、bindings が解決され、設定値が記録どおりだったので、受け入れた（司令塔の裁定）。`Init` の `OnStart` は作り直しでもホストで動くが、範囲内の値は書かない（`Init.pg` の冒頭のコメント）。deploy の後の observe で、設定値 8 つは `show-preset` 0・`show-brightness` 1・`show-screen-source` 0・`show-camera` 0・`show-url` 空でない（値は写さない）・`show-mute` false・`show-crowd-motion` false・`show-bpm` 120 で、show-sync の開き直した後の値と同じだった（deploy の前には読んでいない）

### 確かめていないこと（screens-spin）

- **2 人以上での見え方と、保存して開き直したとき:** 各ユーザーが手元でワールドの時刻から計算するので、ワールドの時刻が全員で同じなら、全員に同じ角度に見える見込み。確かめたのは 1 人（このセッションのホスト）での値と撮影だけ。開き直した後に `ScreenSpin` が残って回り続けることと、そのときの宣言の diff も確かめていない（Issue の対象外）
- **長い時間開いたときの実機の動き:** 桁落ちは計算値だけ。`WorldTimeDouble` の値そのものは読んでいない（回転からは、t を 300 秒で割った余りしか分からない）
- **負荷:** 14 ノードのグラフと、毎フレームの `vision` の回転の更新の負荷は測っていない
- **見た人の感じ方:** 外向きの面の速さ 0.62 m/s・角速度 1.2°/s で、VR で酔いやすくないか、映像が見にくくないかは、人が見て確かめていない
- **止まっていた向きで計算した値:** [警備ドローン（drones）](#警備ドローンdrones)の「数値の確かめ（drones）」の、ビジョンの枠と画像の面の mesh までの最小距離（13.9466 m）は、止まっていた向きで計算した。枠の外形（360° のリング）は回しても同じなので、外形までの距離は変わらない（読んだ結論）が、mesh の頂点までの距離は計算し直していない。ライブ映像のカメラ 4 台の視野に枠と画像の面が入らないこと（[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「カメラ（round-screens）」）も、いちばん低い頂点の高さ（y 27.00 は全周にある）から変わらない見込みで、計算し直していない
- **作り直された 5 つのモジュールの動き:** 観客の動き（`Crowd`）と、設定値を変えたときの動き（`Lighting` の時刻で変わる値を含む）は確かめていない（上の「作り直された 5 つのモジュール（screens-spin）」）
- **表示の切り替え（`show-screen-source`）:** 回っている間の撮影は、ライブ映像（`show-screen-source` 0）だけで、動画・画像・模様では撮っていない（この子では `show-screen-source` を書かない）。8 面は 1 つの材質 `vision-material` を共有する。表示の切り替えで `ScreenDrive` が替えるのは、その材質のテクスチャ（`vision-texture-select` の `Index`）と色、動画・画像の URL で、`vision` の Slot には触れない。回転は `vision` の Slot の回転なので、どの表示でも回っている間に 8 面に映る見込み（`screens.json`・`ScreenDrive.pg`・manifest を読んだ結論）
- **撮影の方位のずれ:** `overhead` から測った継ぎ目の方位が、読み取りから求めた値より約 1.1° 大きい理由（撮った瞬間・画像の向きの決まり）は確かめていない（上の「反映と撮影（screens-spin）」）
- **この子の対象外:** パネルからの停止・速さの変更、スクリーンの形・半径・高さ・枚数の変更、10 人を超える負荷（Issue の対象外）

### 後の子に持ち越すこと（screens-spin）

後の子が使う値は、上の「後の子が使う値（screens-spin）」の表にある。

- **`screens-rim`:** 縁を逆向きに回すときは、同じ T と時刻の読み方で a の符号を逆にする（上の表の後の項目）。`vision-spin-rot` の `Value` を別のモジュールから駆動しない（変わったこと: `screens-rim` は、同じ時刻の読み方で、T を 15 秒（毎秒 24°。スクリーンの 20 倍）にして逆向きに回し、別の受け口 `vision-rim-rot` を駆動した。`vision-spin-rot` は駆動していない。[スクリーンの縁の虹色のリング（screens-rim）](#スクリーンの縁の虹色のリングscreens-rim)）
- **`finish`（#18）:**（変わったこと: `finish` の利用者の確認 2（1 人）で、保存して開き直した後もスクリーンと縁が回り続けることを確かめた。開き直した後の diff は URL の入力欄の TextField の作成 2 件だけで、戻した後に 0 件。確認 1 は観客の揺れをオンにして行い、重さを含めて問題なしとの答え（揺れの見え方の内訳は聞いていない）。2 人での見え方・長い時間開いたときの動き・表示の切り替えは、確認の項目に入れていない。[仕上げの確認（finish）](#仕上げの確認finish)）2 人での見え方（同じ角度に見えるか）、保存して開き直した後に `ScreenSpin` が残って回り続けることと宣言の diff が 0 件であること、負荷、長い時間開いたときの動き、表示の切り替え（動画・画像・模様）で回っている間も 8 面に映ること（上の「確かめていないこと（screens-spin）」）。作り直された 5 つのモジュールのうち、観客の動き（`Crowd`）と、設定値を変えたときの動き（上の「作り直された 5 つのモジュール（screens-spin）」）
- **スクリーンの方位を使う子:** 継ぎ目と面の中心の方位は、時刻とともに変わる（φ + a(t)）。止まっていた方位を前提にした値（[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「後の子が使う値（round-screens）」の方位、「カメラ（round-screens）」の撮影用のカメラの「写る面」の表）は、そのときの a(t) だけずれる
- **ワールドを開き直した後の deploy（`screens-rim`・`finish`（#18）など、deploy する子）:** 開き直した後に初めて deploy するときは、ソースを変えていなくても、すべてのモジュールが `update` になって作り直される見込み（上の「作り直された 5 つのモジュール（screens-spin）」）。作り直されると、`Init` の `OnStart` がホストで動き、`ScreenDrive`・`Crowd` の Store が初期値に戻る見込み。作り直されてよいかを deploy の前に確かめ、作り直した後は、この子と同じく、モジュールの `IsActive`・`Enabled`、Drive の参照の先、受け口の値を読んで確かめる

## スクリーンの縁の虹色のリング（screens-rim）

上空のスクリーンの上下の縁（枠の上下の帯。y 27.00〜27.50・52.70〜53.20）と、下の帯の底の面（y 27.00）に、虹色に光る 360° のリングを置き、スクリーンの 20 倍の角速度で逆向き（上から見て反時計回り、毎秒 24°、1 周 15 秒）に回した（Issue #51、子キー `screens-rim`）。下の面と今の速さは、最初に作った後の利用者の指示による（下の「決めたこと（screens-rim）」）。リングの形は Resonite の手続きの mesh（縦の面は `CylinderMesh`、下の面は `ConeMesh`）で、虹色は横の向きに色相が一周する画像（`content/megastage/images/rim/rim-hue.png`。Codex が作った。作り方と検査は同じディレクトリの `README.md`）を貼った。回転は、[上空のスクリーンの回転（screens-spin）](#上空のスクリーンの回転screens-spin)の `ScreenSpin` に出力を 1 つ足し、`Screens` の下の受け口を通して駆動する。Meshy は使っていない（消費 0）。

- **宣言で変えたもの:** `content/megastage/screens.json`（`assets` に `vision-rim-hue` を足し、`Screens` の子の並びの末尾に、リングの Slot `vision-rim` と、受け口をまとめる Slot `vision-rim-drivers` を足した）、`content/main.json`（撮影用のカメラ `screens-rim-close-in-bottom`・`screens-rim-close-out-bottom`・`screens-rim-close-in-top`・`screens-rim-close-under-in`・`screens-rim-close-under-out` を足した）
- **ProtoFlux で変えたもの:** `flux/ScreenSpin.pg`（出力 `RimRot` とその計算、冒頭のコメントを足した）、`flux/resoloop.flux.json`（`screen-spin` の行の `bindings` に `RimRot` を足した）
- **画像（Codex）:** `content/megastage/images/rim/rim-hue.png`・`README.md`
- **変えていないもの:** `screens.json` の `vision` の行と `vision-spin-` の行、`vision-display` の下（材質・映すもの・音の出口・ライブ映像のカメラ `cam-*`）、bundle `vision-frame-v2` と `blender/vision_frame.py`、`ScreenSpin.pg` の出力 `Rot` とその計算・時刻の読み方、`flux/` のほかの `.pg` と manifest のほかの行、ほかの宣言のファイル、`content/main.json` の `limits`、`scripts/`
- 角度 φ は北（+Z）から東（+X）へ測り（ほかの節と同じ）、回転は [x, y, z, w]。t はワールドの時刻（秒）

### 後の子が使う値（screens-rim）

子キー `finish`（#18）と、スクリーンのまわりに物を置く・飛ばす子が使う。

| 項目 | 値 |
|---|---|
| 回るもの | Slot `vision-rim`（名前 `Vision rim`）。`Screens` の子で、並びは `vision`・`vision-display`・`vision-spin-drivers` の後。位置 (0, 0, 0)。`vision` の子ではない |
| 子の Slot | `vision-rim-assets`（名前 `Vision rim assets`。下に `vision-rim-material-slot`・`vision-rim-mesh-in-slot`・`vision-rim-mesh-out-slot`・`vision-rim-mesh-under-slot`・`vision-rim-mesh-in-bottom-slot`・`vision-rim-mesh-out-bottom-slot`）と、描く Slot `vision-rim-top-in`・`vision-rim-top-out`（位置 (0, 52.95, 0)）・`vision-rim-bottom-in`・`vision-rim-bottom-out`（位置 (0, 27.2375, 0)）・`vision-rim-under`（位置 (0, 26.98, 0)）。どれも回転なし |
| 形と寸法 | 上の縁: 円筒の面 2 枚（ふた無し）、y 52.70〜53.20（高さ 0.50 m、帯と同じ）。下の縁: 円筒の面 2 枚、y 26.975〜27.50（高さ 0.525 m。帯の底より 0.025 m 下へ延ばした）と、平らな輪 1 枚（下の面。r 28.68〜29.52、y 26.98。帯の底の 0.02 m 下）。円筒の内側（ステージの側）は r 28.68（枠の内側のふち r 28.70 の 0.02 m 内側）、外側（観客の側）は r 29.52（枠の外側のふち r 29.50 の 0.02 m 外側） |
| mesh | `FrooxEngine.CylinderMesh` 4 つ: 上の縁の `vision-rim-mesh-in`（`Radius` 28.68）・`vision-rim-mesh-out`（`Radius` 29.52）は `Height` 0.5、下の縁の `vision-rim-mesh-in-bottom`（`Radius` 28.68）・`vision-rim-mesh-out-bottom`（`Radius` 29.52）は `Height` 0.525。どれも `Sides` 376（枠と同じ分割）・`Caps` false・`UVScale` [1, 1]。`FrooxEngine.ConeMesh` 1 つ: 下の面の `vision-rim-mesh-under`（`Height` 0.001・`RadiusBase` 28.68・`RadiusTop` 29.52・`Sides` 376・`Caps` false・`UVScale` [1, 1]） |
| 外形 | 枠・画像の面・リングを合わせた外形は r 28.68〜29.52、y 26.975〜53.20 の 360° のリング（計算値。枠だけの外形 r 28.70〜29.50、y 27.00〜53.20 より、内と外に 0.02 m、下に 0.025 m 広い） |
| 色 | テクスチャ `vision-rim-tex`（`StaticTexture2D`。asset `vision-rim-hue`、`WrapModeU` Repeat・`WrapModeV` Clamp・`MipMaps` true）。材質 `vision-rim-material`（`UnlitMaterial`。`TintColor` [0.8, 0.8, 0.8, 1]・`TextureScale` [2, 1]・`TextureOffset` [0, 0]・`BlendMode` Opaque・`Sidedness` Double）を 5 枚の面で共有する。周 1 回（360°）で色相が 2 周する（赤 → 黄 → 緑 → 水色 → 青 → 紫 → 赤 の並びが、周の 180° ごとに繰り返す）。下の面も縦の面と同じ方位に同じ色が来る（今の 2 回で撮影で確かめた。回数を奇数にするときは、下の「形と位置（screens-rim）」の UV の項目） |
| 明るさ | `TintColor` 0.8 のまま変えない。`show-brightness` にも照明のプリセットにも合わせない（下の「色と明るさ（screens-rim）」） |
| 周期と角速度 | T_rim = 15 秒、毎秒 24°（スクリーンの ω = 1.2°/s の 20 倍） |
| 向き | 上から見て反時計回り（スクリーンと逆。φ が減る向き） |
| 角度と回転 | a_rim(t) = −b(t)、b(t) = 2π × frac(t / 15)。回転 [0, −sin(b/2), 0, cos(b/2)]（Y 軸まわりだけ）。スクリーンの a(t) = 2π × frac(t / 300) とは、b ≡ 20a（mod 2π）の関係 |
| スクリーンとの見かけの角速度の差 | 25.2°/s（計算値）。リングの外側の面（r 29.52）の動く速さは約 12.4 m/s（計算値） |
| 管理の外の値 | `vision-rim` の回転。`managedFields` は `position`・`scale` だけで、apply は回転を書かない |
| 受け口をまとめる Slot | key `vision-rim-drivers`（名前 `Vision rim drivers`）。`Screens` の最後の子 |
| 向きの受け口 | `$member:vision-rim-rot.Value`。Component `vision-rim-rot`（`[FrooxEngine]FrooxEngine.ValueMultiDriver<floatQ>`）を、`vision-rim-drivers` の子の Slot `vision-rim-rot-slot`（名前 `Vision rim rot`）に置いた。`Drives`（`fields`）は `$slot-member:vision-rim.Rotation` の 1 つ。`Value` は `initialFields` で [0, 0, 0, 1] |
| モジュール | manifest の行 `screen-spin`（module `ScreenSpin`）の出力 `RimRot`（floatQ）。binding は `$member:vision-rim-rot.Value` を `mode` `drive` で駆動する。この `Value` は `ScreenSpin` だけが駆動する |

### 形と位置（screens-rim）

- 縁 1 本（上・下）ごとに、帯の内側と外側に円筒の面を 1 枚ずつ置いた。内側の面はステージの側から、外側の面は観客の側から見える。帯の面から 0.02 m 離したのは、同じ面の描き合い（ちらつき）を避けるため。撮影でちらつきは見えなかったので、0.02 m のまま変えていない
- 下の縁には、帯の底の面（y 27.00、r 28.70〜29.50、幅 0.80 m）を覆う平らな輪（下の面）を、帯の底から 0.02 m 下（y 26.98）に置いた。幅は縦の面の下の端まで届く r 28.68〜29.52。上の縁の上の面（y 53.20）は対象外（利用者の回答）
- 下の面は、`ConeMesh` の側面を平らにした輪（`RadiusBase` 28.68、`RadiusTop` 29.52、`Height` 0.001、ふた無し）。`Height` を 0 にしなかったのは、高さ 0 の円錐で側面が作られるかを確かめていないため（0.84 m の幅で 0.001 m の傾きは見えない）
- 下の縁の縦の面は、下の面とすき間なくつなぐため、帯の底から 0.025 m 下（y 26.975）まで延ばした（y 26.975〜27.50、高さ 0.525 m）。上の縁の縦の面（y 52.70〜53.20）は変えないので、下の縁だけ別の mesh（`vision-rim-mesh-in-bottom`・`vision-rim-mesh-out-bottom`）にした。延ばした経緯（実機の撮影）:
  - 縦の面が帯と同じ y 27.00〜27.50 のままでは、近くのカメラ `screens-rim-close-under-in`・`screens-rim-close-under-out`（下の面の 1.8 m 下から見上げる）で、縦の面と下の面の間に暗い線（0.02 m のすき間から見える帯の底）が写った
  - y 26.98 まで延ばすと、外側の線は消えたが、内側に暗い点線が残った（下の面の内側のふちは y 26.9795 で、円筒の下の端より 0.0005 m 低い。計算値）
  - y 26.975 まで延ばして下の面のふちと 0.005 m 重ねると、2 つのカメラで、境目の前後の行の暗い画素（明度 0.5 未満）は 0 になった
- `CylinderMesh` は、Slot の原点を中心に、局所の Y 軸に沿って上下に `Height` の半分ずつの円筒を作る（実機の撮影で確かめた: 近くのカメラ `screens-rim-close-in-bottom`・`screens-rim-close-out-bottom` は、リングの面から 2.98 m の所から、y 27.25 を水平に、縦の画角 30° で見る。下の縁は 2 つの画像とも 247〜483 行目に写った。y 26.975〜27.50 の円筒を中心に置いたときの計算値は 246.8〜483.5 行目）。このため描く Slot の y を円筒の中心（上 52.95、下 27.2375）にした
- UV の u は、円筒の面でも下の面でも周に沿う（実機の撮影で確かめた: 色相が周に沿って変わり、高さ・半径の向きには変わらない）。下の面と縦の面は同じ方位に同じ色が来る（`screens-rim-close-under-in`・`screens-rim-close-under-out` の画像の中央の列で、縦の面と下の面の色相の差は 0.0〜0.1°、彩度と明度も同じ。プリセット 0 と 6）。このことから、`ConeMesh` の u は `CylinderMesh` と同じ向きに増え、同じ方位で u の差が 0 か 0.5 になる（撮影から求めた結論。材質の `TextureScale` が [2, 1] なので、u の差が 0.5 でも同じ色になり、どちらかは画像から区別できない）。周を回る回数を奇数にするときは、下の面と縦の面の色を撮り直して確かめる（u の差が 0.5 なら、同じ方位で色相が 180° ずれる）。周の向きの u がどちらに増えるかは確かめていない（回転の向きの確かめには要らない）
- リングを `vision` の子にしなかったのは、`vision` の回転が加わり、`vision` の回転を差し引いた角度を与えることになるため（[上空のスクリーンの回転（screens-spin）](#上空のスクリーンの回転screens-spin)の「後の子が使う値（screens-spin）」の後の項目）。受け口を `vision-rim` の中に置かないのは、受け口ごと回るため（司令塔の裁定）

頂点の範囲（計算値。`CylinderMesh` は頂点を半径 `Radius` の正 376 角形の上に、`ConeMesh` は `RadiusBase`・`RadiusTop` の正 376 角形の上に、どちらも `Height` を Slot の原点の上下に半分ずつ置くとした。頂点の位置は実機で読んでいない）:

| 確かめたこと | 結果 |
|---|---|
| 内側のリングと枠の内側のふち | リングの頂点の r 28.6800、辺の中点 28.6790。枠の内側のふち（r 28.70、376 区間）は辺の中点で 28.6990 まで内側へ入る。すき間の最小は 0.0190 m で、触れない |
| 外側のリングと枠の外側のふち | リングの辺の中点の r 29.5190（頂点 29.52）。枠の外側のふちは頂点の 29.5000 が最大。すき間の最小は 0.0190 m で、触れない |
| 下の面と枠の底の面 | 下の面は r 28.6790（内側のふちの辺の中点）〜29.5200、y 26.9795〜26.9805。枠の底の面（y 27.00）との間は 0.0195 m で、触れない |
| 下の面と縦の面のつなぎ目 | 下の縁の縦の面の下の端（y 26.975）は、下の面（y 26.9795〜26.9805）より 0.0045〜0.0055 m 下で、重なる |
| 高さ | 上のリングは y 52.70〜53.20、下のリングは y 26.975〜27.50、下の面は y 26.98。画像の面の高さ（27.50〜52.70）には頂点が無い |
| `drones` の飛ぶ範囲（中心から 38〜58 m、y 11.5〜23.5） | リングと下の面は r 28.679〜29.52、y 26.975〜53.20 で、半径でも高さでも重ならない（高さの差は 3.475 m 以上） |

リングが帯から出た分だけ、画像の面の手前に来る範囲が増える量（計算値。目の高さは、ステージの中心で床から 1.6 m（y 3.4）、アリーナで床から 1.6 m（y 1.6）。帯の面（r 28.70・29.50、y の範囲は帯と同じ）と帯の底の面（y 27.00）を通る線と、リングの面（r 28.68・29.52）と下の面（y 26.98）を通る線が画像の面に届く高さを比べた。計算のスクリプトは Git に入れていない）:

| 見る位置と面 | 帯が隠す画像の高さ | リングが隠す画像の高さ | 増える量 |
|---|---|---|---|
| ステージの中心から内向きの面の下端 | 27.50〜27.584 | 27.50〜27.601 | 0.017 m |
| アリーナ r 35 から近い外向きの面の下端 | 27.50〜27.971 | 27.50〜28.067 | 0.096 m |
| アリーナ r 35 から向こう側の内向きの面の下端 | 27.50〜27.541 | 27.50〜27.549 | 0.008 m |
| アリーナ r 60 から近い外向きの面の下端 | 27.50〜27.585 | 27.50〜27.602 | 0.017 m |
| アリーナ r 60 から向こう側の内向きの面の下端 | 27.50〜27.529 | 27.50〜27.535 | 0.006 m |

- 上の表は、目と会場の中心を通る面の上の値。どの行も、リングの上の端（y 27.50）を通る線がいちばん高い所に届く。下の面と、延ばした縦の面の下の端（y 26.975〜27.00）は、それより低い所に届く線だけを止めるので、表の値は下の面を足す前と同じ。上の縁は、どの目の位置でも目より高いので、線は上へ抜け、帯もリングも画像の面の上端を隠さない
- 見る向きのすべて（方位 0.2° ごと、高さ 0.002 m ごと）で数えた面積（m²）。「端から 1.5 m」は画像の上下の端から 1.5 m の範囲、「全高」は画像の高さ 25.2 m のすべて:

| 見る位置と面 | 帯が隠す（端から 1.5 m／全高） | リングが新たに隠す（端から 1.5 m） | 同（全高） | うち下の面と延ばした分だけ（全高） |
|---|---|---|---|---|
| ステージの中心（y 3.4）から内向きの面 | 15.20／15.20 | 2.90 | 2.90 | 0 |
| ステージの縁（r 24、y 3.4）から内向きの面 | 27.76／27.76 | 5.65 | 5.65 | 0 |
| アリーナ r 35 から内向きの面 | 17.19／17.57 | 4.28 | 10.60 | 1.70 |
| アリーナ r 35 から外向きの面 | 14.95／17.26 | 3.70 | 5.79 | 0 |
| アリーナ r 60 から内向きの面 | 8.92／8.92 | 2.47 | 6.34 | 1.81 |
| アリーナ r 60 から外向きの面 | 11.13／11.13 | 2.23 | 2.23 | 0 |

- 端から 1.5 m の範囲では、リングが新たに隠す面積は、帯が隠す面積の 19〜28%。見える幅で割った平均の高さは画像の高さ 25.2 m の 0.5% 以下
- 全高で数えると、目から見て面の接線に近い向き（面をかすめて見る所）の点が加わり、アリーナから内向きの面で値が大きくなる
- 下の面と延ばした分だけが新たに隠すのは、アリーナから向こう側の内向きの面をかすめて見る線のうち、リングの内側の面と枠の内側のふちの間の 0.02 m のすき間を下から通っていた線（下の面がすき間の下をふさぐ）。目から見た立体角では、見える画像の 0.015%（r 35）・0.047%（r 60）
- 枠の継ぎ目の縦の帯は数えていない
- 撮影では、画像の面の手前にリングが写るのは帯と同じ所と下の面だけで、画像の面は欠けなかった（下の「反映と撮影（screens-rim）」）

### 色と明るさ（screens-rim）

- **画像:** `rim-hue.png` は 1024 × 16 画素、RGB 8 bit、sRGB、261 バイト。左端から右端までの列で色相が 1 周し（彩度 0.85、明度 1.0）、右端が左端につながる。縦はどの行も同じ（`README.md`）
- **周を回る回数:** 材質の `TextureScale` [2, 1] で 2 回にした（周 1 回（360°、約 180 m）で色相が 2 周する。色相 1 周は周の 180°（約 90 m））。下の面も同じ材質なので同じ回数。テクスチャの `WrapModeU` を Repeat にしたので、u が 1 を超えても色相が続く。撮影で、周の全体に色相が 2 周して写り、継ぎ目の線や色の飛びは見えなかった。`WrapModeV` は Clamp（縦はどの行も同じなので、繰り返さない）
- **材質:** `UnlitMaterial` は照明の影響を受けないので、夜（プリセット 0）でも全体照明（プリセット 6）でも同じ明るさに写る。両面を描く（`Sidedness` Double）。撮影の近くのカメラで、縦の面と下の面の色は彩度 0.86〜0.87・明度 0.81〜0.82 で、プリセット 0 と 6 で同じだった（`TintColor` 0.8 × 画像の明度 1.0）
- **明るさは HDR にしない:** `TintColor` は [0.8, 0.8, 0.8, 1]。画像の面（`vision-material`、白）より暗い。撮影（プリセット 0 と 6）では、縁は細い帯に写り、画像の面より目立ちすぎなかったので、変えていない。プリセット 5 は撮っていない（下の「確かめていないこと（screens-rim）」）
- **`show-brightness` に合わせない:** `ScreenDrive.pg` は、`show-brightness` を模様（`show-screen-source` 3）の `TintColor` にだけ掛け、ライブ映像・動画・画像（0〜2。既定は 0）の `vision-material` の `TintColor` は白のまま（`ScreenDrive.pg` を読んだ結論。[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の「ProtoFlux（show-screens）」の「`show-brightness` は模様にだけ掛ける」とも同じ）。既定の表示では `show-brightness` が画像の面の明るさを変えないので、リングも変えない（司令塔の裁定）。`ScreenSpin` に入力を足していない。ただし、既定の表示でも、プリセット 5（暗転）では映す会場が暗くなり、画像の面が暗く写る見込み（下の「確かめていないこと（screens-rim）」）
- **点滅しない:** 明るさは時刻で変えない。決まった方位で見た色は、回転で流れて色相が 7.5 秒に 1 周する（周 180° ごとに色相が 1 周し、24°/s で回るため。計算値）。色が流れるだけで明るさは変わらず、1 秒に 3 回の点滅には当たらない

### 回転の式と仕組み（screens-rim）

- a_rim(t) = −b(t)、b(t) = 2π × frac(t / 15)。回転 [0, −sin(b/2), 0, cos(b/2)]。Y 軸まわりに −b 回すと、+Z が (−sin b, cos b) へ移るので、上から見て反時計回り
- `ScreenSpin.pg` は、スクリーンの `Rot` と同じ時刻の読み方で、リングの角度を別に求める: `_qRim = WorldTimeDouble / 15.0d`、`_fRim = Cast_double_To_float(_qRim - Floor_Double(_qRim))`、`_hRim = 3.1415927 * _fRim`、`RimRot = Pack_FloatQ(X=0.0, Y=0.0 - Sin_Float(_hRim), Z=0.0, W=Cos_Float(_hRim))`。`Rot` の行とその計算は変えていない。式と向きは冒頭のコメントに書いた
- 長い時間がたったワールドの時刻（計算値。`ScreenSpin.pg` の型のとおり、t / 15 の小数部分を double で求めて float にした値で、1 秒 90 フレームの 1 フレームごとの角度の差を数えた）: 1 フレームの差は 0.2667° の見込みに対し、t が 0・1 日・1 週・100 万秒のどれでも、差の誤差は 0.000022° 以下。float にした小数部分の刻みは最大 2⁻²⁴ で、角度では 0.00002°。比べのため、`WorldTimeFloat` に角速度を掛ける作り方では、1 週（604,800 秒、float の刻み 0.0625 秒）で角度が 1.5° ずつ飛び、900 フレームのうち 740 フレームで止まって見える
- deploy の後の `ScreenSpin` のノードは 30 個（スクリーンだけのときの 14 個から 16 個増えた。`WorldTimeDouble`・`Floor_Double`・`Sin_Float`・`Cos_Float`・`Pack_FloatQ`・出力が 1 つずつ、引き算 2 つ、定数 5 つ、`_qRim`・`_fRim`・`_hRim` の 3 つ。inspect）。定数の `15` と `300` は、どちらも `ValueInput<double>` に入っている（inspect）
- 1 つの member を駆動するモジュールは 1 つだけ。`vision-rim-rot` の `Value` は `ScreenSpin` だけが駆動する

### 反映と撮影（screens-rim）

手順: 宣言を先に apply して受け口を作り、その後に Flux を deploy する（binding の target が解決できるように。screens-spin と同じ）。

1. 宣言: ワークスペースの main worktree で `studio_worktree.py run` の `--mode diff` で期待どおりかを見て、`--mode apply` で反映し、もう一度 `--mode diff` で 0 件を確かめる。消すものが無いので、`--prune` は付けていない
2. Flux: studio worktree の root で `resoloop flux validate-manifest flux/resoloop.flux.json --json`、`resoloop flux check flux/ScreenSpin.pg --project flux --json`、`resoloop flux deploy-manifest flux/resoloop.flux.json --url ws://localhost:<ポート> --json`

反映の記録（実機。時刻は手元の UTC、2026-12-04）:

| 段階 | 宣言の diff と結果 |
|---|---|
| 最初の反映の前 | 宣言の diff は作成・更新・名前の変更・削除 0（変更なし 2904）。`KisarazuMegaStage` の直下は 45 個、`Screens` の子は `Center hung vision`・`Vision display`・`Vision spin drivers` の 3 つ（hierarchy） |
| 最初の apply（上下の縦の面 4 枚と受け口） | apply の前の diff は作成 21（asset 1 `vision-rim-hue`、Slot 11（`Screens/Vision rim` とその下の 8、`Screens/Vision rim drivers` と `Vision rim rot`）、Component 9）。更新・名前の変更・削除 0、警告なし。apply の後の diff は 0 件（変更なし 2925） |
| 下の面の apply（07:20:55〜07:21:56） | apply の前の diff は作成 4（Slot `Vision rim assets/Vision rim mesh under`・`Vision rim under`、Component `vision-rim-mesh-under`・`vision-rim-under-renderer`）。更新・名前の変更・削除 0、警告なし、変更なし 2925。apply の後の diff は 0 件（変更なし 2929） |
| 下の縁の縦の面を延ばす apply（07:27:13〜07:41:25 に 4 回） | 1 回目は作成 4（Slot `Vision rim mesh in bottom`・`Vision rim mesh out bottom` とその `CylinderMesh`）・更新 4（`Vision rim bottom in`・`Vision rim bottom out` の位置と、その `MeshRenderer` の `Mesh`）。2〜4 回目は更新 4〜5（2 つの `CylinderMesh` の `Height` と、`Vision rim bottom in`・`Vision rim bottom out`・`Vision rim under` の位置。上の「形と位置（screens-rim）」の延ばした経緯と、下の「決めたこと（screens-rim）」の 0.05 m の試し）。どれも警告なし、`relocate`・`recreate` なし。各 apply の後の diff は 0 件（変更なし 2933） |
| Flux の deploy の後の diff | 0 件（変更なし 2933）。駆動される `vision-rim` の回転と受け口の `Value` は diff に出ない |
| 撮影とプリセットを戻した後の diff（最後、07:50:40） | 0 件（変更なし 2933） |

- どの apply の前の diff も、変更は `Root/KisarazuMegaStage/Screens/Vision rim/` と `Vision rim drivers` の下と asset だけ。2 つのパネルの URL の入力欄の TextField は変更なし（no-op）だった
- Slot の並び（実機）: `Vision rim`・`Vision rim drivers` は `Screens` の子の並びの最後（`Vision spin drivers` の後）に、この順で作られた。`Vision rim` の子と `Vision rim assets` の子も、宣言の並びと同じ順になった（inspect）
- inspect（最後の apply の後）: `vision-rim` の下の 12 個の Component の `Enabled` は true。5 つの `MeshRenderer` は `Materials` が `vision-rim-material` の 1 つで、`Mesh` は `top-in` が `vision-rim-mesh-in`、`top-out` が `vision-rim-mesh-out`、`bottom-in` が `vision-rim-mesh-in-bottom`、`bottom-out` が `vision-rim-mesh-out-bottom`、`under` が `vision-rim-mesh-under`。`ShadowCastMode` は Off。mesh の field は宣言の値。テクスチャの URL は `local://` に取り込まれた。`StaticTexture2D` の `CrunchCompressed` は true（型の既定。宣言に書いていない）。`Vision rim mesh under`・`Vision rim mesh in bottom` の Slot の回転は [0, −1.49 × 10⁻⁸, 0, 1] で（宣言に回転は書いていない）、0 と見なせる（diff は 0 件）
- validate の数（`resoloop validate content/main.json`）: Slot 997 → 1012、Component 1577 → 1590、参照 1442 → 1455。issues 0。`--strict` も ok。`limits.expandedNodes` は変えずに足りた
- `flux validate-manifest` は ok（`screen-spin` は port 2・binding 2。ほかの 5 つは前と同じ）。`flux check flux/ScreenSpin.pg --project flux` は診断 0
- deploy（最後、07:45:21〜07:45:59）: `screen-spin` が `update`（理由「source or transitive dependency changed」）。ほかの 5 つ（`init`・`lighting`・`screens`・`crowd`・`drones`）は `no-op`（理由「source and transitive dependency hashes match deploy state」。モジュールの Slot の ID は前と後で同じ）。bindings はすべて member に解決され、`RimRot` は floatQ の `vision-rim-rot` の `Value` に、`Rot` は前と同じ `vision-spin-rot` の `Value` に解決された
- deploy の後（実機）: `KisarazuMegaStage` の直下は 45 個のままで、`ScreenSpin` は 1 つ（hierarchy）。作り直された `ScreenSpin` は `IsActive` true で、直下は 32（ノード 30 と `Assets: Heap`・`Assets: Templates`）、その下の Slot は 34・Component は 39（root を除く。inspect の `--depth 4`）。Component はすべて `Enabled` true、非アクティブな Slot は `Assets: Templates` の 1 つだけ。2 つの Drive の参照の先は、deploy の結果の binding の `targetId` と一致した（inspect）

実機の読み取り（最後の deploy の後）: 1 回の observe で `$member:vision-rim-rot.Value` と `$member:vision-spin-rot.Value` を一緒に読み、角度は 2 atan2(y, w)（上から見て時計回りを正、0〜360°）とした。リングは 1 回の読み取り（約 2 秒）の間に数十度動くので、時刻とは照合せず、次の 2 つで確かめた。

- **同時の関係:** 同じ observe の中で a_rim ≡ −20 × a_screen（mod 360°）が成り立つか
- **向きと速さ:** 続けて読んだときにリングの角度が毎回減るか、平均の速さが毎秒 24° の ±10%（21.6〜26.4°/s）に入るか。1 回の変化は 180° より小さい

| 読んだ順 | observe の時刻 | a_rim | a_screen | a_rim − (−20 a_screen) |
|---|---|---|---|---|
| リング → スクリーン 1 | 07:46:16.99〜07:46:18.84 | 228.913° | 132.934° | +7.597° |
| リング → スクリーン 2 | 07:46:18.84〜07:46:20.83 | 182.906° | 135.296° | +8.821° |
| リング → スクリーン 3 | 07:46:20.84〜07:46:22.93 | 131.679° | 137.835° | +8.373° |
| リング → スクリーン 4 | 07:46:22.93〜07:46:24.74 | 86.875° | 140.015° | +7.176° |
| リング → スクリーン 5 | 07:46:24.75〜07:46:26.71 | 40.878° | 142.376° | +8.393° |
| リング → スクリーン 6 | 07:46:26.72〜07:46:28.59 | 353.680° | 144.657° | +6.817° |
| スクリーン → リング 1 | 07:46:41.49〜07:46:43.34 | 353.268° | 161.996° | −6.802° |
| スクリーン → リング 2 | 07:46:43.35〜07:46:45.16 | 309.668° | 164.177° | −6.800° |
| スクリーン → リング 3 | 07:46:45.17〜07:46:47.01 | 265.266° | 166.337° | −7.999° |
| スクリーン → リング 4 | 07:46:47.01〜07:46:48.86 | 220.858° | 168.558° | −7.979° |

- x・z の成分は 20 個の値とも 0（傾きは無い）
- **同時の関係:** 1 回の observe の中の差は、リングを先に読むと +6.8〜+8.8°、スクリーンを先に読むと −6.8〜−8.0° で、読む順で符号が変わった。observe は 2 つの member を順に読み、その時刻の差（24°/s で割って約 0.3 秒）の分だけリングが動く見込み（読む時刻は記録されないので確かめていない）。2 つの順の平均（+7.863° と −7.395°）を合わせると +0.234° で、5° の内
- **向きと速さ:** 続けて読んだ 8 回の変化（読んだ時刻は各コマンドの始まりと終わりの中点とした）は、リングがどれも減る向きで −43.6〜−51.2°（間は 1.83〜2.05 秒）。平均の速さは −24.14°/s（9.744 秒、6 回の読み取り）と −23.98°/s（5.522 秒、4 回）で、毎秒 24° の ±10% の内。スクリーンは同じ間に +2.16〜+2.54° 増え、ω × 間との差はどれも 0.17° 以下（許す差 2°）。リングとスクリーンの変化の符号は逆

撮影: `resoloop capture content/main.json --camera <カメラ> --output artifacts/screens-rim-<段階>-<カメラ>.jpg --url ws://localhost:<ポート>`（画像は Git の追跡外）。表示は今の設定のまま（ライブ映像。`show-screen-source` 0、`show-camera` 0）。書き込みは、プリセット 6 の撮影のための `show-preset` の `Value` だけ（下）。下の表は、最後の deploy の後に撮ったもの。

| 画像（`artifacts/screens-rim-...`） | 撮り始めた時刻（UTC） | 見えたこと |
|---|---|---|
| `f-p0-a-<3 つのカメラ>` と `f-p0-b-<3 つのカメラ>`（プリセット 0。`overhead`・`screens-view-center-n`・`screens-view-arena-ne` を、カメラごとに 2 枚続けて撮った） | 07:47:15.94〜07:47:49.21 | 下の項目 |
| `f-p0-<6 つのカメラ>`（プリセット 0。`screens-rim-close-under-in`・`screens-rim-close-under-out`・`screens-rim-close-in-bottom`・`screens-rim-close-out-bottom`・`screens-rim-close-in-top`・`screens-view-stage-ne`） | 07:47:55.49〜07:48:30.12 | 下の項目 |
| `f-p6-a-<2 つのカメラ>` と `f-p6-b-<2 つのカメラ>`（プリセット 6。`overhead`・`screens-view-center-n`） | 07:49:29.68〜07:49:47.41 | 下の項目 |
| `f-p6-<4 つのカメラ>`（プリセット 6。`screens-view-arena-ne`・`screens-rim-close-under-in`・`screens-rim-close-under-out`・`screens-view-stage-ne`） | 07:49:53.68〜07:50:12.21 | 下の項目 |

- **下の面:** 下から見上げるカメラ（`screens-view-center-n`・`screens-view-arena-ne`・`screens-view-stage-ne`）で、下の縁は、縦の面と下の面が続いた虹色の帯に写った（下の面を足す前より太い）。近くのカメラ `screens-rim-close-under-in`・`screens-rim-close-under-out` では、縦の面と下の面が境目なく同じ色に続いた（上の「形と位置（screens-rim）」）
- **画像の面:** どの画像でも、画像の面は欠けずに写り、リングは上下の縁の帯に写った。夜（プリセット 0）は画像の面が灰色、全体照明（プリセット 6）は白に近く、どちらでもリングは画像の面より目立ちすぎなかった
- **ちらつき:** リングと帯が重なる所と、下の面と帯の底の面が重なる所に、描き合いの細かい模様は写らなかった（静止画で見た。下の「確かめていないこと（screens-rim）」）。ステージの中心から見た下の面の中に、暗い点線が写った。`--width 3840 --height 2160` で撮り直すと、手前のトラスのリング（[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)。r 23.12〜23.88、上面 y 22.18）の格子だった。ステージの中心の目から、トラスの上面は仰角 38.18〜39.09°、下の面は 38.62〜39.43° に見え、重なる（計算値）。下の面を 0.05 m まで離しても点線は変わらなかった（下の「決めたこと（screens-rim）」）
- **`overhead` で測った向き（計算）:** 画像の中心から 150〜230 画素の輪の上で、彩度 0.55・明度 0.45 を超える画素（リング）の色相を方位 1° ごとに平均し、2 枚の間でいちばんよく重なる回し方を求めた。継ぎ目は [上空のスクリーンの回転（screens-spin）](#上空のスクリーンの回転screens-spin)の「反映と撮影（screens-spin）」と同じ測り方（彩度 0.35 未満の画素）。画像の上を北、右を東とし、時計回りを正とした（計算のスクリプトは Git に入れていない）

| 組 | スクリーンの継ぎ目 | 継ぎ目から求めた 2 枚の間 | リングの色の並び（180° ごとに同じ） | 反時計回りの見込み（−24°/s × 間） | 時計回りなら |
|---|---|---|---|---|---|
| プリセット 0（`f-p0-a-overhead`・`f-p0-b-overhead`） | +8.3° | 6.9 秒 | −167.0°（+13.0° と同じ） | −166.0°（+14.0° と同じ） | +166.0°（−14.0° と同じ） |
| プリセット 6（`f-p6-a-overhead`・`f-p6-b-overhead`） | +6.9° | 5.75 秒 | +38.0°（−142.0° と同じ） | −138.0°（+42.0° と同じ） | +138.0°（−42.0° と同じ） |

- 1 枚の撮影に約 6 秒かかり、その間に描く時刻が決まらないので、2 枚の間は、スクリーンの継ぎ目の動き（1.2°/s）から求めた。リングは 2 枚の間に 90° より大きく回るので、色の並びのずれだけでは向きを決められない。継ぎ目から求めた間で見込んだ値と比べると、反時計回りの見込みとの差は 1.0°・4.0°、時計回りの見込みとの差は 27.0°・80.0° で、反時計回りに合う（計算値）。向きと速さは、上の observe で確かめた
- **プリセット 6 の書き込み:** 07:49:11 の observe で `show-preset` は 0（書く前の値）。07:49:20 に `resoloop component set` で `show-preset` の `Value` を 6 にし（Component の ID は observe の全文から取った）、observe で 6 と、`stage-light-color` が (1, 0.97, 0.92)（プリセット 6 の値）であることを確かめた。撮った後、07:50:22 に 0 に戻し、observe で、8 つの設定値が書く前と同じ（`show-preset` 0・`show-brightness` 1・`show-screen-source` 0・`show-camera` 0・`show-url` 空でない（値は写さず、書く前の値と同じことだけを確かめた）・`show-mute` false・`show-crowd-motion` false・`show-bpm` 120）で、`stage-light-color` が (1, 0.95, 0.85)（プリセット 0 の値）に戻ったことを確かめた。その後の diff は 0 件
- 撮影で、周を回る回数（2）・明るさ（`TintColor` 0.8）・帯からの距離（縦の面 0.02 m、下の面 0.02 m）は変えていない

### 資源（screens-rim）

| 項目 | 値 |
|---|---|
| mesh | `CylinderMesh` 4 つと `ConeMesh` 1 つ（手続きの mesh。ファイルは無い）。三角形は 1 つで 752（側面 376 × 2、ふた無し。計算値。Resonite が作るので数えていない）。5 つの `MeshRenderer` で描くので、描く三角形は 3,760（計算値） |
| 描く単位 | 5（`MeshRenderer` 5 つ、材質 1 つ） |
| 材質 | `UnlitMaterial` 1 つ（5 枚で共有） |
| テクスチャ | `StaticTexture2D` 1 つ（1024 × 16 画素、ファイル 261 バイト） |
| Slot・Component | Slot 15・Component 13（validate の差） |
| ProtoFlux | `ScreenSpin` のノードが 14 から 30 に増えた |
| ファイル | 増えたのは画像と `README.md` の 2 つ（Codex）。どれも 50 MB 未満 |
| Meshy | 使っていない。消費 0 |

### 決めたこと（screens-rim）

- **回転の速さ（利用者の指示、2026-12-04）:** 最初はスクリーンと同じ毎秒 1.2°（1 周 300 秒）で逆向きに回した。利用者の指示で 2 倍（毎秒 2.4°、1 周 150 秒）にして deploy し、続く指示「今の 10 倍」で、毎秒 24°（1 周 15 秒）にした。向きはずっとスクリーンと逆
- **下の面を足した（利用者の指示、2026-12-04）:** 「リングの下側も同じ色に」の意味を尋ねた答え（枠の下の面も虹色に）による。上の縁の上の面は含めない。縦の面と同じ材質・同じ回る Slot に置き、同じ方位に同じ色が来るようにした（司令塔の裁定）
- **下の面の mesh を `ConeMesh` にした:** 型の情報で `ConeMesh`（`Height`・`RadiusBase`・`RadiusTop`・`Sides`・`Caps`・`FlatShading`・`UVScale`）を確かめ、高さをほぼ 0 にして平らな輪にした。`CylinderMesh` と同じく周に沿う側面を作る型で、撮影で、u が円筒と同じ向きに増え、同じ方位で u の差が 0 か 0.5 になることを確かめた（どちらかは区別できない。上の「形と位置（screens-rim）」）。`RingMesh`（`InnerRadius`・`OuterRadius`・`Segments`・`Arc`・`Rotation`・`UVScale`）も型としてあったが、UV の割り当てと輪の向きを確かめていないので使っていない
- **下の縁の縦の面を延ばした:** 下の面との間のすき間が撮影で見えたため（上の「形と位置（screens-rim）」）。上の縁は変えないので、下の縁の円筒を別の mesh にした
- **下の面の高さは帯の底の 0.02 m 下のまま:** ステージの中心から見た下の面の暗い点線をちらつきと考えて、下の面を 0.05 m 下（y 26.95）に、縦の面を y 26.945 まで延ばして撮り直したが、点線は変わらなかった。手前のトラスの格子だったので（上の「反映と撮影（screens-rim）」）、0.02 m に戻した
- **observe の照合の仕方:** リングが速いので、時刻との照合をやめ、同じ observe の中の関係と、続けて読んだときの向きと速さで確かめた（司令塔の指示）。同じ observe の中の差が読む順で符号を変えたので、両方の順で読んで合わせた
- **カメラを 5 つ足した:** 既存のカメラ（ステージの中心から約 38 m 先など）では、リングの高さ 0.50 m のずれ（`CylinderMesh` の原点の位置）や、下の面と縦の面のすき間を見分けられないため。`screens-rim-close-in-bottom`（(0, 27.25, 25.7) から (0, 27.25, 28.8) へ）、`screens-rim-close-out-bottom`（(0, 27.25, 32.5) から (0, 27.25, 29.4) へ）、`screens-rim-close-in-top`（(0, 52.95, 25.7) から (0, 52.95, 28.8) へ）、`screens-rim-close-under-in`（(0, 25.2, 26.6) から (0, 27.0, 29.1) へ）、`screens-rim-close-under-out`（(0, 25.2, 31.6) から (0, 27.0, 29.1) へ）。どれも `fieldOfView` 30、1280 × 720
- **虹色を画像にした:** 手続きのグラデーションのテクスチャ `GradientStripTexture` は、型の情報の取得で失敗したので使わなかった（`resoloop type query` は `REFLECTION_CHECK_FAILED`、差分のコードは `COMPONENT_TYPE_NOT_FOUND`。この型を含む宣言の `resoloop type check --manifest` は `APPLY_VALIDATION_FAILED`（`COMPONENT_TYPE_NOT_FOUND`））。mesh は手続きの mesh のまま、虹色は Codex が作った画像にした（司令塔の裁定）
- **周を回る回数を材質の `TextureScale` で決めた:** 5 枚が 1 つの材質を共有するので、値が 1 か所で済む。mesh の `UVScale` は [1, 1] にした（mesh のどれも直す必要が無いように）
- **受け口を `vision-rim` の外に置いた:** `vision-rim` の中に置くと受け口ごと回るため、受け口だけをまとめる Slot `vision-rim-drivers` を、`vision-spin-drivers` と同じ形で `Screens` の子の並びの末尾に足した（司令塔の裁定）。apply は新しい Slot を親の子の並びの最後に作るので、宣言と実機の並びがそろう
- **テクスチャ・材質・mesh を `vision-rim` の下に置いた:** 回る Slot の下でも、テクスチャ・材質・mesh は描く形に関わらない。同じ型の Component を 1 つの Slot に 2 つ以上置かない決まり（[材質](#材質)）に合わせ、mesh 5 つと `MeshRenderer` 5 つは Slot を分けた
- **`show-brightness` に合わせない:** 上の「色と明るさ（screens-rim）」（司令塔の裁定）
- **`ShadowCastMode` を Off にした:** 照明の Light は影を落とさない（`ShadowType` None）ので見た目は変わらない見込み。光の筋（`beam-<i>-renderer`）と同じ

### 確かめていないこと（screens-rim）

- **プリセット 5 と、模様の表示で明るさを下げたときの明るさ:** プリセット 5（暗転）では、模様の表示（`show-screen-source` 3）は代表の色が黒になり、既定のライブ映像（`show-screen-source` 0）は映す会場が暗くなる（[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)のプリセットの表で、光の筋もライトも消え、ステージは暗い）。どちらの表示でも画像の面が暗く写り、リング（`TintColor` 0.8。Unlit なので暗転でも暗くならない）が画像の面より明るくなり得る。模様の表示で `show-brightness` を下げたときも同じ（`ScreenDrive.pg` とプリセットの表を読んだ結論。撮っていない。この子では `show-screen-source` と `show-brightness` を書かない）
- **ほかのプリセットと明るさ:** 撮ったのはプリセット 0 と 6（明るさ 1）だけで、縁が画像の面より目立ちすぎないことを確かめたのも、この 2 つだけ。リングは Unlit で、照明の影響を受けないので、ほかのプリセットと明るさでも同じ明るさに写る見込み（読んだ結論）。画像の面の側は、表示とプリセットで明るさが変わる（上の項目）
- **ちらつき:** 静止画で、描き合いの模様が無いことを見ただけ。毎秒 24° で動いている間の見え方と、VR の表示・ほかの距離や角度からの見え方は確かめていない
- **頂点の位置と三角形の数:** `CylinderMesh`・`ConeMesh` が作る頂点の位置（`ConeMesh` が高さを原点の上下に半分ずつ置くかを含む）と、三角形の数は、実機で読んでいない（上の計算はその前提）
- **observe の読む時刻:** 1 回の observe の中で 2 つの member を読む時刻の差（約 0.3 秒）は、読む順で符号が変わったことからの見込み。読む時刻そのものは記録されない
- **隠れる範囲の増える量:** 計算値だけ。撮影では、画像の面が欠けないことを見たが、増えた量は測っていない
- **テクスチャの圧縮:** `CrunchCompressed` は型の既定の true のまま。撮影で、色の段や塊は見えなかったが、圧縮しない場合と比べていない
- **`RingMesh`:** UV の割り当てと輪の向きは確かめていない（使っていない）
- **2 人以上での見え方と、保存して開き直したとき:** 確かめたのは 1 人（このセッションのホスト）での値と撮影だけ。開き直した後に `ScreenSpin` が残って縁も回り続けることと、そのときの宣言の diff も確かめていない（Issue の対象外）
- **負荷:** 5 つの `MeshRenderer`（描く三角形 3,760。計算値）と、毎フレームの `vision-rim` の回転の更新の負荷は測っていない
- **見た人の感じ方:** スクリーンと縁が逆に回る（見かけの差 25.2°/s）ことで、VR で酔いやすくないか、見にくくないかは、人が見て確かめていない（下の「後の子に持ち越すこと（screens-rim）」）
- **この子の対象外:** パネルから縁の色・回転を操作すること、照明のプリセットに合わせて縁の色を変えること、10 人を超える負荷（Issue の対象外）

### 後の子に持ち越すこと（screens-rim）

後の子が使う値は、上の「後の子が使う値（screens-rim）」の表にある。

- **`finish`（#18）:**（変わったこと: `finish` の利用者の確認 2（1 人）で、保存して開き直した後も縁とスクリーンが回り続けることを確かめた。重さは確認 1 で問題なしとの答え。2 人での見え方と、プリセット 5・模様の表示での縁の明るさは、確認の項目に入れていない。[仕上げの確認（finish）](#仕上げの確認finish)）2 人での見え方（縁もスクリーンも同じ角度に見えるか）、保存して開き直した後に `ScreenSpin` が残り、縁とスクリーンが回り続けることと宣言の diff が 0 件であること、負荷（`MeshRenderer` 5 つ・描く三角形 3,760（計算値））、プリセット 5（表示によらず。既定のライブ映像を含む）と、模様の表示で明るさを下げたときに、リングが画像の面より明るくなり得ること（上の「確かめていないこと（screens-rim）」）
- **`finish`（#18）の利用者の VR の確認:** 周りを囲む大きな輪が速く回る（毎秒 24°、1 周 15 秒。外側の面で約 12.4 m/s。スクリーンとの見かけの差 25.2°/s）ので、VR で酔いやすくないか、見にくくないかを、利用者が VR で見て確かめる。ステージの中心から内側の面を、アリーナから外側の面と下の面を見上げる位置で見る（変わったこと: `finish` の利用者の確認 1 は、ステージの中心・縁・アリーナから見た酔いやすさ・見にくさ・重さで、問題なしとの答え。スクリーンと縁は回っていた見込み（止める設定が無い。読んだ結論）だが、確認 1 の項目にスクリーンの回転は名指ししていない。[仕上げの確認（finish）](#仕上げの確認finish)）
- **スクリーンのまわりに物を置く・飛ばす子:** 枠と画像の面に、リングを足した外形は r 28.68〜29.52、y 26.975〜53.20（[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)の「後の子が使う値（round-screens）」の枠の外形より、内と外に 0.02 m、下に 0.025 m 広い）
- **縁の明るさを表示に合わせるとき:** 模様の表示だけで明るさに合わせるには、`ScreenSpin` に `show-screen-source` と `show-brightness` の入力を足し、`vision-rim-material` の `TintColor` を `initialFields` に移して駆動する（宣言が `fields` で管理する値を駆動すると、[照明の演出（show-lighting）](#照明の演出show-lighting)の「駆動と宣言の管理」の衝突になる）。この子では作っていない

## 動画の音量のバー（screen-volume）

スクリーンで動画を流すときの音量を、2 つの演出パネル（操作卓の `panel` と持ち運び用の `panel-portable`）のバーで調整できるようにした（Issue #52、子キー `screen-volume`）。9 個目の設定値 `show-volume` を足し、`ScreenDrive` が `show-mute` と `show-volume` から音の出口 `vision-audio` の `Volume` を駆動する。範囲外の値は `Init` が 1.0 に戻す。Meshy は使っていない（消費 0）。

- **宣言で変えたもの:** `content/megastage/show.json`（設定値 `show-volume-field`、2 つのパネルの消音の行の子と `Logic` の子）
- **ProtoFlux で変えたもの:** `flux/ScreenDrive.pg`（入力 `Volume` と `AudioVolume` の式、冒頭のコメント）、`flux/Init.pg`（入力 `Volume` と 1 行の確かめ、冒頭のコメント）、`flux/resoloop.flux.json`（行 `init` と `screens` の `bindings` に `Volume`）
- **変えていないもの:** 今ある 8 個の設定値、2 つのパネルの今の 8 項目のつなぎ方・行の高さ・間隔・余白、`panel` の位置と回転、`panel-portable` の最初の位置と回転・Canvas の大きさ・帯、`vision-audio` の宣言（`MinDistance`・`MaxDistance` など）、`ScreenDrive.pg`・`Init.pg` のほかの計算と確かめ、`flux/` のほかの `.pg` と manifest のほかの行、`content/main.json`（カメラと `limits`）、ほかの宣言のファイル、`scripts/`

### 後の子が使う名前と値（screen-volume）

子キー `panel-respawn`（#50。持ち運び用のパネルのひな形に、この音量の項目も入る）と `finish`（#18）が使う。

| 項目 | 値 |
|---|---|
| 設定値 | `show-volume`（`[FrooxEngine]FrooxEngine.ValueField<float>`、既定値 1.0 を `initialFields` に書いた）。読むときは `$member:show-volume.Value` |
| 子 Slot | `show-volume-field`（名前 `Volume`）。`show` の子の並びの末尾（`panel-portable` の後） |
| 範囲と意味 | 0〜1。動画の音量。`show-mute` が true のときは、値によらず音は 0 |
| 音量の式（`ScreenDrive`） | `show-mute` が true → 0。false → `show-volume` を 0〜1 に丸めた値（1 より大きければ 1.0、0 より小さければ 0.0）。NaN → 0.0 |
| 範囲外の値（`Init`） | 0〜1 の外か NaN なら、ホストの `OnStart` で 1.0 を書く。範囲内の値は書かない |
| 消音との関係 | バーを動かしても消音は切らない（消音とバーは別々に操作する） |
| `panel` の音量の項目 | 消音の行 `row-mute` の子の末尾に、`row-volume-label`（名前 `Volume label`）・recipe `slider` の `$with` の key `volume`（名前 `Volume slider`。生成される Component は `uix-slider--volume-slider`・`uix-slider--volume-rect`）・`volume-value`（名前 `Volume value`）。つなぎ方は `panel-logic-volume`（名前 `Volume binding`、`panel-logic` の子の末尾）の `volume-copy`・`volume-format` |
| `panel-portable` の音量の項目 | 消音の行 `panel-portable-row-mute` の子の末尾に、`panel-portable-row-volume-label`・`$with` の key `pp-volume`（`uix-slider--pp-volume-slider`）・`panel-portable-volume-value`。つなぎ方は `panel-portable-logic-volume` の `panel-portable-volume-copy`・`panel-portable-volume-format` |
| つなぎ方 | `ValueCopy<float>`（`volume-copy`・`panel-portable-volume-copy`）が `show-volume.Value` をそれぞれのスライダーの `Value` へ写す。WriteBack true。数字は `ValueTextFormatDriver<float>`（`volume-format`・`panel-portable-volume-format`、書式 `{0:0%}`）。2 つのパネルは同じ `show-volume` を読み、写し先（それぞれのスライダーと Text）は重ならない |
| スライダー | `Min` 0・`Max` 1、Horizontal、`initial` 1.0。つまみ（黄色の 28 × 40）・線（高さ 8）・面（透明、操作を受ける）は明るさのスライダーと同じ値 |

- 後の子が 9 つの設定値を数えるときは、`show-volume` を含める（`show` の子は 11: 設定値 9 と `panel`・`panel-portable`）
- `panel-respawn`（#50）が持ち運び用のパネルのひな形を作るときは、消音の行の子の 5 つ（`Label`・`Mute toggle`・`Volume label`・`Volume slider`・`Volume value`）と `panel-portable-logic-volume` を含める

### 音量の項目の置き方（screen-volume）

- **消音の行の中に並べた（司令塔の裁定）:** 最初の Spec は、消音の行の下に新しい行 `row-volume` を足す形だった。実装の前に、apply は新しい Slot を親の子の並びの最後に作ることを実機で確かめた（`show` の子の並びは、宣言では設定値 8 つが `panel` の前にあるが、実機では `Panel` が先で、設定値 8 つは後から作られたので後ろにある。それでも diff は 0 件で、diff は子の並びを比べない）。ResoLoop のソースを読んだ結論でも、Slot を作るときに `OrderOffset` を渡さず、生成する宣言の Slot に並びを指定する手段は無い。このため、消音の行の下に書いた新しい行は、実機では中身の最後（BPM の行の下）に作られ、「観客」のまとまりに表示される。並びを直すには既存の行の削除か親の付け替え（`relocate`）が要るので、音量を消音の行の子の末尾に並べた。行の子の末尾に足すので、宣言と実機の並びがそろう（実機の inspect: 2 つの消音の行の子は `Label`・`Mute toggle`・`Volume label`・`Volume slider`・`Volume value` の順）
- **高さは変えていない:** 行の数が変わらないので、2 つのパネルの中身の高さは前のまま（`panel` は 752 のうち 738、`panel-portable` は 688 のうち 678）。Canvas の大きさ・行の高さ・間隔・余白も変えていない
- **横の幅（計算値。Canvas の単位）:** 中身の幅は 1136（1200 − 左右の余白 32 × 2）で、2 つのパネルで同じ。消音の行は、名前 150・トグル 180・音量の名前 120・数字 110 と間隔 10 × 4 の 600 を使い、バーは残りの 536（`panel` で 0.536 m、`panel-portable` で 0.268 m）。明るさのバーは 856（名前 150・数字 110・間隔 10 × 2 の残り）。バーの右の端と数字の位置は、明るさ・BPM の行と同じ所にそろう（撮影で確かめた）
- **当たりの高さ:** バーの面（`volume-hit`）の高さは、行の高さ 52（行の HorizontalLayout の `ForceExpandHeight` true）で、明るさのバーと同じ
- **音量の名前:** 「音量」、`Size` 26、色 (0.85, 0.88, 0.93)（明るさの名前と同じ）。幅は 120 で中央寄せにした。明るさと同じ幅 150・左寄せでは、「音量」がトグルの右 10 単位のすぐ横に来て、トグルの「オン」「オフ」と続けて読める。幅 120 の中央寄せでは、文字（約 52 単位）の左右に約 34 単位の余白ができ、トグルとの間は約 44 単位になる（計算値）

### ProtoFlux（screen-volume）

- `ScreenDrive.pg`: `in Volume: float` を足し、`_volume = if not (Volume >= 0.0) then 0.0 else if Volume > 1.0 then 1.0 else Volume;`、`AudioVolume = if Mute then 0.0 else _volume;` にした。NaN は `Volume >= 0.0` が偽になるので 0.0。`Clamp01_Float` を使わなかったのは、NaN を渡したときに何を返すかを確かめていないため。音量の式は `_src`（映すもの）を読まないので、映すものがライブ映像・画像・模様のときも、`vision-audio.Volume` は同じ式に従う（`ScreenDrive.pg` を読んだ結論）。ほかの計算は変えていない
- `Init.pg`: `in Volume: float mutable` と `if not (Volume >= 0.0 and Volume <= 1.0) then Volume <- 1.0;` を、ほかの 5 つと同じ `Sequence` の最後に足した。確かめは 6 つになった
- manifest: 行 `init` と `screens` の `bindings` に `Volume`（`$member:show-volume.Value`、`source`）を足した
- `flux check flux/ScreenDrive.pg --project flux`・`flux check flux/Init.pg --project flux`: どちらも診断 0。`flux validate-manifest`: ok（`init` port 6・binding 6、`screens` 18・18、ほかの 4 つは前と同じ）
- `flux build`（`--out` で出力を Git の外に書いて数えた）: `Init.pg` 50 → 60 ノード、`ScreenDrive.pg` 203 → 212 ノード。前の数は、変える前のソースを同じ方法で数えたもので、前の節の記録（50・203）と同じ

### 反映の記録（screen-volume）

手順は、宣言を先に apply して `show-volume` を作り、その後に Flux を deploy した（binding の target が解決できるように）。時刻は手元の UTC（2026-12-04）。

| 段階 | 時刻 | 結果 |
|---|---|---|
| 反映前の diff | 08:27:53〜08:28:00 | 作成・更新・名前の変更・削除 0（変更なし 2933） |
| apply の前の diff | 08:35:19〜08:35:25 | 作成 46（Slot 13・Component 33）。更新・名前の変更・削除 0。すべて `Root/KisarazuMegaStage/Show/` の下（2 つのパネルの `Logic/Volume binding` と `Content/Mute row/` の下の 5 つ、`Show/Volume`）。`relocate`・`recreate`・`STABLE_COMPONENT_AMBIGUOUS`・`APPLY_ASSET_MIGRATION_UNVERIFIED` は無く、2 つのパネルの URL の入力欄の TextField は変更なし |
| apply | 08:35:32〜08:36:39 | Slot 13・Component 33 を作った。更新 0 |
| apply の後の diff | 08:36:44〜08:36:50 | 0 件（変更なし 2979） |
| `show-volume` に 1.5 を書く | 08:40:34 | 書く前（08:40:22 の observe）は 1。書いた後（08:40:35 の observe）は 1.5、2 つのパネルの数字は「150%」 |
| `flux deploy-manifest` | 08:40:53〜08:41:41 | `init`・`screens` が `update`（理由「source or transitive dependency changed」）。`lighting`・`crowd`・`drones`・`screen-spin` は `no-op`（理由「source and transitive dependency hashes match deploy state」）。bindings はすべて member に解決された |
| deploy の後の observe | 08:41:54〜08:42:03 | `show-volume` は 1（`Init` の `OnStart` が 1.5 を 1.0 に戻した。下の項目） |
| deploy の後の diff | 08:42:36〜08:42:41 | 0 件（変更なし 2979） |
| 確かめと戻した後の diff（最後） | 08:45:05〜08:45:11 | 0 件（変更なし 2979） |

- 反映の時、映すものは動画（`show-screen-source` 1）で、消音は切れていた（利用者が入れた状態）。deploy で `ScreenDrive` が作り直されると、動画が先頭からかけ直され、利用者が入れた URL が読み込み直される（`ScreenDrive.pg` を読んだ結論。再生位置は読んでいない）。利用者に伝えて許可を得てから deploy した
- **`Init` が 1.0 に戻したことの根拠:** 1.5 を書いた後の observe（08:40:35〜08:40:38）では 1.5 のままで、deploy の後（08:41:54）に 1 だった。スライダー（`Max` 1）が値を丸めて設定値に書き戻した見込みは、下の実機の確かめで退けた（1.5 を書いて 14 秒の間、`show-volume` とスライダーの `Value` は 1.5 のままだった）
- deploy の後（inspect、`--depth 4 --members`）: `Init` と `ScreenDrive` のモジュールの Slot は親が `KisarazuMegaStage`、`IsActive` true。Component はすべて `Enabled` true、非アクティブな Slot は `Assets: Templates` の 1 つだけ。入力の参照先は binding の `targetId` と一致した（`Init` 6、`ScreenDrive` 8。`Volume` はどちらも `show-volume` の `Value`）。`ScreenDrive` の出力 10 個の Drive の先も一致した
- deploy の後の `ScreenDrive` が駆動する 10 個（observe、08:41:54〜08:42:03）: `vision-texture-select.Index` 1、カメラ 5 台の `Enabled` はすべて false、`vision-image.URL` は null、`vision-video.URL` は `show-url` と同じ文字列（値は写さず、同じであることだけを確かめた）、`vision-audio.Volume` 1（消音が切れていて `show-volume` 1）、`vision-material.TintColor` 白。今の設定値（動画）どおり
- `KisarazuMegaStage` の直下は deploy の前も後も 45 個で、名前の集合も同じ（hierarchy）
- 2 つのパネルの `Mute row` の下の Component（27 個ずつ）は、すべて `Enabled` true（inspect）。参照の先（observe）: `volume-copy` の `Source` は `show-volume` の `Value`、`Target` は `uix-slider--volume-slider` の `Value`、`panel-portable-volume-copy` の `Target` は `uix-slider--pp-volume-slider` の `Value`、`volume-format` の `Text` は `volume-value-text` の `Content`
- validate（`resoloop validate content/main.json`）: ok。Slot 1012 → 1025、Component 1590 → 1623、参照 1455 → 1467、issues 0。`limits.expandedNodes` は変えずに足りた
- uix audit（apply の後）: `resoloop uix audit '$slot:panel' --state .resoloop/state/world-kisarazu-megastage.json --strict --depth 8 --max-slots 256`（`'$slot:panel-portable'` も同じ）が、どちらも成功した。指摘 0（観測した Slot は `panel` 107・`panel-portable` 109、`truncated` false。`structuralOnly` true・`verification` partial で、操作は確かめていない）。報告は `artifacts/screen-volume-panel-audit.json`・`artifacts/screen-volume-panel-portable-audit.json`（Git の追跡外）
- `./scripts/verify.sh </dev/null` は終了コード 0

### 実機の確かめ（screen-volume）

パネルの操作の代わりに、`resoloop component set` で `show-mute` と `show-volume` の `Value` だけを書いた（Component の ID は observe の出力から取った）。書く前の値（08:40:22〜08:40:27 の observe）は `show-mute` false・`show-volume` 1 で、確かめた後はこの値に戻した（司令塔の裁定。既定値の `show-mute` true には戻していない）。1 行は、書いた時刻と、その直後の observe の時刻と値。

| 書いたもの | 書いた時刻 | observe の時刻 | `show-mute` | `show-volume` | `vision-audio.Volume` | 2 つのスライダーの `Value` | 2 つの数字 |
|---|---|---|---|---|---|---|---|
| `show-volume` 0.3 | 08:42:53 | 08:42:54〜08:43:01 | false | 0.3 | 0.3 | 0.3・0.3 | 「30%」「30%」 |
| `show-mute` true | 08:43:36 | 08:43:37〜08:43:44 | true | 0.3 | 0 | 0.3・0.3 | 「30%」「30%」 |
| `show-volume` 0.6（消音のまま） | 08:43:44 | 08:43:45〜08:43:52 | true | 0.6 | 0 | 0.6・0.6 | 「60%」「60%」 |
| `show-mute` false | 08:43:52 | 08:43:53〜08:43:59 | false | 0.6 | 0.6 | 0.6・0.6 | 「60%」「60%」 |
| `show-volume` 1.5 | 08:44:04 | 08:44:05〜08:44:11 | false | 1.5 | 1 | 1.5・1.5 | 「150%」「150%」 |
| （書かずにもう一度読む） | — | 08:44:11〜08:44:18 | false | 1.5 | 1 | 1.5・1.5 | 「150%」「150%」 |
| `show-volume` −0.2 | 08:44:18 | 08:44:19〜08:44:25 | false | −0.2 | 0 | −0.2・−0.2 | 「-20%」「-20%」 |
| `show-volume` NaN | 08:44:30 | 08:44:32〜08:44:38 | false | NaN | 0 | NaN・NaN | 「NaN」「NaN」 |
| `show-volume` 1.0（戻す） | 08:44:43 | 08:44:45〜08:44:51 | false | 1 | 1 | 1・1 | 「100%」「100%」 |

- NaN は `component set ... Value NaN` で書けた（observe の型は `System.Single`、値は `NaN`）
- 範囲外の値と NaN でも、`ScreenDrive` は書かない（設定値に書くのは `Init` だけ）。範囲外の値のとき、パネルの数字は「150%」「-20%」「NaN」をそのまま示す。つまみの位置は撮っていない
- 消音を切らずにバーの値を変えても、消音は変わらない（`show-mute` は書いたときだけ変わった）
- 最後の observe（08:45:00〜08:45:05）: 9 つの設定値は、書く前の読み（08:40:22）と同じ（`show-preset` 0・`show-brightness` 1・`show-screen-source` 1・`show-camera` 0・`show-url` は空でなく前と同じ文字列（値は写さない）・`show-mute` false・`show-crowd-motion` false・`show-bpm` 120・`show-volume` 1）。`vision-audio.Volume` は 1。その後の diff は 0 件
- 書かなかったもの: `show-screen-source`・`show-url`・`show-crowd-motion` とほかの設定値、Slot の位置

### 撮影（screen-volume）

`resoloop capture content/main.json --frame '$slot:panel' --view front`（`'$slot:panel-portable'` も同じ）と `--camera portable-panel-view` で撮った。カメラは足していない。画像は `artifacts/`（Git の追跡外）で、URL の行に実機の `show-url` の値が写るので、PR や文書に貼らない。

| 画像（`artifacts/screen-volume-...`） | 撮り始めた時刻 | 見えたこと |
|---|---|---|
| `panel-front-default.jpg` | 08:37:34 | 消音の行に「消音 [オフ] 音量 [バー] 100%」が並ぶ。つまみは右の端。文字と操作は重ならず、ほかの 8 項目も欠けずに読める。BPM の行まで Canvas に収まる |
| `panel-portable-front-default.jpg` | 08:37:39 | 同じ並び。帯「つかむ所」と見出し、8 項目も前と同じ位置で読める |
| `panel-front-vol30.jpg`・`panel-portable-front-vol30.jpg` | 08:43:05・08:43:11 | `show-volume` 0.3。2 つのパネルとも、つまみがバーの左から 3 割の所にあり、数字は「30%」。ほかの行は既定の状態と同じ |
| `portable-panel-view-vol30.jpg` | 08:43:19 | 操作卓、`panel`、`panel-portable` が 1 枚に写る。2 つのパネルとも、音量のつまみはバーの左寄りにある（`panel-portable` は小さく写り、数字は読めない）。持ち運び用のパネルは操作卓の画面と `panel` に重ならない |

### 資源（screen-volume）

| 項目 | 値 |
|---|---|
| Slot・Component | Slot 13・Component 33（validate の差。設定値 1・1 と、パネルごとに Slot 6・Component 16） |
| 参照 | 12（validate の差） |
| ProtoFlux | モジュールの Slot の直下（ノードと `Assets: Heap`・`Assets: Templates`）が `Init` 52 → 62、`ScreenDrive` 205 → 214（inspect） |
| mesh・材質・テクスチャ | 増えていない |
| Meshy | 使っていない。消費 0 |

### 決めたこと（screen-volume）

- **音量を消音の行の中に並べた（司令塔の裁定、2026-12-04）:** 上の「音量の項目の置き方（screen-volume）」
- **音量の名前の幅と寄せ方:** 幅 120・中央寄せ（上の同じ節）
- **NaN の音量は 0（司令塔の裁定）:** 想定外の値で大きな音を出さない。`Init` が次に動くと 1.0 に戻る
- **範囲外の値の確かめは、deploy の前に 1.5 を書いて行った（司令塔の裁定）:** ソースが変わった `Init` は deploy で作り直され、`OnStart` が動いた
- **確かめた後は、書く前の値に戻した（司令塔の裁定）:** 書く前は消音が切れていた（利用者の状態）ので、既定値の `show-mute` true には戻していない
- **`show-volume-field` を `show` の子の末尾に置いた（司令塔の裁定）:** 宣言と実機の並びがそろう（実機の `show` の子の最後に `Volume` が作られた）
- **範囲外の値の表示は丸めない（司令塔の裁定）:** 範囲外の値（1.5・−0.2・NaN）が書かれてから `Init` が動くまで、2 つのパネルの数字が「150%」「-20%」「NaN」をそのまま出すことは受け入れた。音の出口は `ScreenDrive` が丸めるので、音には出ない。誤りなら、表示の書式で丸める（#18 で検討する。下の「後の子に持ち越すこと（screen-volume）」）
- **音量は会場で 1 つの同期する値（利用者の確認、2026-12-04）:** `show-volume` は全員に同じ値で、ユーザーごとの音量は作らない（Issue の対象外）。自分の聞こえ方は、Resonite 本体の Multimedia の音量で変える（`vision-audio` の `AudioTypeGroup` は Multimedia）。利用者はこの方針で進めることを選んだ

### 確かめていないこと（screen-volume）

- **バーを実際に動かすこと（利用者の確認）:** ResoniteLink では UIX のスライダーを動かせない。レーザーでバーを動かしたときに、WriteBack で `show-volume` に書き戻ること、2 つのパネルのつまみと数字が一緒に動くこと、動かしている間の値の変わり方は確かめていない
- **音の大きさ:** 音は聞いていない。`vision-audio.Volume` の値を読んだだけで、バーを動かして音の大きさが変わるかは利用者の確認を待つ
- **範囲外の値のときのつまみの位置:** 1.5・−0.2・NaN のときの数字は observe で読んだが、つまみの描かれ方は撮っていない。スライダーが範囲外の値をどう描くかと、その状態で操作したときの値は確かめていない
- **ワールドを開いたときの `Init`:** `OnStart` が 1.5 を 1.0 に戻したのは deploy で作り直したときだけ。開き直したときは試していない（照明の「ProtoFlux」の `Init` の決まりと同じ経路の見込み）
- **映すものが動画以外のときの音量:** 確かめた間の表示は動画（1）だけ。音量の式は映すものを読まないので、ほかの表示でも同じ値になる（`ScreenDrive.pg` を読んだ結論）。`show-screen-source` は書いていない
- **deploy で動画がかけ直されたこと:** 再生位置は読んでいない（`ScreenDrive.pg` と show-screens の節の記録から読んだ結論）
- **2 人以上での見え方と、保存して開き直したとき:** 確かめたのは 1 人（このセッションのホスト）での値と撮影だけ（Issue の対象外）。2 人目が入ったときに、WriteBack で音量が 100% に戻らないかも、読んだだけでは決められない（下の「後の子に持ち越すこと（screen-volume）」）
- **VR での読みやすさ:** 持ち運び用のパネルのバーは実寸 0.268 m で、手に持って操作しやすいかは見ていない
- **この子の対象外:** 会場の音響（距離による音の減り方、`MinDistance`・`MaxDistance`）、ユーザーごとの音量、複数の人が同時にバーを動かしたときの競合、映すものが動画のときだけバーを出すこと、動画の再生・一時停止・シーク

### 後の子に持ち越すこと（screen-volume）

- **`panel-respawn`（#50）:** 持ち運び用のパネルのひな形に、消音の行の音量の項目（`panel-portable-row-volume-label`・`pp-volume` のスライダー・`panel-portable-volume-value`）と `panel-portable-logic-volume` を入れる。key の決まりは `panel-portable-`・`pp-` のまま
- **`finish`（#18）の利用者の確認:** 消音を切った状態でバーを動かし、動画の音の大きさが変わること。2 つのパネルのどちらのバーを動かしても、もう片方のつまみと数字が同じ値に動くこと（2 つのパネルの書き戻し）。バーを両端（0% と 100%）まで動かしたときの音。2 人での同期と、保存して開き直した後の `show-volume` の値と diff
- **`finish`（#18）の入室時の WriteBack:** 2 人目が入る前に、パネルで音量を 100% 以外（例: 30%）にしておき、2 人目が入った後も `show-volume` と 2 つのパネルの数字が変わらないことを確かめる（[同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「設定値を書く経路（show-sync）」の「読むだけでは決められないこと」）。音量のスライダーの `initial` は 1.0 で既定値と同じなので、書き戻りが起きると `show-volume` が 1.0 になり、消音が切れていれば会場の音量が最大になるが、100% のまま 2 人目が入ると値が変わらず、書き戻ったかを見分けられない。show-sync の「利用者に確かめてほしいこと（show-sync）」の手順 1・2 で記録して比べる 8 つの値に `show-volume` を加え、9 つにする
- **`finish`（#18）で検討すること:** 範囲外の値（1.5・−0.2・NaN）が書かれてから `Init` が動くまで、パネルの数字が「150%」「-20%」「NaN」をそのまま出す（上の「決めたこと（screen-volume）」で受け入れた）。これを表示の書式で丸めるかを検討する
- **後の子が `ScreenDrive` を変えるとき:** `vision-audio.Volume` は `ScreenDrive` だけが駆動する。音量の式（消音で 0、ほかは `show-volume` を丸めた値、NaN で 0）を保つ

## 持ち運び用のパネルの出し直し（panel-respawn）

操作卓の演出パネル（`panel`）の見出しの行の右上に、ボタン「持ち運び用パネルを出す」を足した（Issue #50、子キー `panel-respawn`）。持ち運び用の演出パネルが消されていれば新しく 1 枚出し、残っていれば増やさずに最初の位置と回転へ戻す。宣言の `panel-portable` は非アクティブのひな形にし、利用者が持ち運ぶのは、ひな形をモジュールが複製したパネル（宣言の管理の外）にした。処理はホストだけが ProtoFlux のモジュール `PanelRespawn` で行う。Meshy は使っていない（消費 0）。

- **宣言で変えたもの:** `content/megastage/show.json`（`panel` の root の子の末尾に Slot 2 つ（ボタンと `Respawn logic`）とその下）、`content/main.json`（カメラ `panel-respawn-view` を 1 つ）
- **ProtoFlux で変えたもの:** `flux/PanelRespawn.pg`（新しい module `PanelRespawn`）、`flux/resoloop.flux.json`（行 `panel-respawn`）
- **変えていないもの:** `panel-portable` とその下の宣言（key・中身・`managedFields` `["scale"]`）、9 個の設定値、`panel` の 9 項目のつなぎ方・行の高さ・間隔と、`panel` の位置と回転、`flux/` のほかの `.pg` と manifest のほかの行、`limits.expandedNodes`、ほかの宣言のファイル、`scripts/`

### 後の子が使う名前と値（panel-respawn）

| 項目 | 値 |
|---|---|
| ボタンの Slot | `panel-respawn-button`（名前 `Respawn button`）。`panel` の root の子で、`panel-content` の縦のレイアウトの外。RectTransform `panel-respawn-button-rect` は `AnchorMin`・`AnchorMax` (1, 1)、`OffsetMin` (−392, −76)、`OffsetMax` (−32, −28)（Canvas の右上の角からの位置。幅 360・高さ 48） |
| ボタンの中身 | 子に recipe `button`（`$with` の key `respawn-button`、`rect` は `{}` で親いっぱい）。生成される Slot は `uix-button--respawn-button`（名前 `Respawn press`）、Component は `uix-button--respawn-button-rect`・`uix-button--respawn-button-button`。同じ Slot に、面 `panel-respawn-face`（Image、`Tint` (0.16, 0.18, 0.24, 1)、`InteractionTarget` true）と `panel-respawn-shift`（`ButtonValueShift<int>`）を足した。文字は子 `panel-respawn-label`（名前 `Label`）の `panel-respawn-label-text`（「持ち運び用パネルを出す」、`Size` 24、白、中央） |
| 呼び出しの値 | `panel-respawn-request`（`[FrooxEngine]FrooxEngine.ValueField<int>`、既定値 0 を `initialFields` に書いた）。読むときは `$member:panel-respawn-request.Value`。押すたびに 1 増える。Slot `panel-respawn-logic`（名前 `Respawn logic`、`panel` の root の子の末尾） |
| 参照 | `panel-respawn-current`（`ReferenceField<Slot>`、値は宣言しない）。`$member:panel-respawn-current.Reference` が出したパネルを指す。Slot は `panel-respawn-logic` |
| ひな形を非アクティブにする Component | `panel-respawn-template-active`（`ValueField<bool>`、`fields` で false）と `panel-respawn-template-active-copy`（`ValueCopy<bool>`、`Source` はその `Value`、`Target` は `$slot-member:panel-portable.IsActive`、`WriteBack` false）。Slot は `panel-respawn-logic` |
| ひな形 | `panel-portable`（名前 `Panel portable`、key は前のまま）。非アクティブで、見えず、つかめず、操作できない |
| 出したパネル | 名前 `Panel portable spawned`、親は `show`（名前 `Show`）。宣言に無く、key も state も無い。中身はひな形と同じ（Slot 109・Component 324、inspect） |
| 最初の位置と回転 | 世界の (−14.49565, 3.15, −15.69773)、[0.23911762, 0.36964381, −0.09904576, 0.8923991]（[持ち運べる演出パネル（portable-panel）](#持ち運べる演出パネルportable-panel)の「位置と管理の外（portable-panel）」と同じ値。`PanelRespawn.pg` に定数で書いた） |
| モジュール | `flux/PanelRespawn.pg`（module `PanelRespawn`）、manifest の行 `panel-respawn`。`KisarazuMegaStage` の直下に Slot `PanelRespawn` として置かれる（直下の子は 45 → 46） |
| カメラ | `panel-respawn-view`（下の「撮影（panel-respawn）」） |

- 後の子が `show` の子を数えるときは、出したパネルが 1 つ増える（宣言の子は 11 のまま。実機の子は 12）
- 後の子が持ち運び用のパネルの中身を変えるときは、宣言の `panel-portable` を直す。今会場にある出したパネルは変わらないので、消してからボタンで出し直す（読んだ結論）

### 仕組み（panel-respawn）

- **ひな形を非アクティブにする書き方:** 宣言の Slot には active を書く項目が無い（`resoloop schema describe slot` の項目は `name`・`parent`・`position`・`rotation`・`scale`・`key`・`managedFields`・`preserveWorldTransform`・`migrateFrom`・`relocationTransform`・`runtimeRelocatable`）。そこで、`panel` の下の `ValueCopy<bool>` が、false の `ValueField<bool>` を `panel-portable` の `IsActive` へ駆動する形にした（ResoLoop の UIX スキルの recipe の説明が、タブのページの表示を `$slot-member:<key>.IsActive` の駆動で切り替え、駆動する Component を消すページの外に置く形を示している）。駆動する Component をひな形の外（`panel` の下）に置いたのは、ひな形の中に置くと複製にも写り、複製の中の写しが複製の `IsActive` を false に駆動し続けて、出したパネルをアクティブにできないため（読んだ結論。複製は、木の中を指す参照を複製の側へ付け替える。出したパネルの参照のうち、ひな形の中を指すものが 0 件であることは inspect で確かめた）
- このため、反映前の diff は計画の想定（`panel-portable` の更新と `panel` の下の作成）と違い、`panel` の下の作成だけになった。`panel-portable` の宣言は 1 行も変えていない
- **出したパネル:** ひな形の複製で、親は `show`。複製の後に名前を `Panel portable spawned` に変える。hierarchy・find で探すときや、開き直した後に resoloop が path で照合するときに、ひな形（`Show/Panel portable`）と取り違えないため。中の Slot の名前（`Assets`・`Logic`・`Backdrop`・`Grip`・`Content` とその下）はひな形と同じ
- **ひな形の位置は使わない:** 出すたびに、モジュールが最初の位置と回転に置く。実機のひな形は、最初の位置と違う所（(−14.501229, 3.269303, −15.680419)、y 軸まわりの回転だけ。observe の値）にある。前の子の後に誰かがつかんで動かしたものと読んだ。位置と回転は前から管理の外で、見えないので、直していない
- **参照の持ち方:** `panel-respawn-current` の `Reference` に、出したパネルの Slot を持つ。値は `fields` に書かないので、apply は書かない（diff にも出ない）。出したパネルを消すと、observe で `Reference` の値が無い形（null）になった
- **ボタン:** `panel-respawn-shift`（`ButtonValueShift<int>`）が、押すたびに `panel-respawn-request` に `Delta` 1 を足す。`Min` 0・`Max` 2147483647・`WrapAround` false を書いた。範囲を書かないと `Min`・`Max` がどちらも 0 のままで、範囲で丸める作りなら値が 0 から動かないおそれがあるため（`ButtonValueShift` が `WrapAround` false のときに範囲で丸めるかは確かめていない。apply の後の observe で、書いた値になったことだけを確かめた）
- **`component set` で同じ処理を呼べる:** `panel-respawn-request` の `Value` を書けば、ボタンを押したのと同じく、ホストのモジュールが処理する（下の「実機の確かめ（panel-respawn）」）

### ボタンの置き場所（panel-respawn）

- 縦のレイアウトの外（`panel` の root の子）に置いた理由: 中身に行を足す余地が無く（apply は新しい Slot を親の子の末尾に作るので、`panel-content` に足すと BPM の行の下になる）
- 位置（計算値。Canvas の単位）: `panel-content` は Canvas の端から左右 32・上下 24 の内側で、見出しの行は Canvas の上の端から 24〜80。ボタンは高さ 48 で見出しの行の中央にそろえ（上の端から 28〜76）、右の端を `panel-content` の右の端（右の端から 32）にそろえた。見出し「演出パネル」（`Size` 40、左寄せ、5 文字で約 200）の右の端からボタンの左の端までは約 700 空く。照明の見出しの行（上の端から 90〜134）とは 14 離れる
- 文字は `Size` 24。11 文字で約 264 で、ボタンの内側（左右の余白 6 を引いた 348）に収まる（計算値）。撮影で、欠けずに 1 行で読めた
- 面の色は、選ばれていない選択肢と同じ灰色。押したときの見た目の変化は足していない（recipe の `ColorDrivers` は空で、ほかの選択肢と同じ）
- 持ち運び用のパネル（ひな形）の側には足していない

### ProtoFlux（panel-respawn）

manifest の行 `panel-respawn`（`source` `PanelRespawn.pg`、`module` `PanelRespawn`）。module の名前は、照明の「ProtoFlux」の決まりのとおり、`KisarazuMegaStage` の子の Slot の名前と重ねない（最初の deploy の前に、hierarchy で `PanelRespawn` という子が無いことを確かめた）。

| name | source | 入口 | 処理するユーザー | 値の種類 |
|---|---|---|---|---|
| `panel-respawn` | `PanelRespawn.pg`（module `PanelRespawn`） | `FireOnValueChange<int>`（`Value` は `Request`、`OnlyForUser` = `HostUser`） | ホストだけ | 入力 4 つ。`Request` は読むだけ、`Template`・`Show` は Slot の参照、`Current` はホストが書く（同期する参照）。出力・駆動・Store は無い。Slot の複製・名前・アクティブ・位置と回転・親の書き込みは、同期する変更 |

`bindings` は 4（すべて `source`）:

| key | target | Flux の型 |
|---|---|---|
| `Request` | `$member:panel-respawn-request.Value` | `int` |
| `Template` | `$slot:panel-portable` | `Slot element` |
| `Show` | `$slot:show` | `Slot element` |
| `Current` | `$member:panel-respawn-current.Reference` | `Slot mutable`（ResoLoop の例 `SharedInertialMarker.pg` の `User mutable` を `ReferenceField<User>` の `$member:<key>.Reference` につなぐ形と同じ） |

押したときの処理（ホスト。`FireOnValueChange<int>` の `OnChanged` は SyncImpulse で、複製から参照の書き込みまでを 1 つのきっかけの中で順に行う）:

1. `Current` が null か、`IsRemoved` が true なら出し直す: `DuplicateSlot`（`Template` を `OverrideParent` = `Show` へ）→ `SetSlotName`（`Panel portable spawned`）→ `SetSlotActiveSelf`（true）→ `SetGlobalPositionRotation`（最初の位置と回転）→ `Current` に書く
2. そうでなく、`GetActiveUser`（出したパネル）が null でなければ（誰かの手かアバターの下にある）、何もしない
3. そうでなければ呼び戻す: 親が `Show` でなければ `SetParent`（`Show`、`PreserveGlobalPosition` true）してから、`SetGlobalPositionRotation`（最初の位置と回転）。親が `Show` なら位置と回転だけを書く

- 使った node は、`resoloop flux node search`・`describe` で型を確かめた: `DuplicateSlot`（入力 `Template`・`OverrideParent`・`Next`、出力 `Duplicate`）、`SetSlotName`、`SetSlotActiveSelf`、`SetGlobalPositionRotation`（`Instance`・`Position`・`Rotation`）、`SetParent`（`Instance`・`NewParent`・`PreserveGlobalPosition`）、`GetParentSlot`、`GetActiveUser`（Slot から User）、`IsNull<T>`、`IsRemoved`（`IWorldElement`）、`FireOnValueChange<T>`（`OnlyForUser`・`Value`・`OnChanged`）、`HostUser`
- `IsRemoved` は `IWorldElement` を受けるので、`ObjectCast<Slot,IWorldElement>` を通した（Slot をそのまま渡すと `flux check` が型の誤りにした）
- 生成されたつなぎ方は、`flux build` の出力を `flux-sdk parse-record` で JSON にして確かめた: `FireOnValueChange<int>` → `If`（`IsNull<Slot>` or `IsRemoved`）→ 真なら `DuplicateSlot` → `Next` の `Sequence`（`SetSlotName`・`SetSlotActiveSelf`・`SetGlobalPositionRotation`・`ObjectWrite<FrooxEngineContext,Slot>`）。偽なら `If`（`IsNull<User>`）→ 真なら `If`（親が `Show` でない）→ `Sequence`（`SetParent`・`SetGlobalPositionRotation`）か `SetGlobalPositionRotation`。参照の書き込みは代入の書き方（`Current <- ...`）で、context つきの `ObjectWrite` が選ばれた
- 書き込みの成否では分けていない（`Sequence`）。後に続く書き込みは成否に依らないため。参照の書き込みが失敗すると、次の押下でもう 1 枚出る（読んだ結論。失敗は起きていない）
- 連打: 1 回目の処理で `Current` が書かれるので、2 回目からは呼び戻しになり、増えない。ホストの同じフレームに 2 回以上の変化が届いた場合は、変化の通知が 1 回になる見込み（読んだ結論）
- `flux check flux/PanelRespawn.pg --project flux`: 診断 0。`flux validate-manifest`: ok（`panel-respawn` port 4・binding 4、ほかの 6 つは前と同じ）。`flux build`（`--out` で出力を Git の外に書いた）: 32 ノード

### 手に持っている間（panel-respawn）

- 決定（計画のとおり）: 呼び戻さない。判定は「出したパネルにアクティブなユーザーがいる」（`GetActiveUser` が null でない）にした
- 根拠（読んだ結論と実機の hierarchy）: つかんだ物は、手の Grabber の `Holder` の下へ移る。実機で、ユーザーの root の Slot（`UserRoot` を持つ）の下に、`Left Hand/Holder`・`Right Hand/Holder` と、アバターの手の `GrabArea Anchor/Grabber/Holder`（どれも `GrabbableReparentBlock` を持つ）があることを確かめた。Slot のアクティブなユーザーは、親をたどって見つけた `UserRoot` のユーザーなので、つかまれている間は null でなくなる。会場（`Show` やほかの物）の下にあるときは null
- Grabbable の「つかまれている」を読む node（`IsGrabbableGrabbed`、入力は `IGrabbable`）はあるが、出したパネルの Grabbable を取り出す node（Slot から Component を探すもの）が node search で見つからなかった（`Component` で検索して出たのは `DestroyComponent`・`DuplicateComponent`・`GetComponentEnabled`・`GetUserFromComponent`・`SetComponentEnabled` だけ）。出したパネルは宣言に無いので、manifest でもつなげない。このため使っていない
- 親で判定する形（親が `Show` でなければ何もしない）にはしていない。下の「ほかの物の下に入ったとき」（呼び戻す）と区別できるため
- 手に持っていなくても、ユーザーの下にあれば（アバターに付けたなど）何もしない
- 手から離すと、`ReparentOnRelease` true によって元の親（`Show`）へ戻る見込み（portable-panel の節の読み方と同じ。出したパネルの Grabbable は `ReparentOnRelease` true、`_lastParent` は `Show`。inspect）。その後に押せば呼び戻せる
- 実機ではつかめないので、つかんだ状態での判定は確かめていない（下の「利用者に確かめてほしいこと（panel-respawn）」）

### 宣言の管理の外にしたもの（panel-respawn）

- 出したパネル（Slot・Component とも）。state に ID が 1 つも載っていないことを、消す前に確かめた（Slot 109・Component 324 の ID 433 個を state のファイルと照らして 0 件）
- `panel-respawn-current` の `Reference` の値（`fields` に書かない）
- `panel-respawn-request` の値（`initialFields` だけ。apply は作るときだけ 0 を書く）
- ひな形の位置と回転（portable-panel のときから `managedFields` `["scale"]`）

### 消した後の diff に出るもの（panel-respawn）

- 出したパネルを `resoloop slot delete` で消した後の diff は 0 件で、持ち運び用のパネルを作り直す変更は出なかった。出し直した後も 0 件。出した後・呼び戻した後も 0 件（下の「反映の記録（panel-respawn）」）
- diff はひな形を state の ID で照合し、出したパネル（ひな形と同じ Component の並び、違う名前）を照合に使わなかった。`STABLE_COMPONENT_AMBIGUOUS`・`relocate`・`recreate`・想定外の更新は、どの段階でも出なかった
- 開き直した後（セッションが変わった後）は、resoloop が保存した path で照合し直す。出したパネルの path は `Show/Panel portable spawned` で、ひな形の `Show/Panel portable` と重ならない（読んだ結論。開き直しては確かめていない）

### 反映の記録（panel-respawn）

時刻は手元の UTC（2026-12-04）。

| 段階 | 時刻 | 結果 |
|---|---|---|
| 反映前の diff | 09:19:44〜09:19:51 | 作成・更新・名前の変更・削除 0（変更なし 2979） |
| apply の前の diff | 09:25:39〜09:25:47 | 作成 15（Slot 4・Component 11）。更新・名前の変更・削除 0。すべて `Root/KisarazuMegaStage/Show/Panel/` の下（`Respawn button` とその下、`Respawn logic`）。`relocate`・`recreate`・`STABLE_COMPONENT_AMBIGUOUS`・`APPLY_ASSET_MIGRATION_UNVERIFIED` は無く、2 つのパネルの URL の入力欄の TextField は変更なし。誰も持ち運び用のパネルを持っていなかった（`relocate` なし） |
| apply | 09:25:54〜09:27:17 | Slot 4・Component 11 を作った。更新 0 |
| apply の後の diff | 09:27:21〜09:27:28 | 0 件（変更なし 2994） |
| `flux deploy-manifest` | 09:28:02〜09:28:51 | `panel-respawn` が `create`（理由「module has no deploy state」、`moduleSlotIdBefore` は null）。`init`・`lighting`・`screens`・`crowd`・`drones`・`screen-spin` は `no-op`（理由「source and transitive dependency hashes match deploy state」、Slot の ID は前と同じ）。bindings 4 つはすべて解決された |
| deploy の後の diff | 09:29:28〜09:29:37 | 0 件（変更なし 2994） |
| 出した後・呼び戻した後・消した後・出し直した後の diff | 09:30:58〜09:34:33 の 4 回 | どれも 0 件（変更なし 2994） |

- apply の後の inspect: ひな形の `IsActive` は false。`panel-respawn-template-active-copy` の `Target` は `panel-portable` の `IsActive` の field を指す。足した Component はすべて `Enabled` true。`panel-respawn-shift` は `TargetValue` が `panel-respawn-request` の `Value`、`Delta` 1・`Min` 0・`Max` 2147483647・`WrapAround` false・`MaxIsExclusive` false
- deploy の後の inspect: モジュールの入力 4 つの参照先が binding の `targetId` と一致した（`Request` は `panel-respawn-request` の `Value`、`Template` は `panel-portable`、`Show` は `show`、`Current` は `panel-respawn-current` の `Reference`）。`FireOnValueChange<int>` の `OnlyForUser` は `HostUser` の node、`Value` は `Request`、`OnChanged` は最初の `If`
- deploy のとき、`Request` は 0 のままで、出したパネルはできなかった（`FireOnValueChange<int>` は始まったときに発火しなかった）
- `KisarazuMegaStage` の直下は deploy の前 45、後 46（`PanelRespawn` が増えた）。ほかの 6 つのモジュールは作り直されていない
- 映すものは、反映の前（09:20 台）は動画（`show-screen-source` 1）、1 枚目を出す前（09:30:06）はライブ映像（0）だった。利用者の回答は「ライブ映像にさっき変えました。」（切り替えたのがこの 2 つの時刻の間であることは、observe の値から読んだ結論。下の注記）。`ScreenDrive` は `no-op` で、作り直していない

### 実機の確かめ（panel-respawn）

ボタンの代わりに、`resoloop component set` で `panel-respawn-request` の `Value` だけを書いた（Component の ID は observe の出力から取った）。動かしたのは、この子が出したパネルの位置と回転だけ（`resoloop slot set`）。消したのは、この子が出したパネルだけ（`resoloop slot delete`）。

| 段階 | 操作と時刻 | 結果 |
|---|---|---|
| 1. ひな形が見えない | apply・deploy の後の撮影（09:29:40〜09:29:55） | 操作卓の右手前に持ち運び用のパネルが写らない。hierarchy でひな形は非アクティブ |
| 2. 出す | `Value` を 0 → 1（09:30:37） | `show` の下に `Panel portable spawned` が 1 つでき、アクティブ。位置 (−14.49565, 3.15, −15.69773)、回転 (0.23911762, 0.3696438, −0.09904576, 0.8923991)、scale 0.0005（inspect）。`Current` がその Slot を指す。`show` の子は 11 → 12。diff 0 件 |
| 3. 持ち去りの代わり | 出したパネルを (−13.49565, 3.15, −15.69773)・回転 (0, −0.25881907, 0, 0.96592593) へ動かした（09:31:47）。`Value` を 2（09:32:03） | 同じ ID のまま、最初の位置と回転へ戻った（09:32:06 の inspect）。`show` の子は 12 のまま、`Panel portable` という名前の Slot はひな形と出したパネルの 2 つだけ（find）。diff 0 件 |
| 4. 連打の代わり | `Value` を 3・4・5（09:32:53・09:32:55・09:32:57） | 出したパネルは 1 枚のまま（同じ ID、最初の位置）。`show` の子は 12 |
| 5. 消して出し直す | 消す前に、ID が `Current` と同じ、名前 `Panel portable spawned`、親が `show`、state に載っていないことを確かめた。`slot delete`（09:33:29）。`Value` を 6（09:34:04） | 消した後、`Current` は null になり、diff は 0 件。6 を書くと新しい ID の `Panel portable spawned` が 1 つ、最初の位置と回転にでき、`Current` がそれを指した。diff 0 件 |
| 6. 9 項目のつなぎ方 | 最後に出したパネルを inspect（`--depth 10 --members`） | 下の表 |

最後に出したパネルの、設定値を指す参照（inspect）。`panel-portable` と同じつなぎ方で、ひな形の中を指す参照は 0 件。ほかに外を指す参照は、Grabbable の `_lastParent`（`Show`）、文字の Font、材質の shader だけ。

| 設定値 | 参照しているもの |
|---|---|
| `show-preset` | `ValueRadio<int>.TargetValue` 8 |
| `show-brightness` | `ValueCopy<float>.Source`・`ValueTextFormatDriver<float>.Source` |
| `show-screen-source` | `ValueRadio<int>.TargetValue` 4 |
| `show-camera` | `ValueRadio<int>.TargetValue` 5 |
| `show-url` | `ValueCopy<string>.Source` |
| `show-mute` | `ButtonToggle.TargetValue`・`ValueCopy<bool>.Source` |
| `show-crowd-motion` | `ButtonToggle.TargetValue`・`ValueCopy<bool>.Source` |
| `show-bpm` | `ValueCopy<float>.Source`・`ValueTextFormatDriver<float>.Source` |
| `show-volume` | `ValueCopy<float>.Source`・`ValueTextFormatDriver<float>.Source` |

- 最後に出したパネルの Slot は 109 がすべてアクティブで、Component 324 はすべて `Enabled` true。root の Grabbable は `ReparentOnRelease` true・`Scalable` false、BoxCollider（`Static`、(1200, 800, 0)）もある（ひな形と同じ）
- **出しても設定値は変わらなかった:** 9 つの設定値を、1 枚目を出す前（09:30:06）と後（09:30:44）、出し直す直前（09:34:04 まで）と後（09:34:06）に observe で読み、どれも同じだった（`show-preset` 0・`show-brightness` 1・`show-screen-source` 0・`show-camera` 0・`show-url` は空でなく、前と同じ文字列（値は写さず、一致したかどうかだけを比べた）・`show-mute` false・`show-crowd-motion` false・`show-bpm` 120・`show-volume` 1）。確かめた間、設定値はどれも変わっていないので、ひな形に古い表示の値が残っていた場合に書き戻らないかは確かめられていない（下の「確かめていないこと（panel-respawn）」）
- **注記（`show-screen-source`）:** 反映前（09:20 台）の observe では `show-screen-source` は 1（動画）で、1 枚目を出す前（09:30:06）には 0 だった。この子は `show-screen-source` を書いていない（`component set` は `panel-respawn-request` だけ、apply は作成だけで更新 0、deploy は `PanelRespawn` の作成だけ）。利用者の回答は「ライブ映像にさっき変えました。」（切り替えたのがこの間であることは、observe の値と、この子が書いていないことから読んだ結論）
- 最後の状態: 出したパネルが 1 枚（最初の位置と回転）、ひな形は非アクティブ、`panel-respawn-request` は 6。撮影と audit の後（09:42:43〜09:42:52）の diff も 0 件（変更なし 2994）で、9 つの設定値は上の値のまま、`KisarazuMegaStage` の直下は 46
- uix audit（ボタンを足した後）: `resoloop uix audit '$slot:panel' --state .resoloop/state/world-kisarazu-megastage.json --strict --depth 8 --max-slots 256` が成功した。指摘 0（観測した Slot は 111。前の 107 から 4 増えた。`truncated` false。`structuralOnly` true・`verification` partial で、操作は確かめていない）。出したパネルも、ID を渡して同じ設定で audit し、指摘 0（観測した Slot 109）。報告は `artifacts/panel-respawn-panel-audit.json`・`artifacts/panel-respawn-spawned-audit.json`（Git の追跡外）
- validate（`resoloop validate content/main.json`）: ok。Slot 1025 → 1029、Component 1623 → 1634、参照 1467 → 1470、issues 0。`limits.expandedNodes` は変えずに足りた。`--strict`（接続先を渡した）も ok
- `./scripts/verify.sh </dev/null` は終了コード 0

### 撮影（panel-respawn）

`content/main.json` の `cameras` に `panel-respawn-view` を足した。操作卓を操作する人の少し後ろ・右・上から、`panel`（左）と、出したパネルの最初の位置（右手前）を 1 枚に写す。

| カメラ | 位置 | 狙い | fov | 写すもの |
|---|---|---|---|---|
| `panel-respawn-view` | (−15.8745, 3.65, −16.0866) | (−14.5664, 3.15, −15.132) | 60（1280 × 720） | 操作卓、`panel`（ボタンを含む）、出したパネル |

- 位置は操作卓の局所の (0.15, 1.85, −1.6)、狙いは局所の (0.4, 1.35, 0.0) を、[パネルの位置](#パネルの位置)の式で直した計算値。2 つのパネルの四隅を写したときに画面の中に入ること、カメラが操作卓の外接する箱の外（局所の z −1.6、y 1.85）にあることを計算で確かめた。1 回目の撮影で写ったので、値は変えていない

画像は `artifacts/`（Git の追跡外）。URL の行に実機の `show-url` の値が写るので、PR や文書に貼らない。

| 画像（`artifacts/panel-respawn-...`） | 撮り終えた時刻（ファイルの更新時刻） | 見えたこと |
|---|---|---|
| `1-template-hidden-portable-panel-view.jpg`・`1-template-hidden-panel-respawn-view.jpg` | 09:29:47・09:29:55 | 操作卓と `panel` だけが写り、右手前に持ち運び用のパネルは無い。`panel` の見出しの行の右に「持ち運び用パネルを出す」のボタンが読める |
| `2-spawned-portable-panel-view.jpg`・`2-spawned-panel-respawn-view.jpg` | 09:31:22・09:31:30 | 操作卓の右手前に、帯「つかむ所」のある持ち運び用のパネルが 1 枚浮く。操作卓の画面と `panel` に重ならない |
| `2-spawned-front.jpg`（`--frame` に出したパネルの ID、`--view front`） | 09:31:39 | 帯、見出し「演出パネル（持ち運び）」、9 項目（音量を含む）が欠けずに読める。客電・ライブ映像・北が青、明るさ 100%、消音「オフ」、音量 100%、揺れ「オフ」、BPM 120 |
| `3-moved-portable-panel-view.jpg` | 09:32:03 | 動かした後。最初の位置には何も無く、右奥にパネルの背面（暗い面）が写る |
| `3-recalled-portable-panel-view.jpg` | 09:32:31 | 呼び戻した後。最初の位置にパネルが 1 枚だけ写る |
| `6-panel-front.jpg`（`--frame '$slot:panel' --view front`） | 09:35:08 | ボタン「持ち運び用パネルを出す」は見出し「演出パネル」と同じ高さの右の端にあり、見出し・照明の見出し・プリセットの行と重ならずに読める。9 項目は前と同じ位置 |
| `6-spawned-front.jpg` | 09:35:17 | 出し直したパネル。表示は `6-panel-front.jpg` の操作卓のパネルと同じ値（選ばれた選択肢、100%・100%・120、消音・揺れ「オフ」、URL の行） |
| `6-final-portable-panel-view.jpg`・`6-final-panel-respawn-view.jpg` | 09:35:26・09:35:35 | 最後の状態。操作卓の右手前にパネルが 1 枚 |

### 資源（panel-respawn）

| 項目 | 値 |
|---|---|
| 宣言の Slot・Component | Slot 4・Component 11（validate の差。ボタンの Slot 3・Component 7、`Respawn logic` の Slot 1・Component 4） |
| 参照 | 3（validate の差。`panel-respawn-shift.TargetValue`、`panel-respawn-template-active-copy` の `Source`・`Target`） |
| ProtoFlux | ノード 32（`flux build`）。モジュールの Slot の直下は 34（ノードと `Assets: Heap`・`Assets: Templates`。inspect） |
| 実機の持ち運び用のパネル | ひな形（非アクティブ）と出したパネルが Slot 109・Component 324 ずつ。この子の前は 1 つ（アクティブ）だったので、出したパネルの分だけ増えた |
| mesh・材質・テクスチャ | 増えていない |
| Meshy | 使っていない。消費 0 |

### 決めたこと（panel-respawn）

- **ひな形の非アクティブは、`panel` の下の `ValueCopy<bool>` で駆動する:** 宣言に active の項目が無いため（上の「仕組み（panel-respawn）」）。計画で想定した「`panel-portable` の更新」は出ず、作成だけになった
- **ボタンは、`panel-respawn-button`（位置を決める Slot）の子に recipe `button` を置く形にした:** recipe が作る Slot の key は `uix-button--respawn-button` になるので、`panel-respawn-` で始まる Slot をボタンの外枠にした。外枠が右上に固定した RectTransform を持ち、recipe の Slot は外枠いっぱいに広がる
- **`ButtonValueShift<int>` の範囲を書いた:** `Min` 0・`Max` 2147483647・`WrapAround` false（上の「仕組み（panel-respawn）」）
- **出したパネルの名前は `Panel portable spawned`:** ひな形の名前に 1 語足して、hierarchy で並んだときに関係が分かるようにした
- **手に持っている判定は `GetActiveUser`:** Grabbable を読めないため（上の「手に持っている間（panel-respawn）」）
- **処理の順:** 複製 → 名前 → アクティブ → 位置と回転 → 参照の書き込み（計画の順に、名前の変更を足した）
- **カメラ `panel-respawn-view` を足した:** `portable-panel-view` は操作卓の左後ろから写すので、右後ろから操作する人に近い向きで写すカメラを足した

### 確かめていないこと（panel-respawn）

- **ボタンを実際に押すこと:** ResoniteLink では UIX のボタンを押せない。`ButtonValueShift<int>` が押すたびに `panel-respawn-request` を 1 増やすか（範囲の丸めを含む）は確かめていない。確かめたのは、`Value` を書いたときにモジュールが処理することだけ
- **手に持っている間に押したとき:** ResoniteLink ではつかめない。つかんだパネルの `GetActiveUser` が null でなくなること、呼び戻さないことは、hierarchy と読んだ結論だけ
- **ほかの物の下に入ったとき（親が `Show` でないとき）の呼び戻し:** `slot set` では親を変えられないので、`SetParent` の経路は試していない（生成されたつなぎ方を読んだだけ）
- **同じフレームの連打:** `component set` は 1 回に約 2 秒かかるので、確かめた連打は約 2 秒おきの 3 回。同じフレームに届いた変化の扱いは読んだ結論
- **ひな形に古い値が残っていたときの書き戻り:** 確かめた間、設定値はどれも変わらなかったので、ひな形（非アクティブ）の表示が設定値の変化に追いつかないとき、複製の `ValueCopy`（WriteBack）が古い値を設定値へ書き戻すかは確かめていない。複製の直後に `ValueCopy` が `Source` から `Target` へ写し直すので、書き戻らない見込み（読んだ結論）
- **ホスト以外が押したとき・2 人以上:** 1 人（このセッションのホスト）だけで確かめた。ほかのユーザーが押したときに、同期した `panel-respawn-request` の変化でホストが処理すること、出したパネルが全員に見えることは確かめていない。ホストが抜けた後に新しいホストで処理されるかも確かめていない
- **保存して開き直した後:** `panel-respawn-current` が出したパネルを指し続けるか、`FireOnValueChange<int>` が開いたときに発火するか（`Request` が 0 でないと発火する見込み。発火しても、出したパネルが残っていれば呼び戻すだけで、増えない。読んだ結論）、diff 0 件か
- **出したパネルをつかむ・操作すること:** 中身はひな形と同じ（inspect で数とつなぎ方を確かめた）だが、つかむ・離す・レーザーでの操作は portable-panel の節と同じく確かめていない
- **ひな形を Resonite の標準の操作で消したとき:** ひな形は宣言の Slot なので、消すと diff に作り直しが出る（読んだ結論）。消すと、モジュールの入力 `Template` は消えた Slot を指したままになる。入力は deploy のときの ID に解決されているので、apply で作り直しても新しい Slot には付け替わらず、出したパネルが無いときに押しても新しいパネルが出ない見込み（読んだ結論。手順は下の「後の子に持ち越すこと（panel-respawn）」）。この子の対象は出したパネルを消した後だけ
- **利用者が自分で複製したとき:** 出したパネルを Resonite の標準の操作で複製すると、2 枚になる（モジュールは参照の 1 枚だけを扱う。読んだ結論）。出したパネルを消した後に、元に戻す操作（undo）で戻したときも、2 枚になる見込み（消すと `panel-respawn-current` が空になる（実機の observe）ので、戻したパネルを参照が指し直さなければ、次に押すと新しい 1 枚が出る。読んだ結論）。Issue の対象はボタンの押し方だけ

### 利用者に確かめてほしいこと（panel-respawn）

1. 操作卓のパネルのボタン「持ち運び用パネルを出す」をレーザーで押して、持ち運び用のパネルが操作卓の右手前に 1 枚だけあること（今は出したパネルが 1 枚ある。押すと最初の位置に戻る）
2. ボタンを続けて速く押しても 1 枚のままであること
3. 持ち運び用のパネルを Resonite の標準の操作で消した直後に押して、新しい 1 枚が右手前に出ること
4. パネルをつかんで遠くへ持っていき、離した後に押して、右手前に戻ること
5. パネルを手に持ったまま、もう片方の手でボタンを押して、手からパネルが取り上げられないこと（離した後に押すと戻ること）
6. 消音を切った状態で、操作卓のパネルで音量などを変えた後にパネルを消して出し直し、設定値が変わらないこと（ひな形の古い値の書き戻りが無いこと）
7. 出したパネルで 1〜2 項目（例: プリセットと明るさ）を操作して、会場と操作卓のパネルの表示が同じように変わること
8. 保存して開き直した後に押すこと（#18 で扱う）（変わったこと: `finish` の利用者の確認 2 で、開き直した後もパネルが 1 枚のままで、ボタンで呼び戻せることを確かめた。[仕上げの確認（finish）](#仕上げの確認finish)）

### 後の子に持ち越すこと（panel-respawn）

- **`finish`（#18）:** 2 人での確かめ（ホスト以外が押したとき、2 人が同時に押したとき、出したパネルが全員に同じ位置に見えること）。保存して開き直した後の確かめ（`panel-respawn-current` が残るか、開いたときに呼び戻されるか、2 枚にならないか、diff 0 件か）（変わったこと: `finish` の開き直しの後、`panel-respawn-current` は出したパネルを指し、出したパネルは 1 つだけだった（司令塔の inspect）。ボタンで呼び戻せた（利用者の確認 2）。出したパネルは最初の位置にあり、開いたときに呼び戻されたかは分からない。diff は URL の入力欄の作成 2 件だけで、戻した後に 0 件。[仕上げの確認（finish）](#仕上げの確認finish)の「開き直した後に読んだこと（finish）」）。ホストが抜けた後の処理。上の「利用者に確かめてほしいこと（panel-respawn）」の結果。パネルが 2 つ（ひな形と出したパネル）になった分の負荷
  - 開き直した後の位置と URL の入力欄（`__text`）は、ひな形ではなく出したパネル（`Show/Panel portable spawned`）で確かめる（[同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「開き直した後にエージェントが行うこと（show-sync）」の注記）（変わったこと: 2026-12-04 の開き直しでは、出したパネルの `__text` も空だった。出し直さずに、利用者の許可を得て司令塔が `component set` で戻した。[仕上げの確認（finish）](#仕上げの確認finish)の「開き直した後に読んだこと（finish）」）
  - 開き直しや deploy し直しで `FireOnValueChange<int>` が発火して、置いた所から呼び戻されることが問題になったときの対策の案: 同期する `panel-respawn-handled`（`ValueField<int>`）を足し、ホストは `Request` が `Handled` と違うときだけ処理して、最後に `Handled` を `Request` にする（開き直し・deploy し直しでは何もしなくなり、同じフレームの複数の変化も通知の回数に左右されなくなる。読んだ結論。この子では入れていない）
- **持ち運び用のパネルの中身を変える子:** 宣言の `panel-portable`（ひな形）を直す。会場にある出したパネルは変わらないので、反映の後に出したパネルを消してボタンで出し直す。撮影と `uix audit` は、ひな形が非アクティブで写らないので、出し直した後の `Panel portable spawned` の ID を渡して行う（この子でもそうした）。`panel-respawn-template-active`・`panel-respawn-template-active-copy` は消さない。消えたときは diff に作成が出るので、apply で作り直せば駆動が戻る。外れている間のひな形の `IsActive` は、ユーザーごとに false と true が食い違うことがある（駆動した値は各ユーザーの手元で計算され、同期されないため。読んだ結論）
- **`panel-portable` か `panel-respawn-` で始まる key の Slot・Component を作る・作り直す apply をしたとき:** `PanelRespawn` の入力 4 つは deploy のときの ID に解決されたまま（上の「反映の記録（panel-respawn）」の inspect）で、apply で作り直された物には付け替わらない見込み（読んだ結論）。ひな形だけが作り直されると、出したパネルが無いときに押しても新しいパネルが出ない。`panel-respawn-current` が作り直されると参照が空に戻り、残っている出したパネルを見失って、次に押すと 2 枚目が出る（どちらも読んだ結論。diff には作成か `recreate` が出るので、apply の前に気付ける）。apply の後に、モジュールの入力の参照先が binding の `targetId` と合うかを inspect で確かめ、合わなければ deploy し直す（`deploy-manifest` は source と依存の hash が同じなら `no-op` にするので、参照先の ID が変わっただけで deploy し直されるかは確かめていない。`no-op` のまま合わなければ止まって報告する）。`panel-respawn-current` が作り直されたときは、残っている `Panel portable spawned` を、名前・親が `show`・state に載っていないことで確かめてから消し、押して 1 枚にする
- **diff・apply をするとき:** ひな形は誰もつかめないので、ひな形の `relocate` は出ない見込み。出したパネルは宣言の外なので、つかんでいても diff に出ない（読んだ結論）

## 資源の合計（finish）

会場全体の資源を、宣言のファイルと、その中で各子が置いたまとまり（モジュール）ごとに集め、会場全体の合計を出した（Issue #18、子キー `finish`）。前の節の「資源」などに書いた値と、2026-12-04 に実機（`KisarazuMegaStage` の直下の子 46 個、ProtoFlux のモジュール 7 つ）から読んだ値を使った。実機には書き込んでいない。この節は資源の数の記録で、フレーム時間や人数による負荷は測っていない（下の「確かめていないこと（finish）」）。

### 数え方（finish）

- **モジュールの分け方:** `content/main.json` が include する 7 つの宣言のファイル（`stage.json`・`venue.json`・`rig.json`・`props.json`・`screens.json`・`show.json`・`band.json`）ごとに分け、その中を、各子が置いたまとまり（bundle、手続きの mesh、ライト）で分けた。bundle の材質とテクスチャの provider（`<名>-providers`。`KisarazuMegaStage` の直下にある）は、その bundle を置いたモジュールに数えた。2 つのファイルが置く `stage-monitor-v1`（`props.json` に 2 台、`band.json` に 3 台）は、三角形・頂点を置いた所ごとに、テクスチャ・材質を `props.json` に数えた。ProtoFlux のモジュールは別の表にした
- **値の出所:** 文書の値（前の節に書いてある値）・実機で数えた値（2026-12-04 に `resoloop hierarchy --include-components` で読んだ Component の数）・計算値（この節で計算した値）の 3 つ。下の表の「出所」の列に、三角形・頂点・推定メモリの出所を書く。描く単位・材質・テクスチャの枚数・ライト・カメラは、どの行も実機で数えた値
- **三角形・頂点:** bundle の `report.json` の `triangles`・`vertices` に、実機で数えた置いた数を掛けた。前の節に合計があるものは、その値と同じになった。手続きの mesh（`BoxMesh`・`ConeMesh`・`CylinderMesh`）は Resonite が作るので、形から三角形だけを見積もった（計算値。箱は 12、光の筋の円錐は側面 24 × 2 = 48、縁は [スクリーンの縁の虹色のリング（screens-rim）](#スクリーンの縁の虹色のリングscreens-rim)の 752 × 5）。その頂点は数えていない（表では「—」）
- **描く単位:** `MeshRenderer` の数。1 つの `MeshRenderer` が複数の材質で描くもの（下段スタンドは 4 つで材質 3 つ。`report.json` の `drawSections` は 12）は、描く回数がこれより多い
- **材質:** 材質の Component の数（`PBS_Metallic`・`UnlitMaterial`・`UI_UnlitMaterial`・`Projection360Material`。表では PBS・Unlit・UI_Unlit・Projection360）。同じ材質を共有するものは 1 つと数える
- **テクスチャの推定メモリ:** 1 枚を、幅 × 高さ × 4 バイト × 4/3（RGBA8 とミップ）で見積もった（前の節と同じ式）。bundle の画像は `report.json` の `rgba8MipBytesEstimate`、宣言の画像は PNG の画素数から計算した。1 MiB は 1,048,576 バイト。同じ bundle を何回置いても 1 組と数える。Resonite は取り込むときに形式を変える（webp と圧縮）ので、実機のメモリは測っていない。表の MiB は、行ごとのバイト数の合計から丸めた値なので、丸めた行の値を足すと 0.1 MiB ずれることがある（`venue.json` の 6 行の和は 217.8 で、合計の行は 217.7。床と段の質感の画像を持つ 4 行（`stage.json`・アリーナの床・下段スタンド・スロープ）の和は 117.4 で、surfaces の 10 枚の値は 117.3）
- **ライト・カメラ:** ワールドの中の `FrooxEngine.Light`・`FrooxEngine.Camera`。`content/main.json` の `cameras`（撮影の向きの記録）はワールドに何も作らないので数えない
- **ProtoFlux:** `resoloop flux build`（`--out` で出力を Git の外に書いた）が出す「Packing N ProtoFlux nodes」の N。実機のモジュールの Slot の直下には、ノードのほかに `Assets: Heap`・`Assets: Templates` があるので、inspect で数えた直下の数は N より 2 つ多い（[動画の音量のバー（screen-volume）](#動画の音量のバーscreen-volume)の「資源（screen-volume）」の `Init` 62・`ScreenDrive` 214 と、下の表の 60・212 の違い）

### モジュールごとの資源（finish）

| 宣言 | モジュール | 中身（置いた数） | 三角形 | 頂点 | 描く単位 | 材質 | テクスチャ | 推定メモリ | 出所 |
|---|---|---|---|---|---|---|---|---|---|
| `stage.json` | ステージの床と台 | `stage-surfaces-v1` × 1 | 640 | 1,331 | 3 | PBS 2 | 4 | 53.3 MiB | 三角形・頂点は文書の値（[床と段の質感（surfaces）](#床と段の質感surfaces)）。メモリは計算値（surfaces の 10 枚 117.3 MiB のうち、2048 × 2048 が 2 枚と 1024 × 1024 が 2 枚） |
| `venue.json` | アリーナの床 | `arena-ground`（`BoxMesh`）× 1 | 12 | — | 1 | PBS 1 | 2 | 42.7 MiB | 計算値（画像は 2048 × 2048 が 2 枚） |
| `venue.json` | 観客とペンライト | `arena-crowd-v2` × 1 | 76,984 | 153,968 | 32 | Unlit 5 | 2 | 43.0 MiB | 文書の値（[アリーナの観客とロープ（round-arena）](#アリーナの観客とロープround-arena)、[近景の観客と下段スタンド](#近景の観客と下段スタンド)） |
| `venue.json` | 下段スタンド | `lower-tiers-v2` × 1 | 55,880 | 99,168 | 4 | PBS 3 | 2 | 10.7 MiB | 三角形・頂点は文書の値（surfaces）。メモリは計算値（1024 × 1024 が 2 枚） |
| `venue.json` | ロープと支柱 | `rope-barrier-v1` × 1 | 33,744 | 30,994 | 2 | PBS 2 | 0 | 0 | 文書の値（round-arena） |
| `venue.json` | スロープ | `stage-ramp-deck`（`BoxMesh`）× 1 | 12 | — | 1 | PBS 1 | 2 | 10.7 MiB | 計算値（画像は 1024 × 1024 が 2 枚） |
| `venue.json` | パノラマ・看板・夜空 | `panorama-v1` × 1 と夜空 | 1,632 | 1,648 | 8 | Unlit 6・Projection360 1 | 7 | 110.7 MiB | 文書の値（[遠景のパノラマ・看板・夜空](#遠景のパノラマ看板夜空)） |
| `rig.json` | トラス | `truss-v2` × 1 | 32,160 | 31,748 | 1 | PBS 1 | 0 | 0 | 文書の値（[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)） |
| `rig.json` | ムービングライト | `movinghead-v2` × 32 | 664,032 | 1,068,032 | 96 | PBS 1 | 3 | 16.0 MiB | 文書の値（[ムービングライトの部品（movinghead-v2）](#ムービングライトの部品movinghead-v2)） |
| `rig.json` | 光の筋 | `beam-mesh`（`ConeMesh`）× 32 | 1,536 | — | 32 | Unlit 8 | 0 | 0 | 計算値 |
| `props.json` | 機材 | 中継カメラ 4・CO2 8・火炎 8・フォグマシン 4・ホログラム投影機 1・マイクスタンド 1・操作卓 1・火花 8・ステージモニター 2（9 種 37 台） | 261,331 | 476,066 | 37 | PBS 9 | 27 | 192.0 MiB | 計算値（`report.json` × 台数。メモリは操作卓の 64.0 MiB と、ほかの 8 種の 16.0 MiB ずつ。1 種ごとの値は [ステージの機材（Meshy、`<id>-v1`）](#ステージの機材meshyid-v1)の文書の値と同じ） |
| `props.json` | スピーカー | `line-array-large-v1` × 8・`subwoofer-large-v1` × 24 | 222,624 | 326,288 | 32 | PBS 2 | 6 | 32.0 MiB | 三角形・頂点は文書の値（[スピーカー（speakers）](#スピーカーspeakers)）。メモリは計算値 |
| `props.json` | 警備ドローン | `security-drone-v1` × 16 | 237,072 | 328,496 | 16 | PBS 1 | 3 | 16.0 MiB | 三角形・頂点は文書の値（[警備ドローン（drones）](#警備ドローンdrones)）。メモリは計算値 |
| `screens.json` | スクリーンの枠と画像の面 | `vision-frame-v2` × 1 | 8,928 | 12,006 | 2 | PBS 1 | 0 | 0 | 文書の値（[円形のスクリーン（round-screens）](#円形のスクリーンround-screens)） |
| `screens.json` | 映すもの | 材質 `vision-material`、ライブ映像のカメラ 5 台 | — | — | 0 | Unlit 1 | 1（ほかに RenderTexture・動画・模様が 1 つずつ） | 7.9 MiB（RenderTexture）と、表示に選んだ画像・動画 | RenderTexture は計算値（1920 × 1080 × 4 バイト。ミップと深度は含めない）。画像・動画は URL によるので未確認 |
| `screens.json` | 縁のリング | `CylinderMesh` 4・`ConeMesh` 1 | 3,760 | — | 5 | Unlit 1 | 1 | 0.08 MiB | 三角形は文書の値（screens-rim の計算値）。メモリは計算値（1024 × 16） |
| `show.json` | 演出パネル | 操作卓のパネル・持ち運び用のひな形（非アクティブ）・出したパネル | 未確認 | 未確認 | 0 | UI_Unlit 6 | 0 | 0 | UIX の Canvas が作る mesh は数えていない。Slot はそれぞれ 111・109・109（その Slot を含む。実機で数えた値） |
| `band.json` | バンド | 13 種 33 個（ステージモニター 3 を含む） | 111,766 | 142,460 | 33 | PBS 11 | 27 | 144.0 MiB | 文書の値（[バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)） |

ライトとカメラ（実機で数えた値）:

| 宣言 | ライト | カメラ |
|---|---|---|
| `rig.json` | 14（ステージの床を照らす 6・全体照明 6・マイクスポット 2） | 0 |
| `screens.json` | 0 | 5（ライブ映像の `cam-north`・`cam-east`・`cam-south`・`cam-west`・`cam-top`。描くのは、ライブ映像のときに選んだ 1 台だけ（[スクリーンの演出（show-screens）](#スクリーンの演出show-screens)の文書の値）） |
| ほかの 5 つ | 0 | 0 |

ProtoFlux のモジュール（`flux build` で数えた値。どれも前の節の文書の値と同じ）:

| モジュール | ノード |
|---|---|
| `Init` | 60 |
| `Lighting` | 823 |
| `ScreenDrive` | 212 |
| `Crowd` | 282 |
| `Drones` | 1,073 |
| `ScreenSpin` | 30 |
| `PanelRespawn` | 32 |
| 合計 | 2,512 |

### 会場全体の合計（finish）

| 宣言 | 三角形 | 頂点 | 描く単位 | 材質 | テクスチャ | 推定メモリ | ライト | カメラ |
|---|---|---|---|---|---|---|---|---|
| `stage.json` | 640 | 1,331 | 3 | 2 | 4 | 53.3 MiB | 0 | 0 |
| `venue.json` | 168,264 | 285,778 | 48 | 19 | 15 | 217.7 MiB | 0 | 0 |
| `rig.json` | 697,728 | 1,099,780 | 129 | 10 | 3 | 16.0 MiB | 14 | 0 |
| `props.json` | 721,027 | 1,130,850 | 85 | 12 | 36 | 240.0 MiB | 0 | 0 |
| `screens.json` | 12,688 | 12,006 | 7 | 3 | 2 | 0.08 MiB と RenderTexture 7.9 MiB | 0 | 5 |
| `show.json` | 未確認 | 未確認 | 0 | 6 | 0 | 0 | 0 | 0 |
| `band.json` | 111,766 | 142,460 | 33 | 11 | 27 | 144.0 MiB | 0 | 0 |
| 会場全体（三角形・頂点は演出パネルを除く） | 1,712,113 | 2,672,205 | 305 | 63 | 87 | 671.1 MiB と RenderTexture 7.9 MiB | 14 | 5 |

- **三角形:** 1,712,113（計算値。`show.json` の演出パネルの UIX の mesh（未確認）を含まないので、演出パネルの分を除いた値）。文書の値の合計 1,449,222 と、この節で計算した 262,891（機材 261,331・光の筋 1,536・箱 2 つ 24）。多いのは、ムービングライト（約 38.8%）・機材（約 15.3%）・警備ドローン（約 13.8%）・スピーカー（約 13.0%）（どれも計算値）
- **頂点:** 2,672,205（計算値。手続きの mesh と UIX のパネルを含まない）
- **描く単位・材質・テクスチャ:** `MeshRenderer` 305、材質 63（PBS 35・Unlit 21・UI_Unlit 6・Projection360 1）、`StaticTexture2D` 87。ほかに `RenderTextureProvider`・`VideoTextureProvider`・`NoiseTexture` が 1 つずつ（どれも実機で数えた値）
- **テクスチャの推定メモリ:** 671.1 MiB（703,681,933 バイト。計算値）。内訳は、Meshy の bundle 22 種 66 枚で 400.0 MiB（約 59.6%）、床と段の質感 10 枚で 117.3 MiB、観客とペンライト 2 枚で 43.0 MiB、パノラマ・看板・夜空 7 枚で 110.7 MiB、縁 1 枚で 0.08 MiB。画像ごとの値は、前の節の文書の値と同じ。この内訳は 86 枚で、`StaticTexture2D` 87 の残りの 1 つは、画像を映すときの `vision-image`（`screens.json` の「映すもの」の行。`URL` は初めは空で、表示に選んだ画像を読み込む）。そのメモリは選んだ画像によるので、671.1 MiB に入れていない（未確認）。ほかに、ライブ映像の RenderTexture が 7.9 MiB（計算値）と、表示に選んだ画像・動画（未確認）
- **ライト・カメラ:** ライト 14、カメラ 5（描くのは 1 台）
- **ProtoFlux:** 7 つのモジュールで 2,512 ノード

### 変わった値（finish）

前の節の資源の値のうち、後の子が変えたもの。上の表は今の値を使った。

- **ライト:** [照明の演出（show-lighting）](#照明の演出show-lighting)の 6 灯に、[全体照明とマイクスポット（lighting-presets）](#全体照明とマイクスポットlighting-presets)で全体照明 6 灯とマイクスポット 2 灯を足し、14 灯になった
- **スピーカー:** props-rig で置いた `line-array-v1`・`subwoofer-v1` を、speakers で `line-array-large-v1` 8 台・`subwoofer-large-v1` 24 台に替えた（三角形 +98,104。speakers の節の値）
- **警備ドローン:** drones で、props-rig の 4 台（三角形 59,268）を消して 16 台にした（三角形 +177,804。drones の節の値）
- **bundle の作り直し:** `movinghead-v1` → `movinghead-v2`、`arena-crowd-v1` → `arena-crowd-v2`（round-arena）、`lower-tiers-v1` → `lower-tiers-v2`（surfaces）。トラスとビジョンの枠は、props-rig の後に `truss-v2`・`vision-frame-v2` になった（round-rig・round-screens）
- **演出パネル:** show-panel の 1 枚に、portable-panel で持ち運べるパネルを足し（Slot +103・Component +306）、panel-respawn で持ち運び用のパネルが、ひな形（非アクティブ）と出したパネルの 2 つになった。いま会場にあるパネルの Slot は 3 つ合わせて 329（実機で数えた値）
- **ProtoFlux:** `Lighting` 755 → 823（lighting-presets）、`ScreenDrive` 197 → 203（lighting-presets）→ 212（screen-volume）、`Init` 50 → 60（screen-volume）、`ScreenSpin` 14 → 30（screens-rim）。`PanelRespawn` 32 は panel-respawn で足した
- **前の節の合計:** [トラス・ビジョンの枠と機材の配置（props-rig）](#トラスビジョンの枠と機材の配置props-rig)の「三角形 約 115 万・テクスチャ約 256 MiB（この節の物だけ）」と、[遠景のパノラマ・看板・夜空](#遠景のパノラマ看板夜空)の「会場のテクスチャの合計 約 153.7 MiB」は、その時点の、その節の物だけの値。会場全体の今の値は上の表

### 確かめていないこと（finish）

- **実機のメモリ:** GPU に載ったテクスチャ・mesh の大きさは測っていない。取り込みの後の形式（webp と圧縮）による違いも見ていない。mesh のメモリは数えていない
- **同じ asset が 1 つにまとまるか:** 同じ bundle の `StaticMesh` は、置いた数だけ Component がある（実機で数えた 266）。asset が 1 つだけ読み込まれるかは確かめていない。`chorus-mic-stand-v1` と `mic-stand-v1` が同じ画像を別の asset として持つことも同じ（backband の節）
- **手続きの mesh と UIX のパネル:** Resonite が作る `BoxMesh`・`ConeMesh`・`CylinderMesh` の頂点と三角形、演出パネルの Canvas が作る mesh は、実機で読んでいない。非アクティブのひな形のパネルは描かれない見込み（読んだ結論）
- **映すもの:** 表示に選んだ画像・動画のメモリ（URL による）、RenderTexture の形式と深度のバッファ
- **実行時の負荷:** フレーム時間、毎フレームの ProtoFlux の評価、ライト 14 灯と加算のペンライトの描画、10 人が入ったときの負荷。ResoLoop では読めないので、利用者のふだんの VR の環境での確認で見る（変わったこと: 利用者の確認 1 で、プリセット「虹色の追いかけ」と観客の揺れを動かした状態の重さは問題なしとの答え。フレーム時間は測っていない。10 人が同時に入った状態は確かめていない。[仕上げの確認（finish）](#仕上げの確認finish)）

## アリーナの外の床（finish）

歩いてアリーナの床（`arena-ground`、140 m 四方）の外へ出ても落ち続けないように、見た目の無い衝突判定だけの床を足した（Issue #18、子キー `finish`）。Issue #18 のコメント（2026-12-03）の利用者の受け入れの確認「歩行は、見えない壁が無い前提で確かめる（落ちても落ち続けず、ステージへ戻れる）」のため。[円形のステージ（round-stage）](#円形のステージround-stage)の「落ちたときの扱い」の「アリーナの床の外（直していない）」と、round-stage・round-arena が「直す子が決まっていない」とした持ち越しを、この節で直した。`arena-ground` の宣言と見た目は変えていない。Meshy・ProtoFlux は使っていない（消費 0、deploy なし）。

### 宣言（外の床）

`content/megastage/venue.json` の `arena-crowd`（名前 `Arena crowd`）の子に、`arena-ground` の次に 1 つ足した。

| 項目 | 値 |
|---|---|
| Slot | key `arena-outer-floor`、名前 `Outer floor (collider only)`、位置 (0, −0.1, 0)、回転なし |
| Component | key `arena-outer-floor-collider`。`FrooxEngine.BoxCollider` で、`Size` [1400, 0.2, 1400]、`CharacterCollider` true。`Type`・`Offset` は書いていない（既定の `Static`・(0, 0, 0)） |
| 上下の範囲 | y −0.2〜0。上面 y = 0 は `arena-ground` の上面と同じ |
| 水平の範囲 | x・z = −700〜+700 |
| 見た目 | mesh も `MeshRenderer` も無い |

- 実機では、`Arena crowd` の子の並びの最後（`Crowd drives` の後）にできた（hierarchy）。宣言の並び（`arena-ground` の次）と違うが、apply の後の diff は 0 件で、並びの違いは diff に出なかった
- （読んだ結論）apply は新しい Slot を親の子の並びの最後に作り、diff は子の並びを比べない。上の 2 つの観測からそう読んだ

### 大きさの決め方（外の床）

宣言を読んで決めた（読んだ結論）。

- **衝突判定のある物:** 歩いて乗れる衝突判定は、ステージの床と台（半径 25 m）、`arena-ground`（140 m 四方）、スロープ、ドラムライザーとその段だけ（`content/` の宣言と bundle の断片を読んだ）。下段スタンド（前の壁 r 70 m・高さ 2.4 m、背の壁 r 113.2 m・高さ 22.4 m）、看板（r 113.8 m）、上段スタンドと屋根の縁のパノラマの層（r 114.5 m）、外景のパノラマの層（r 600 m・高さ 0〜471.24 m）、観客、ロープと支柱には衝突判定が無く、どれも歩いて通り抜けられる
- **背の壁で止めない理由:** [円形のステージ（round-stage）](#円形のステージround-stage)の「後の子に持ち越すこと（round-stage）」の候補は、下段スタンドの背の壁（中心から 113.2 m）までを覆う大きさだった。背の壁にも、その外のパノラマの層にも衝突判定が無いので、そこで床を終えると、背の壁を通り抜けた所で落ちる
- **決めた大きさ:** 宣言の物でいちばん外にあるのは、外景のパノラマの層（r 600 m）。その内側をすべて受け止めるように、層の外へ 100 m 出した 1,400 m 四方にした。北・東・南・西の向きでは層の外へ 100 m、斜めの向きでは約 390 m まで床がある（計算値）
- **受け止めない所:** 外景の層の外は、会場の絵（パノラマ）の外で、層の裏側と夜空だけが見える。床の端は、ステージの縁から 675 m 以上先にある。その外は受け止めない（落ち続ける）。飛行・ノークリップでステージの外へ出ることと同じく、受け入れの確認の対象の外とした
- **前の床との比べ:** ワールドのテンプレートの床（`Root/Ground`。消した）も、1000 × 0 × 1000 m の `BoxCollider` だった（[world-setup.md の「消した Slot」](world-setup.md#消した-slot)）
- **高さ:** 上面 y = 0 は `arena-ground` の上面（中心 y −0.1、厚さ 0.2 m）と同じ。140 m 四方の内側では 2 つの衝突判定が重なるが、上面の高さが同じなので、歩き心地は変わらない見込み。ステージの台（y 0〜1.5）とは、`arena-ground` と同じく y = 0 で接するだけ。スロープの下端は前から `arena-ground` の下に埋めてあり、その関係も変わらない。サブウーファー・ロープの支柱・観客は y = 0 の上に置いてある
- **下段スタンドの所:** 段・通路の階段に衝突判定は無いので、下段スタンドの所では、段の見た目の中の y = 0 を歩く。140 m 四方の角（斜めの向きで中心から約 99 m）までは前から同じだった。段の上を歩けるようにはしていない
- **ほかの物への影響:** 衝突判定だけなので、見た目と撮影は変わらない。`IgnoreRaycasts` は既定の false なので、140 m 四方の外の地面（y = 0）にもレーザーが当たるようになる。つかめる物（マイクスタンド・持ち運び用のパネル）と、空を飛ぶ物（ドローン）には、関係しない見込み

### 反映の記録（外の床）

ワークスペースの main worktree から `studio_worktree.py run` で行った（`--prune` なし）。時刻は手元の UTC（2026-12-04）で、各コマンドが終わった時刻。

| 段階 | 時刻 | 結果 |
|---|---|---|
| 反映前の diff（宣言を変える前） | 12:01:10 | 作成・更新・名前の変更・削除 0（変更なし 2994） |
| apply の前の diff | 12:01:32 | 作成 2（Slot `Outer floor (collider only)` と Component `arena-outer-floor-collider`。どちらも `Root/KisarazuMegaStage/Venue/Arena crowd/` の下）。更新・名前の変更・削除 0、変更なし 2994。`relocate`・`recreate`・`STABLE_COMPONENT_AMBIGUOUS`・`APPLY_ASSET_MIGRATION_UNVERIFIED` は無く、2 つのパネルの URL の入力欄の TextField は変更なし |
| apply | 12:03:00 | Slot 1・Component 1 を作った。更新 0。asset は取り込まず、169 を前のまま使った |
| apply の後の diff | 12:03:09 | 0 件（変更なし 2996） |

- inspect（apply の後）: Slot は `Arena crowd` の子で、位置 (0, −0.1, 0)・回転 (0, 0, 0, 1)・scale (1, 1, 1)・`IsActive` true。Component は `BoxCollider` の 1 つだけで、`Enabled` true、`Size` (1400, 0.2, 1400)、`CharacterCollider` true、`Type` `Static`、`Offset` (0, 0, 0)、`IgnoreRaycasts` false
- 親の `Arena crowd`・`Venue`・`KisarazuMegaStage` は、どれも位置 (0, 0, 0)・回転なし・scale 1（inspect）。床の上面は世界の y = 0（計算値）
- 撮影はしていない（衝突判定は写らない）

### 確かめていないこと（外の床）

- **歩いたとき:** エージェントは歩けないので、140 m 四方の外・下段スタンドの背の壁の外・パノラマの層の外で止まること、そこからステージへ戻れることは、実機で試していない（下の「利用者に確かめてほしいこと（外の床）」）（変わったこと: 利用者が歩いて、下段スタンドの前の壁（中心から 70 m）を越えても落ちないことと、そこから南のスロープまで戻ってステージに上れることを確かめた。背の壁（中心から 113.2 m）より外を歩いたかは確かめていない。[仕上げの確認（finish）](#仕上げの確認finish)の確認 8）
- **重なる所の歩き心地:** 140 m 四方の内側で 2 つの衝突判定が重なる所の歩き心地（上面が同じなので変わらない見込み）
- **下段スタンドの中の見え方:** 段の見た目の中を歩いたときの見え方
- **保存して開き直したとき:** 足した Slot と Component が残ること（ほかの宣言の物と同じ扱いの見込み）
- **負荷:** 大きい箱の衝突判定 1 つの物理の負荷は測っていない

### 利用者に確かめてほしいこと（外の床）

利用者がふだん使う VR の環境で、見えない壁が無い前提で、歩いて確かめる（飛行・ノークリップは使わない）。

1. ステージの縁から落ちて、アリーナの床で止まる（前と同じ）
2. アリーナの観客の中を外へ歩き、下段スタンドの前の壁（中心から 70 m）を越えても落ちない。前の床（140 m 四方）は、北・東・南・西の向きでは中心から 70 m、斜めの向き（北東など）では約 99 m までだった
3. （任意。遠いので、途中で戻ってよい）下段スタンドの背の壁（中心から 113.2 m）と、その後ろの看板・パノラマを通り抜けても、落ちずに立っていられる
4. 外へ出た所から、ステージの南のスロープ（中心から南へ 25〜33 m）まで歩いて戻り、ステージの床に上れる
5. 歩いている間に、引っかかる・沈む・跳ねるなど、前の床と違う歩き心地が無い

（変わったこと: 利用者に頼んだのは、2 と 4 をまとめた 1 項目と、3 を任意にしたもの（[仕上げの確認（finish）](#仕上げの確認finish)の確認 8）で、答えは問題なし。任意の 3 を行ったかは回答に無い。1 は、[円形のステージ（round-stage）](#円形のステージround-stage)の「確かめたこと（利用者の確認）」で 2026-12-03 に確かめた。5 は項目として尋ねていない）

## Meshy の消費の合計（finish）

台帳 `assets/meshy/ledger.jsonl` から数えた、木更津メガステージで使った Meshy のクレジットの合計（計算値。2026-12-04 に台帳を読んだ。この子では Meshy を使っていない）。

| 項目 | 値 |
|---|---|
| 消費の合計 | 840 クレジット（目標 1,500・上限 2,000 の内。`assets/meshy/budget.json` の `target`・`cap`） |
| 内訳 | preview 28 回で 560、refine 28 回で 280 |
| request の数 | 56（28 の試行 × preview・refine）。どれも最後の行の `status` が `SUCCEEDED` |
| spec の数 | 23（`assets/meshy/models.json` の 23 件すべてに、台帳の行がある） |
| 台帳の行 | 168（request ごとに `REQUESTING`・`CREATED`・`SUCCEEDED` の 3 行） |

- 数え方: `scripts/meshy.py` の上限の判定（`spent`）と同じ。`spec_id`・`attempt`・`request` の組ごとに最後の行を取り、`consumed_credits` があればその値、無ければ `estimated_credits`（見込み）を足す。今の台帳では、どの組も最後の行に `consumed_credits` があるので、`consumed_credits` の合計と同じ値になる
- 前の節の値: [バックバンドの楽器と機材（backband）](#バックバンドの楽器と機材backband)の「モデルの一覧（backband）」の「消費の照合」の累計 840 と同じ。台帳を変えた最後の commit は backband（#41）の生成で、その後の子は台帳に行を足していない（`git log` で確かめた）

## 仕上げの確認（finish）

利用者に頼んだ VR の確認の結果と、開き直した後にエージェントが読んだこと、確認 7 を受けて直したプリセット 4 の向きを書く（Issue #18、子キー `finish`）。利用者は 2026-12-04 にワールドを保存して開き直し、その後に確かめた。確認の項目は司令塔が作って利用者に頼んだ。

### 頼んだ確認と結果（finish）

| # | 確認の項目 | 結果 |
|---|---|---|
| 1 | VR での快適さ: プリセット「虹色の追いかけ」、観客の揺れ オンで、ステージの中心・ステージの縁・アリーナから見て、酔いやすさ・見にくさ・重さ | 問題なし |
| 2 | 保存して開き直す確認（1 人でできる範囲）: スクリーンと縁が回り続ける、持ち運び用のパネルが 1 枚のまま、ボタンで呼び戻せる | 問題なし |
| 3 | 2 人での確認（2 人目を用意できるか） | していない（1 人だけ）。未確認のまま残す |
| 4 | プリセット「ゆっくりした明滅」のボタンの文字が 3 行に折り返していて読みにくくないか | 問題なし |
| 5 | 映すもの「ライブ映像」でカメラ「南」を選んだとき、手前のホログラム投影機が大きく写りすぎていないか | 問題なし |
| 6 | スピーカーや機材を近くで見たとき、実在の会社名・商品名と読める文字が描かれていないか | 問題なし |
| 7 | プリセット「ゆっくりした明滅」のとき、操作卓に立つと光の幕の中に入って操作しにくくないか | 操作しづらい。利用者は「この Issue で直す」を選び、下の「プリセット 4 の向き（finish）」で直した。直した後（φ +76°）に、利用者が操作卓に立ち、「操作しづらくないか」「幕の見え方がおかしくないか」を確かめ直した。回答は「OK」で、問題なし |
| 8 | アリーナの観客の中を外へ歩き、下段スタンドの前の壁（中心から 70 m）を越えても落ちないか。そこからステージの南のスロープまで歩いて戻り、ステージに上れるか。もっと遠く（下段スタンドの奥の壁や外側の景色の先）まで行くかは任意 | 問題なし。任意の遠くまで歩いたかは、回答に無い |

- 回答は、7 以外は「問題ない」（3 は「していない」）。7 は、直した後の確かめ直しの回答が「OK」。項目ごとの内訳（どの位置から見たか、何回試したか）は聞いていない
- 確認 1 の間も、スクリーンと縁の回転と警備ドローンは動いていた見込み（どれも止める設定が無い。読んだ結論）。確認 1 の項目には、スクリーンの回転を名指ししていない
- 10 人が同時に入った状態は用意していない（下の「確かめていないこと（仕上げの確認）」）

### 開き直した後に読んだこと（finish）

利用者が開き直した後に、司令塔が実機を読んだ結果（2026-12-04）。

- **diff:** 作成 2・更新 0・名前の変更 0・削除 0、変更なし 2994。作成の 2 件は、2 つのパネルの URL の入力欄の TextField（[同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「次に開き直したとき」の既知の件）。`relocate`・`recreate`・`STABLE_COMPONENT_AMBIGUOUS`・`APPLY_ASSET_MIGRATION_UNVERIFIED` は出なかった。外の床 `arena-outer-floor` は保存されて残り、作成に出なかった
- **出したパネル:** `Show` の下に `Panel portable spawned` が 1 つだけあった。`panel-respawn-current` の参照先はその Slot で、`panel-respawn-request` は 17。位置と回転は最初の位置と回転と同じ（開き直しで戻ったのか、置いたままだったのかは分からない）
- **URL の入力欄の TextField:** `__text` が、宣言にある 2 つ（`uix-text-input--url-input`・`uix-text-input--pp-url-input`）に加え、出したパネル（宣言の外。diff に出ない）の TextField でも空だった。3 つとも `Editor` は TextEditor を指し、その TextEditor の `Text` は子の Slot `Text` の Text を指していた
- **戻したこと:** 利用者の許可（「3 つともつなぎ直す」）を得て、司令塔が `resoloop component set` で、3 つの `__text` を、それぞれの `Editor` が指す TextEditor の `Text` の参照先へ戻した。書く前はどれも空だった。書いた後の inspect で参照先を確かめ、diff は作成・更新・名前の変更・削除 0、変更なし 2996 になった

### プリセット 4 の向き（finish）

確認 7 を受けて、`flux/Lighting.pg` の `_phiCentre` の 5 番目の値（プリセット 4 の φ）を **+70° から +76°** にした。ほかのプリセットの値、首振り・明滅の速さ（`_levelSpeed` など）、明るさ、色、明滅の形、β（0°）は変えていない。同じ commit で、`Lighting.pg` の冒頭のコメント（位相 `p` を「辺に沿った位置」、同じ `p` の 4 台を「辺ごとに 1 台」と書いていた所）と、`_levelStep` の上のコメント（追いかけの山が「各辺に沿って」進む）を、今のリング（同じ `p` の 4 台は 90° おき）に合わせて直した。

- **直した理由:** +70° では、光の筋は床の中心から 21.48 m に当たり、操作する人の目の位置 (−15.3795, 3.45, −15.3795) は `movinghead-20` の光の筋の円錐の 0.03 m 内側にあった（計算値。[円形のトラスと照明（round-rig）](#円形のトラスと照明round-rig)の「後の子に持ち越すこと（round-rig）」の lighting-presets の行）。利用者の答えは「操作しづらい」
- **計算の模型:** [警備ドローン（drones）](#警備ドローンdrones)の「数値の確かめ（drones）」の光の筋の模型と同じ（根元は `rig.json` の 32 行の位置と回転、Yoke・Head・Beam の位置と回転、円錐はレンズから 26.5 m で半径 0.09 m から 1.2 m）。この模型で、φ = +31° のレンズ y 20.4679・中心から 23.2168 m・水平から 44.8644° 下・床の中心から 4.4615 m・レンズから 26.463 m と、φ = +70° の床の中心から 21.4833 m・目の位置が `movinghead-20` の円錐の 0.0295 m 内側が、前の節の値と合った（計算値）
- **測り方:** 点ごとに、その点の高さの水平面で 32 本の円錐を切った断面を作り、点から断面までの水平の距離を測った（断面の中なら負。計算値。スクリプトは Git に入れていない）。測った点は次の 3 つ
  - 操作する人の目の位置 (−15.3795, 3.45, −15.3795)（操作卓の局所の (0, 1.65, −0.75)）
  - 操作卓の上面で手を置く所: [ステージの機材（Meshy、`<id>-v1`）](#ステージの機材meshyid-v1)の「操作卓の操作面」の局所の x −0.69・−0.345・0・+0.345・+0.69 と、z −0.44（手前の縁）・−0.366・−0.16・+0.044 の 20 点。高さは面の上と、その 0.1 m 上。[操作卓](#操作卓)の式で世界の座標に直した
  - 持ち運び用のパネルの最初の位置 (−14.49565, 3.15, −15.69773) と、そこから操作卓の横の向きに ±0.3 m・上下に ±0.2 m の 4 点（パネルの 0.6 × 0.4 m の目安。パネルの傾きは入れていない）

φ ごとの距離（m。計算値）。「目」「手」「パネル」は、いちばん近い円錐の断面までの水平の距離（負は断面の中）。「床の断面」は、床（y 1.8）の高さで切った 32 本の断面の、中心からの距離の範囲。「縁の演出機」は、円錐の面から縁の演出機（r 24.3 m。bundle の実寸の箱を宣言の位置と向きで置いた）までの 3 次元の距離（負は重なる）。

| φ | 目 | 手 | パネル（中心） | パネル（5 点） | 床の断面 | 縁の演出機 |
|---|---|---|---|---|---|---|
| +70°（前の値） | −0.030 | −0.707 | 0.821 | 0.514 | 20.602〜22.357 | 1.814 |
| +75° | 0.835 | 0.879 | 1.649 | 1.445 | 22.279〜24.016 | 0.334 |
| +75.5° | 0.970 | 1.038 | 1.767 | 1.574 | 22.445〜24.181 | 0.206 |
| **+76°（新しい値）** | **1.108** | **1.197** | **1.890** | **1.706** | 22.612〜24.347 | 0.086 |
| +76.5° | 1.248 | 1.356 | 2.015 | 1.841 | 22.778〜24.513 | −0.031 |
| +77° | 1.389 | 1.515 | 2.143 | 1.978 | 22.943〜24.680 | −0.128 |
| +78° | 1.674 | 1.832 | 2.406 | 2.257 | 23.275〜25.013 | −0.232 |
| +80°（範囲の上限） | 2.256 | 2.465 | 2.952 | 2.821 | 23.938〜25.682 | −0.104 |

- **選んだ値:** +76°。レンズの俯角は 13.9° + 76° = 89.9° で、光の筋はリングの真下へほぼ垂直に下りる（光の筋の軸は、鉛直から約 0.24° 傾く。そのうち中心の側への成分が 0.14°、リングに沿う向きの成分が 0.19°で、32 本とも同じ。計算値）
  - 3 つの点が、どの円錐からも水平に 1.0 m 以上外にある（目 1.108 m・手 1.197 m・パネル 1.890 m（5 点では 1.706 m）。どれも `movinghead-20` の円錐まで）。+75.5° では目が 0.970 m で足りない
  - `Lighting.pg` の決まり「f stays inside -55..+80 in every preset」の中にある
  - 32 本はリングに沿って並び、床に届く。光の筋の軸は床の中心から 23.48 m に当たり（32 本とも。レンズから 18.57 m で、光の筋の 26.5 m より短いので、床より下の部分は前と同じく床に隠れる見込み）、床の断面は中心から 22.612〜24.347 m で、円形の床（縁の辺の中点 24.9925 m）の中にある
  - +76.5° 以上では円錐が縁の演出機の箱に重なり、+78° 以上では床の断面が床の縁の外へ出る。+70° より外側（+70.5°〜+80°）を 0.5° 刻みで計算し、目・手・パネルを 1.0 m 以上外し、縁の演出機にも重ならないのは +76° だけだった（+70.5°〜+74.5° は、どれも目と手が 1.0 m に届かない）
- **外側に寄せた理由:** 操作する人はステージの中心（北東）を向く。外側に寄せると、幕は操作する人の後ろ（中心から 22.61 m より外）になる。目（中心から 21.75 m）から、ステージの中心・操作卓のパネル（中心 (−14.56386, 3.30637, −14.56386)、中心から 20.60 m）・持ち運び用のパネルの最初の位置（中心から 21.37 m）への視線は、どれも中心から 21.75 m より内側を通るので、幕を通らない（計算値）。内側に寄せると、幕がステージの中心との間に入る。3 つの点を内側の幕から 1.0 m 外すには φ +62° 以下が要り（+62° で目 1.856・手 1.112・パネル 1.711 m）、そのときの床の断面は中心から 17.813〜19.654 m で、スポーンの円（中心 (0, 1.81, −17)・半径 2.5 m）に `movinghead-16` の円錐が 1.56 m 入る（計算値）

変えた後のほかの物との距離（計算値。m）。「円錐から箱まで」は、円錐の面から、物の外形の箱（bundle の実寸を宣言の位置と向きで置いた箱。支柱は 0.76 m 角の柱と 1.0 m 角の台座の板）までの 3 次元の距離で、負は重なる。箱は mesh を囲む形なので、mesh まではこの値以上。「床に当たる点から」は、光の筋の軸が床に当たる点から物の位置（原点）までの水平の距離で、lighting-presets の持ち越しの行と同じ測り方。

| 物 | +70°（前）: 円錐から箱まで | +70°: 床に当たる点から | +76°（後）: 円錐から箱まで | +76°: 床に当たる点から |
|---|---|---|---|---|
| 中継カメラ（`broadcast-camera-*`、r 21.5 m） | −0.645 | 0.641 | 0.457 | 2.092 |
| フォグマシン（`fog-machine-*`、r 21.5 m） | −0.383 | 0.641 | 0.953 | 2.092 |
| 操作卓（`console`、r 21 m） | −0.842 | 0.898 | 1.151 | 2.601 |
| スクリーンのリング（枠・画像の面・縁のリングの外形 r 28.68〜29.52 m・y 26.975〜53.20） | 8.360 | — | 8.324 | — |
| ラインアレイ（`line-array-*`） | 1.061 | — | 1.126 | — |
| 支柱（φ = 30° + 90°k） | 1.363 | — | 0.871 | — |
| 縁の演出機（r 24.3 m） | 1.814 | — | 0.086 | — |

- **警備ドローン:** [警備ドローン（drones）](#警備ドローンdrones)の「数値の確かめ（drones）」の水平の下限は、プリセット 4 が 14.43 m から 13.34 m になった（円錐の面の、中心からの水平の距離の最大が 23.57 m から 24.66 m になり、ドローンのいちばん内側 38 m から引いた値。計算値）。基準の 2.0 m 以上を満たす
- **スロープの上端:** `movinghead-16`（φ 181.875°）の円錐の床の断面は、スロープの上端の前の床（x −1.5〜+1.5、z −24.95〜−21.0）の z −24.33〜−22.60 を通り、スロープから上がる人はこの光の筋の中を通る。+70° でも、z −22.34〜−21.00 を通っていた（計算値）
- **明滅:** 速さと明るさは変えていないので、光の筋 1 本の明滅は前と同じく 4 秒に 1 回。プリセット 4 は首振りが無く、向きを変えても光の筋は動かない（読んだ結論）

deploy の記録（2026-12-04。時刻は手元の UTC で、各コマンドが終わった時刻。deploy は始めと終わり）。利用者がワールドを開き直した後の最初の deploy で、7 つのモジュールがすべて作り直される見込みは、利用者が承諾していた（[作り直された 5 つのモジュール（screens-spin）](#作り直された-5-つのモジュールscreens-spin)）。

| 段階 | 時刻 | 結果 |
|---|---|---|
| 接続先 | 12:44 | `resoloop discover` で、セッション `Mega Stage` を確かめた（開き直した後で、ポートが変わっていた） |
| deploy の前の diff | 12:44:29 | 作成・更新・名前の変更・削除 0、変更なし 2996 |
| 設定値（observe） | 12:44:51 | `show-preset` 4・`show-brightness` 1・`show-screen-source` 0・`show-camera` 0・`show-mute` false・`show-crowd-motion` false・`show-bpm` 118.7312・`show-volume` 1。`show-url` は空でない（値は写さない） |
| モジュール（hierarchy） | 12:45:06 | `KisarazuMegaStage` の直下の子 46。7 つのモジュールの Slot の直下の子は `Init` 62・`Lighting` 825・`ScreenDrive` 214・`Crowd` 284・`Drones` 1075・`ScreenSpin` 32・`PanelRespawn` 34 |
| 出したパネル | 12:45:35 | `Show` の子 12 のうち、`Panel portable spawned` は 1 つ。`panel-respawn-current` はそれを指し、`panel-respawn-request` は 17。位置と回転は最初の位置と回転 |
| deploy（1 回） | 12:46:05〜12:48:21 | 7 つとも `update`（理由は「source or transitive dependency changed」）。build と deploy は成功し、モジュールの Slot が作り直された（ID が変わった）。binding はすべて解決し、drive は `Lighting` 27・`ScreenDrive` 10・`Crowd` 12・`Drones` 32・`ScreenSpin` 2。親は `KisarazuMegaStage` |
| 後の hierarchy | 12:48:40 | 直下の子 46 で、名前の組は前と同じ。変わったのは 7 つのモジュールの Slot の ID だけで、直下の子の数も前と同じ |
| 後の inspect | 12:48:54〜12:49:06 | 7 つとも親は `KisarazuMegaStage`、`IsActive` true。非アクティブな Slot は、どのモジュールも `Assets: Templates` の 1 つだけ。Component の `Enabled` は全部 true（`Init` 93・`Lighting` 947・`ScreenDrive` 293・`Crowd` 350・`Drones` 1209・`ScreenSpin` 46・`PanelRespawn` 57 個）。Drive の参照の先は、deploy の結果の drive の binding の `targetId` と全部一致した |
| 受け口（observe を 2 回） | 12:49:44・12:49:54 | ヘッド 8 つが [0.615661, 0, 0, 0.788011]（φ = +76°）、ヨーク 8 つが [0, 0, 0, 1]。光の筋の色 8 つは、比が (0.75, 0.15, 1.0)（紫）で、R が 0.0413〜0.4105（明るさの波 0.1〜1.0 に 0.55 を掛けた範囲の中）。材質ごとと 2 回の間で値が違うのは、27 個を順に読むのに約 10 秒かかり、4 秒の波の別の時刻を読んだため（読んだ結論）。実際のライトは (0.45, 0.1, 0.7)、床のライトとマイクスポットは 0 |
| 後の設定値 | 12:50:13 | 8 つとも前と同じ。`show-url` は空でなく、前と同じ（値は写さない） |
| 後の出したパネル | 12:50:23 | `Panel portable spawned` は 1 つのままで、`panel-respawn-current` はそれを指す。`panel-respawn-request` は 17。位置と回転は最初の位置と回転のまま（deploy の前から最初の位置にあった） |
| 後の diff | 12:50:39 | 作成・更新・名前の変更・削除 0、変更なし 2996 |

- 撮影はしていない。設定値は書いていない（deploy の時点で、プリセットは利用者が選んだ 4 だった）
- **直した後の確認（確認 7 の確かめ直し）:** deploy の後に、利用者が操作卓に立ち、プリセット 4（φ +76°）で「操作しづらくないか」「幕の見え方がおかしくないか」を確かめた。回答は「OK」で、問題なし
- 確かめていないこと: 縁の演出機（円錐の面から箱まで 0.086 m。計算値）・中継カメラの近くでの見え方は、項目として尋ねていない

### 確かめていないこと（仕上げの確認）

- **2 人での確認:** していない（確認 3）。[同期と保存後の確認（show-sync）](#同期と保存後の確認show-sync)の「利用者に確かめてほしいこと（show-sync）」の手順 1・2、[持ち運び用のパネルの出し直し（panel-respawn）](#持ち運び用のパネルの出し直しpanel-respawn)の 2 人での項目、スクリーンと縁が 2 人に同じ角度に見えることは、未確認のまま残す
- **10 人が同時に入った状態の負荷:** 用意していない。人数による負荷は未確認のまま残す
- **#52 の残り 3 つ:** 入室時の書き戻り・保存して開き直した後の音量・範囲外の値の表示（150%・−20%・NaN）。利用者の決定（2026-12-04）で、利用者が実運用で確かめる
- **プリセット 4 を直した後の、操作卓の外での見え方:** 確認 7 の確かめ直し（回答「OK」）は、操作卓に立って行った。縁の演出機・中継カメラの近くでの見え方は、項目として尋ねていない（上の「プリセット 4 の向き（finish）」）
- **この確認の項目に入れていないもの:** `Init.pg` が範囲外の値を直すこと（範囲外の値を書いて保存していない）、保存した値と位置が開き直した後に残ること、プリセット 5 と模様の表示で縁が画像の面より明るく見えうること、出したパネルの音量の行の操作、床の質感・階段・バックバンドの見た目の項目ごとの確認
