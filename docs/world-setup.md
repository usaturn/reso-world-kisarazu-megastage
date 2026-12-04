# ワールドの設定の記録（木更津メガステージ）

新しく開いたワールド（Resonite 2026.11.30.1384、ResoniteLink 0.13.1.0、セッション名 `Mega Stage`）のテンプレートの中身を取り除き、夜の会場向けに設定した記録。ワールドを作り直したときは、この記録の操作を同じ順で繰り返す。

`resoloop` のコマンドには、すべて `--url` で接続先を明示する（セッションごとに URL が変わる）。ID（`Reso_...`）はこのセッションのもので、作り直すと変わる。作り直したときは、次のように引き直す。

- Slot の ID: `resoloop hierarchy --depth 1 --summary --json --url <URL>` で名前と親から引く。出力は Slot ごとの `id`・`name` と、子の Slot を入れた `children`。親は入れ子の位置で分かる。`components` は空の配列で、Component の ID は出ない。
- Slot の ID と、その Slot の Component の ID と型: `resoloop find --component FrooxEngine.Skybox --url <URL> --json`（型で探す）か、`resoloop find --name Skybox --exact --url <URL> --json`（名前で探す）。出力は見つかった Slot の配列で、Slot ごとに `id`・`name`・`path` と、`components` の配列（Component ごとの `id`・`type`）が出る。夜空を置いた後は、型で探すと `Root/Skybox` と `Root/KisarazuMegaStage/Venue/Panorama/Night sky` の 2 つが出るので、`path` で見分ける。
- Slot の Component のメンバーと、その ID・値: `resoloop component list <SLOT の ID> --url <URL> --json`。出力は Component の配列で、Component ごとに `id`・`type` と `members`（メンバーごとの `kind`・`id` と、`value` または参照先の `targetId`）が出る。
- 複数の Slot の Component の ID をまとめて見る: `resoloop hierarchy --depth 2 --include-components --json --url <URL>`（出力は大きい。2026-12-03 に約 0.6 MB）。Slot ごとの `id`・`name`・`parentId` と、`components` の配列（`component list` と同じ `id`・`type`・`members`）が出る。

ここに書いた 5 つのコマンドは、2026-12-03 に実機で 1 回ずつ実行し、上に書いた出力の形を確かめた（2026-12-02 にも実行している）。Component の ID と型が出るのは、`hierarchy --depth 1 --summary` を除く 4 つ。

`resoloop slot delete` は変更を元に戻せないので、消す前に名前と親が下の表と同じことを確かめる。

## 消した Slot

| 名前 | パス | このセッションの ID | 役割 |
|---|---|---|---|
| Ground | `Root/Ground` | `Reso_471` | テンプレートの床（BoxCollider 1000 x 0 x 1000、GridMesh、グリッド模様の材質） |
| Light | `Root/Light` | `Reso_3FC` | テンプレートの太陽光（Directional、Intensity 0.8） |

```
resoloop slot delete Reso_471 --yes --url <URL>
resoloop slot delete Reso_3FC --yes --url <URL>
```

`Light` を消したので、`ProceduralSkyMaterial.Sun` の参照は空になった。夜空では使わない。`Root`、ユーザーの Slot、`Controllers`・`Roles`・`Clipboard Importer`・`Undo Manager`・`Assets`・`__TEMP` は消していない。

床を消すとアバターが落ちる。作り直すときは、先に移動を飛行かノークリップに切り替えてから消す。ステージの床は別の手順（`content/megastage/stage.json`）で置く。

## 変えた Component とフィールド

型名とメンバー名は `resoloop type describe` で確かめたもの。値は `resoloop component set COMPONENT_ID MEMBER VALUE` で書き、`resoloop component inspect COMPONENT_ID` で読み直した。

### skybox（Slot `Root/Skybox`、`ProceduralSkyMaterial` は `Reso_424`）

| メンバー | 型 | 前 | 後 |
|---|---|---|---|
| Exposure | float | 0.8 | 0.4（ブロックアウトの撮影後に 1.2 へ変更。下の「ブロックアウト後の調整」） |
| SkyTint | colorX | r 0.5, g 0.5, b 0.5, a 1（sRGB） | r 0.05, g 0.07, b 0.15, a 1（sRGB） |
| GroundColor | colorX | r 0.25, g 0.25, b 0.25, a 0.25（sRGB） | r 0.02, g 0.02, b 0.04, a 0.25（sRGB） |

