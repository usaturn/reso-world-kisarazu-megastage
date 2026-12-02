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
4. 取り込み: `resoloop blender run blender/meshy_import.py --arg=--glb --arg=... --arg=--textures --arg=... --arg=--size --arg=... --arg=--output --arg=... --arg=--name --arg=... --json`（引数は `blender/meshy_import.py` の docstring）→ `resoloop blender export --pack-pbr`（bundle を `content/megastage/bundles/<name>/` に書く）→ `scripts/bundle_fragment.py ... --relative-report`（下の「変換」。`report.json` の絶対パスを相対パスに直す。「2D の層の試作」の「`report.json` の絶対パス」）。

台帳のルール（台帳は上限のガードの入力）:

- 追記するだけにする。手で直さず、行を消さない。`REQUESTING` と `CREATED` の行は消費が未確定なので、見込み（estimated_credits）で数える。残骸に見えても消さない。
- 中断したとき（ポーリングの失敗・タイムアウト・端末の切断）は、`sync <spec_id> <attempt>` を実行して最終の状態を追記する。`generate` がポーリングの失敗で止まっても、`sync` の案内は出ない。`sync` は task id を受け取れなかった `REQUESTING` の行も、見込みで数えていることを表示する。
- `generate` は同時に 1 つだけ実行する。ロックは無く、同じ spec を 2 つ同時に動かすと同じ attempt の番号を取り、台帳の集計が 1 行に畳むので、片方の消費が台帳から消える。別の spec の `generate` も、上限の判定が互いの消費を見落とすので並べない。

## Meshy の試作（ムービングライト 1 台）

Meshy で作って Resonite 用に書き出した bundle `content/megastage/bundles/movinghead-v1/` を、断片にしてステージの北東の角に 1 台置いた。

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

スポーンの位置、skybox、取り除いたテンプレートの Slot は宣言の管理の外にある。記録は [world-setup.md](world-setup.md)。

## 2D の層の試作（北の観客・パノラマ・夜空）

観客と会場の外の見た目（画風・服装・色）を決めるため、北のアリーナ 1 区画の観客のカード、西 → 北 → 東の半周のパノラマ 2 層、夜空の skybox を低い解像度で置いた。全周と高い解像度は後の本制作で作る。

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

- 宣言の `Skybox`（`night-sky-proto-skybox`）には `IsActive` を書かない。ResoniteLink では `IsActive` を書けず（apply は成功するが値が入らない）、ResoLoop には Component のメソッド（Set Active）を呼ぶコマンドが無い
- 昼と夜は利用者が別のツールで切り替える。宣言の apply が切り替えを上書きしないよう、有効にするのはその切り替えのツールか、インスペクターの `Skybox` の Set Active に任せる
- ワールドの既定の skybox（`Root/Skybox` の `ProceduralSkyMaterial`）は変えていない（[world-setup.md](world-setup.md)）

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
- `center` からは北のアリーナの観客が見えない。ステージの縁の柵（`stage.json` の `fence-n`、上端 2.8 m）が、カード（上端は最大 2.16 m）を視線から隠すため。目の高さ 3.4 m から柵の上端を通る視線は、いちばん奥（z 70.24 m）でも高さ 2.27 m にある。`edge-n`・`corner-ne` からは見える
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