夜空の仮の色。後で色や明るさを調整してよい。ブロックアウトの灰色の箱を撮影で見分けられる明るさを残している。

夜空を有効にした後（2026-12-03 から）は、この `ProceduralSkyMaterial` は見えない空になり、値を変えても見た目は変わらない。今の見える空の色と明るさを変えるときは、下の「[ブロックアウト後の調整](#ブロックアウト後の調整)」の注記に従う。

```
resoloop component set Reso_424 Exposure 0.4 --url <URL>
resoloop component set Reso_424 SkyTint '{"r":0.05,"g":0.07,"b":0.15,"a":1,"profile":"sRGB"}' --url <URL>
resoloop component set Reso_424 GroundColor '{"r":0.02,"g":0.02,"b":0.04,"a":0.25,"profile":"sRGB"}' --url <URL>
```

### 環境光（同じ Slot、`AmbientLightSH2` は `Reso_434`）

`AmbientLight`（`SphericalHarmonicsL2<colorX>`）は直接書けない。ResoLoop 0.2.0・ResoniteLink 0.13.1.0 で、`component set` が `VALUE_TYPE_UNSUPPORTED` で失敗した。直接は変えていない。

同じ Slot の部品が、有効な skybox の見た目から環境光を作っている（2026-12-02 14:30Z の `resoloop component inspect` の観測。ID はこのセッションのもの）。

| 部品 | ID | つなぎ先 |
|---|---|---|
| `Skybox` | `Reso_420` | `Material` が `ProceduralSkyMaterial`（`Reso_424`） |
| `ReferenceCopy` | `Reso_463` | `Skybox` の `Material` を、`ReferenceCast` の `Source` へ写す |
| `ReferenceCast`（`IAssetProvider<Material>` から `IChangeable`） | `Reso_45C` | 材質を `IChangeable` にして、`ReflectionProbe` の `ChangesSources` の 2 つ目（`Reso_44F`）へ渡す。`Reso_44F` の先は `ProceduralSkyMaterial`（`Reso_424`）自身（`IChangeable` として） |
| `ReflectionProbe` | `Reso_43E` | `ProbeType` = `OnChanges`、`SkyboxOnly` = true、`ClearFlags` = `Skybox`、`Resolution` 64。`ChangesSources` は `Skybox`（`Reso_420`）と、`ReferenceCast` の `Target` |
| `ReflectionProbeSH2` | `Reso_43A` | `Probe` が `ReflectionProbe`。自身の `AmbientLight` に、プローブから作った球面調和関数を出す（Order0Scale 1.5、Order1Scale 0.5、Order2Scale 0.5） |
| `ValueCopy` | `Reso_46A` | `Source` が `ReflectionProbeSH2` の `AmbientLight`、`Target` が `AmbientLightSH2`（`Reso_434`）の `AmbientLight` |

プローブが描き直した球面調和関数が環境光になる。`ProbeType` は `OnChanges`。2026-12-03 の観測では、`ProceduralSkyMaterial`（`Reso_424`）の値を別の値にすると描き直され、同じ値の書き直しでは描き直されなかった。描き直した値は、その時点で有効な skybox から作られた（`SkyboxOnly` = true。夜空を有効にした後は夜空の色になった。下の「夜空の有効化」）。`ReflectionProbeSH2` の 3 つのスケールは変えていない。

| 時点 | AmbientLight の sh0（Linear） |
|---|---|
| 前（テンプレートの値） | r 0.478, g 0.636, b 0.838, a 1.5 |
| 上の 3 つの値を変えた後（Exposure 0.4） | r 0.112, g 0.164, b 0.277, a 1.5 |
| ブロックアウト後に Exposure を 1.2 にした後（2026-12-02 14:30Z の観測） | r 0.337, g 0.492, b 0.830, a 1.5 |

夜空を有効にした後の値は、下の「夜空の有効化（2026-12-03）」に書く。

### スポーン（Slot `Root/SpawnArea`、`Reso_354`）

スポーン位置は、この Slot の `CommonSpawnArea`（`Reso_35E`）が `CirclePointGenerator`（`Reso_362`、Radius 4）の円内から決める。円の中心はこの Slot の位置。（変わったこと: 2026-12-04 に、位置を (0, 1.81, −17)、Radius を 2.5 にした。下の「[南への移動（2026-12-04）](#南への移動2026-12-04)」）

| 対象 | 前 | 後 |
|---|---|---|
| Slot `SpawnArea` の Position | (0, 0.01, 0) | (0, 1.81, 0) |

ステージの床の上面（1.8 m）の 0.01 m 上。残した光る円盤（`SpawnArea/Visual`）が床から浮かない。回転、Radius（4 m）、`CommonSpawnArea` のほかのメンバーは変えていない。

```
resoloop slot set Reso_354 --position 0,1.81,0 --url <URL>
```

#### 南への移動（2026-12-04）

Issue #41（[production.md の「バックバンドの楽器と機材（backband）」](production.md#バックバンドの楽器と機材backband)）で、ステージの中央にドラムライザー（半径 3.0 m、中心 (0, 1.8, 0)、上面 2.3 m）を置いた。ライザーがそれまでのスポーンの円（中心 (0, 1.81, 0)、半径 4 m）を覆い、スポーンした人がライザーの中に入るので、円を南のホログラム投影機とスロープの間へ動かし、半径を小さくした（Issue が許した変更）。

| 対象 | 前 | 後 |
|---|---|---|
| Slot `SpawnArea`（`Reso_354`）の Position | (0, 1.81, 0) | (0, 1.81, −17) |
| Slot `SpawnArea` の Rotation | (0, 0, 0, 1) | (0, 0, 0, 1)（変えていない） |
| Slot `SpawnArea` の Scale | (1, 1, 1) | (1, 1, 1)（変えていない） |
| `CirclePointGenerator`（`Reso_362`）の `Radius` | 4 | 2.5 |
| `SpawnArea/Visual`（`Reso_373`）の `LegacyGlowCircle`（`Reso_37D`）の `Radius` | 4 | 2.5（書いていない。下の `ValueCopy` が写した） |
| `SpawnArea/Visual` の `QuadMesh` の `Size` | (10, 10) | (6.25, 6.25)（書いていない） |
| `CommonSpawnArea`（`Reso_35E`）のメンバー（`OrientUser` true・`OtherUserCheckRadius` 0.5 ほか） | — | 変えていない |

```
resoloop slot set Reso_354 --position 0,1.81,-17.0 --url <URL>
resoloop component set Reso_362 Radius 2.5 --url <URL>
```

- ID は 2026-12-04 の作業の時点のもの。`Root` の hierarchy と inspect で引き、`SpawnArea` は `Root` の直下に 1 つだけで、ID は上の見出しと同じ `Reso_354`、`CommonSpawnArea` は `Reso_35E`（`SpawnPointGenerator` が `Reso_362` を指す）だった。ワールドを作り直すと変わるので、冒頭の手順で引き直す
- **光る円盤も付いてきた:** `Visual` は `SpawnArea` の子で、局所の位置は (0, 0, 0) なので、円の中心と一緒に動いた。`Visual` の `ValueCopy<float>`（`Reso_3EC`）が `CirclePointGenerator.Radius`（`Reso_371`）を `LegacyGlowCircle.Radius`（`Reso_381`）へ写すので、円盤の半径も 2.5 になった（テンプレートにもともとある仕組み。`Visual` には書いていない）。前と後の inspect で全部のメンバーを比べ、変わったのは上の表の 4 つだけだった
- **理由と範囲:** 新しい円は z −19.5〜−14.5（x −2.5〜+2.5）。ホログラム投影機から 1.4265 m、宙の `line-array-3`（高さ 14.42 m）から 2.7848 m、`broadcast-camera-s` から 3.6973 m、バンドの物でいちばん近い譜面台 `band-key1-stand` から 9.3523 m 離れる。円の外側は中心から 19.5 m で、円形の床（半径 25 m）の中に収まる（どれも計算値。production.md の「数値の確かめ（backband）」）
- **向き:** 回転は (0, 0, 0, 1) のままで、局所の +Z は北を向く。`OrientUser` が true なので、スポーンした人は北（ホログラム投影機と、その先のライザー・バンドの方）を向く見込み。実際にスポーンして確かめていない
- **宣言の管理の外:** `SpawnArea` は `KisarazuMegaStage` の宣言に入っていないので、この変更は diff に出ない。変えた後の diff は 0 件だった。最後にもう一度 inspect して、位置 (0, 1.81, −17)・回転 (0, 0, 0, 1)・Radius 2.5 のままであることを確かめた
- **戻し方:** 同じ 2 つのコマンドで、前の値に戻す（戻すと、スポーンの円がライザーとドラムセットに重なる）

```
resoloop slot set Reso_354 --position 0,1.81,0 --url <URL>
resoloop component set Reso_362 Radius 4 --url <URL>
```

## ブロックアウト後の調整

ブロックアウトの撮影（2026-12-02）で、Exposure 0.4 では灰色の箱がほとんど見分けられなかった（環境光も skybox から作るため暗くなる）。

| 対象 | メンバー | 前 | 後 |
|---|---|---|---|
| `ProceduralSkyMaterial`（`Reso_424`） | Exposure | 0.4 | 1.2 |

```
resoloop component set Reso_424 Exposure 1.2 --url <URL>
```

SkyTint・GroundColor は変えていない。照明を入れる段階で、夜らしい暗さに戻すかどうかを決める予定だった。

夜空を有効にした後（2026-12-03 から）の注記:

- `Reso_424` は見えない空になった。値を変えても見た目は変わらない（下の「[夜空の有効化（2026-12-03）](#夜空の有効化2026-12-03)」）
- 見える夜の空の明るさは、宣言の夜空の材質（`content/megastage/venue.json` の `night-sky-mat`、`Projection360Material`）の `Exposure`・`Tint` で変える（今は宣言に書いていない既定値。`Exposure` の既定は 1）
- 夜空の材質を変えても、環境光のプローブは描き直されない。変えた後は「[環境光の描き直し](#環境光の描き直し)」の手順で描き直す
- `Root/Skybox` の Component は、その描き直しの一時的な書き込み（値は元に戻す）のほかは変えない

照明を入れた段階（#14 `show-lighting`、2026-12-03）で決めたこと:

- `ProceduralSkyMaterial`（`Reso_424`）の Exposure は変えない。前後の値は同じ 1.2
- 理由: #9 で宣言の夜空が有効になり、この空は見えない。環境光も夜空から作られている（上の注記と「[夜空の有効化（2026-12-03）](#夜空の有効化2026-12-03)」）。夜の暗さは、利用者が確かめた夜空ですでに決まっている。Exposure を下げても見える空は変わらず、環境光も描き直すと有効な空（夜空）から作られる（上の「環境光」の観測）。宣言の外の書き込みを増やさないため、書かなかった
- 照明は宣言のライトと ProtoFlux で足した（[production.md の「照明の演出（show-lighting）」](production.md#照明の演出show-lighting)）。`Root/Skybox` の Component には書き込んでいない

## 夜空の有効化（2026-12-03）

宣言の夜空（`content/megastage/venue.json` の Slot `night-sky`。実機では `Root/KisarazuMegaStage/Venue/Panorama/Night sky`）の `Skybox`（key `night-sky-skybox`）を、ワールドの空として有効にした記録。宣言の作り方は [production.md の「遠景のパノラマ・看板・夜空」](production.md#遠景のパノラマ看板夜空)。

### 有効にする

`Skybox` の `IsActive` は ResoniteLink では書けない（[production.md の「skybox」](production.md#skybox)）。インスペクターを出して、利用者が `Skybox` の `SetActive()` を押して有効にした。

1. インスペクターを置く一時的な Slot を、`Root` の下の利用者の前に作る（このセッションでは利用者の 1.5 m 前の `8.58,3.3,-0.24`。作った Slot は `Reso_FC83`）

   ```
   resoloop slot create --name "Inspector (temporary, #9 night sky)" --parent Root --position <x,y,z> --rotation 0,0,0,1 --url <URL>
   ```

2. その Slot に `SceneInspector` を足し、`Root` と `ComponentView` を夜空の Slot に向ける（このセッションでは夜空の Slot が `Reso_F183`）。インスペクターの UI が組み上がり、夜空の Slot を選んだ状態で出る

   ```
   resoloop component add <一時的な Slot の ID> '[FrooxEngine]FrooxEngine.SceneInspector' --set Root=<夜空の Slot の ID> --set ComponentView=<夜空の Slot の ID> --url <URL>
   ```

3. 利用者がインスペクターの `Skybox`（このセッションでは `Reso_F19B`）の `SetActive()` を押した後、一時的な Slot を消す

   ```
   resoloop slot delete <一時的な Slot の ID> --yes --url <URL>
   ```

`SceneInspector` は category が `Hidden` で、`resoloop type search SceneInspector` では見つからない（結果は空）。完全な名前 `[FrooxEngine]FrooxEngine.SceneInspector` を指定すると、`type describe` と `component add` が通る。

### 夜空の材質の `Sidedness`

有効にした直後は、空が何も描かれなかった。撮影では空が真っ黒で、その上に前の描画が消えずに二重に残った（利用者には「空が輝いて」見えた）。

夜空の `Projection360Material`（このセッションでは `Reso_F19A`）は、既定で `Sidedness` = `Back` だった（ほかは `BlendMode` = `Alpha`、`ZWrite` = `On`、`OutsideMode` = `Clip`、`Projection` = `View`、`Exposure` = 1）。`Sidedness` を `Double` にすると夜空が描かれ、残像も消えた。

```
resoloop component set <夜空の材質の ID> Sidedness Double --url <URL>
```

この値は宣言（`content/megastage/venue.json` の `night-sky-mat` の `Sidedness` = `Double`）にも書いた。宣言に書いた後の diff は 0 件で、宣言の値と実機の値が同じことを確かめた（実機はすでに `Double` だったので、apply は実行していない）。

### 環境光の描き直し

環境光のプローブ（`ReflectionProbe`、`Reso_43E`）の `ChangesSources` は、夜空を有効にした後も `Root/Skybox` の `Skybox`（`Reso_420`）と `ProceduralSkyMaterial`（`Reso_424`）の 2 つのまま。夜空の材質を変えても、プローブは描き直されない。

- 同じ値の書き直し（`Exposure` に今と同じ 1.2 を書く）では描き直されなかった
- 別の値にしてから戻すと描き直された。次の 2 つを続けて実行する

  ```
  resoloop component set <ProceduralSkyMaterial の ID> Exposure 1.21 --url <URL>
  resoloop component set <ProceduralSkyMaterial の ID> Exposure 1.2 --url <URL>
  ```

`Reso_424` は有効な空ではなくなったので、値を変えても見た目は変わらない。この手順は、描き直しのために `Root/Skybox` の Component（`Reso_424` の Exposure）へ一時的に書き込む。1.21 にしてから 1.2 に戻したので、最後の値は書き込む前と同じ。

| 時点 | AmbientLight の sh0（`Reso_434`、Linear） |
|---|---|
| 有効化の前（`ProceduralSkyMaterial` の Exposure 1.2） | r 0.337, g 0.492, b 0.830, a 1.5 |
| 有効化の直後（夜空の `Sidedness` = `Back`） | r 0, g 0, b 0, a 1.5（sh1〜sh8 も r・g・b はすべて 0） |
| `Double` に直して描き直した後 | r 0.129, g 0.022, b 0.070, a 1.5（夜空から作られた、暗いマゼンタ寄りの環境光） |

描き直した後の値は、2026-12-03 に `resoloop component inspect` で読み直した値と同じ。

### 利用者の確認

利用者が実機の各角で夜空を確かめ、「問題なし」と答えた（2026-12-03、`Double` に直して環境光を描き直した後）。夜空ありの撮影は `artifacts/layers-far-night-<カメラ>.jpg`（10 個のカメラ。Git に入れない）。

## 円形のステージと落ちたときの扱い（2026-12-03）

ステージを直径 50 m の円形にしたとき（[production.md の「円形のステージ（round-stage）」](production.md#円形のステージround-stage)）、ステージの縁の見えない壁（`content/megastage/stage.json` の `stage-walls`）を取り除いた。壁が無いので、縁から外へ出られる。縁から落ちた人はアリーナの床で止まり、南のスロープでステージへ戻れる（2026-12-03 に利用者が実機で確かめた。下の「実機の確認」）。変えたのは宣言（`KisarazuMegaStage` の下）だけで、`Root` の下のワールドの設定の Slot と Component は変えていない。

- **落ちたときに止まる床:** アリーナの床（`content/megastage/venue.json` の `arena-ground`。140 m 四方、上面 y = 0）に衝突判定（`BoxCollider`、`CharacterCollider` = true）を付けた。縁（y = 1.8）から落ちた人が、1.8 m 下のこの床で止まるようにした。台（y 0〜1.5）にも衝突判定を付け、落ちた後に台の中（ステージの床の下）へ入り込まないようにした
- **アリーナの床の外（2026-12-04 に外の床を足した。下の注記）:** 止まる床は `arena-ground` の 140 m 四方（x・z = −70〜+70）だけ。観客・下段スタンドなどには衝突判定が無く、テンプレートの床 `Root/Ground` も消してある（上の「消した Slot」）。そのため、アリーナに落ちた人が外へ歩いてこの正方形の外へ出ると、受け止める床が無く落ち続ける。そこからスロープでは戻れない。壁があった間は歩いてアリーナへ出られなかったので、壁を取り除いたことで届くようになった。宣言から読んだ結論で、実機では試していない。直すのは子キー `round-arena`（[production.md の「後の子に持ち越すこと（round-stage）」](production.md#後の子に持ち越すことround-stage)）（変わったこと: `round-arena` では直さなかった（Issue #30 が `arena-ground` の編集を禁止していた）。2026-12-04 に子キー `finish`（#18）で、見た目の無い衝突判定だけの床 `arena-outer-floor`（`content/megastage/venue.json`。1,400 m 四方、上面 y = 0。外景のパノラマの層（中心から 600 m）の外へ 100 m 出る）を足した。`arena-ground` の見た目と宣言は変えていない。宣言の中の変更なので、`Root` の下のワールドの設定は変えていない。2026-12-04 に利用者が歩いて、下段スタンドの前の壁（中心から 70 m）を越えても落ちないことと、そこから南のスロープまで歩いて戻り、ステージに上れることを確かめた。背の壁（中心から 113.2 m）より外を歩いたかは確かめていない。[production.md の「アリーナの外の床（finish）」](production.md#アリーナの外の床finish)・[「仕上げの確認（finish）」](production.md#仕上げの確認finish)）
- **ステージへ戻る手段:** 南の縁の外のスロープ（`venue.json` の `stage-ramp`）。中心から真南（φ = 180°）、幅 3 m、勾配約 12.7°。上端は南の縁（中心から南へ約 25 m）の床につながるように置き、下端は中心から南へ約 33 m のアリーナの床に置いた。明るい灰色で少し光るので、夜でも見つけやすくした
- **使い方:** アリーナに落ちたら、ステージの南へ回り、スロープを北へ上る（歩いて上り、床に戻れることを利用者が実機で確かめた。下の「実機の確認」）
- **スポーン:** `Root/SpawnArea`（中心 (0, 1.81, 0)、半径 4 m）は変えていない。円形の床（半径 25 m）の中に収まる（変わったこと: 2026-12-04 に、中心 (0, 1.81, −17)・半径 2.5 m へ変えた。円の外側は中心から 19.5 m で、床の中に収まる（計算値）。上の「[南への移動（2026-12-04）](#南への移動2026-12-04)」）
- **実機の確認:** 利用者が 2026-12-03 に実機で次の 4 点を確かめ、「すべて問題なし」と答えた: 円形の床の縁まで歩ける・縁から落ちるとアリーナの床で止まる・南のスロープを上ってステージの床に戻れる・動かした後の操作卓でパネルをレーザーで操作できる。確かめたのはこの 4 点の可否だけで、アリーナの床の外へ歩いたときは試していない（上の「アリーナの床の外」）。衝突判定が付いたことは、`resoloop inspect` で確かめた（`Enabled` = true、`Type` = `Static`、`CharacterCollider` = true）（変わったこと: 2026-12-04 に足した外の床 `arena-outer-floor` も、inspect で同じ値と大きさ（1400 × 0.2 × 1400）を確かめた。外の床の上を歩くことは、2026-12-04 に利用者が確かめた（70 m の壁を越えても落ちない・スロープからステージへ戻れる。113.2 m より外は確かめていない）。[production.md の「仕上げの確認（finish）」](production.md#仕上げの確認finish)）

## 確認

- 実行後に `hierarchy --depth 1 --summary` で、`Ground` と `Light` が無く、ほかの Slot が残っていることを確かめた。
- スポーン位置の実機確認（2026-12-02、ステージの床を置いた後）: スポーンはステージの上だった。各辺と各角では見えない壁に止められ、落ちなかった。この見えない壁は、2026-12-03 に取り除いた（上の「[円形のステージと落ちたときの扱い（2026-12-03）](#円形のステージと落ちたときの扱い2026-12-03)」）。（変わったこと: 2026-12-04 に、スポーンを南の (0, 1.81, −17)・半径 2.5 m へ動かした（上の「[南への移動（2026-12-04）](#南への移動2026-12-04)」）。動かした後の位置にスポーンすることは、実機で確かめていない）
