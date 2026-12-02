# ワールドの設定の記録（木更津メガステージ）

新しく開いたワールド（Resonite 2026.11.30.1384、ResoniteLink 0.13.1.0、セッション名 `Mega Stage`）のテンプレートの中身を取り除き、夜の会場向けに設定した記録。ワールドを作り直したときは、この記録の操作を同じ順で繰り返す。

`resoloop` のコマンドには、すべて `--url` で接続先を明示する（セッションごとに URL が変わる）。ID（`Reso_...`）はこのセッションのもので、作り直すと変わる。作り直したときは、次のように引き直す。

- Slot の ID: `resoloop hierarchy --depth 1 --summary --json --url <URL>` で名前と親から引く。この出力に Component の ID は出ない。
- Slot の ID と、その Slot の Component の ID と型: `resoloop find --component FrooxEngine.Skybox --url <URL> --json`（型で探す）か、`resoloop find --name Skybox --exact --url <URL> --json`（名前で探す）。出力に Slot の `id`・`path` と、`components` の `id`・`type` が出る。
- Slot の Component のメンバーと、その ID・値: `resoloop component list <SLOT の ID> --url <URL> --json`。
- 複数の Slot の Component の ID をまとめて見る: `resoloop hierarchy --depth 2 --include-components --json --url <URL>`（出力は大きい）。

ここに書いたコマンドは、2026-12-02 に実機で実行し、出力に Component の ID と型が出ることを確かめた。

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
| `ReferenceCast`（`IAssetProvider<Material>` から `IChangeable`） | `Reso_45C` | 材質を `IChangeable` にして、`ReflectionProbe` の `ChangesSources` の 2 つ目へ渡す |
| `ReflectionProbe` | `Reso_43E` | `ProbeType` = `OnChanges`、`SkyboxOnly` = true、`ClearFlags` = `Skybox`、`Resolution` 64。`ChangesSources` は `Skybox`（`Reso_420`）と、`ReferenceCast` の `Target` |
| `ReflectionProbeSH2` | `Reso_43A` | `Probe` が `ReflectionProbe`。自身の `AmbientLight` に、プローブから作った球面調和関数を出す（Order0Scale 1.5、Order1Scale 0.5、Order2Scale 0.5） |
| `ValueCopy` | `Reso_46A` | `Source` が `ReflectionProbeSH2` の `AmbientLight`、`Target` が `AmbientLightSH2`（`Reso_434`）の `AmbientLight` |

つまり、有効な skybox の見た目からプローブが描き直され、その球面調和関数が環境光になる。プローブが描き直すのは `ChangesSources` が変わったときなので、skybox の材質やその値を変えると環境光も変わる。`ReflectionProbeSH2` の 3 つのスケールは変えていない。

| メンバー | 前 | 後（skybox の変更に追従） |
|---|---|---|
| AmbientLight の sh0 | r 0.478, g 0.636, b 0.838, a 1.5（Linear） | r 0.112, g 0.164, b 0.277, a 1.5（Linear） |

ブロックアウト後に Exposure を 1.2 にした後の `sh0` は、r 0.337, g 0.492, b 0.830, a 1.5（Linear。2026-12-02 14:30Z の観測）。

### スポーン（Slot `Root/SpawnArea`、`Reso_354`）

スポーン位置は、この Slot の `CommonSpawnArea`（`Reso_35E`）が `CirclePointGenerator`（`Reso_362`、Radius 4）の円内から決める。円の中心はこの Slot の位置。

| 対象 | 前 | 後 |
|---|---|---|
| Slot `SpawnArea` の Position | (0, 0.01, 0) | (0, 1.81, 0) |

ステージの床の上面（1.8 m）の 0.01 m 上。残した光る円盤（`SpawnArea/Visual`）が床から浮かない。回転、Radius（4 m）、`CommonSpawnArea` のほかのメンバーは変えていない。

```
resoloop slot set Reso_354 --position 0,1.81,0 --url <URL>
```

## ブロックアウト後の調整

ブロックアウトの撮影（2026-12-02）で、Exposure 0.4 では灰色の箱がほとんど見分けられなかった（環境光も skybox から作るため暗くなる）。

| 対象 | メンバー | 前 | 後 |
|---|---|---|---|
| `ProceduralSkyMaterial`（`Reso_424`） | Exposure | 0.4 | 1.2 |

```
resoloop component set Reso_424 Exposure 1.2 --url <URL>
```

SkyTint・GroundColor は変えていない。照明を入れる段階で、夜らしい暗さに戻すかどうかを決める。

## 確認

- 実行後に `hierarchy --depth 1 --summary` で、`Ground` と `Light` が無く、ほかの Slot が残っていることを確かめた。
- スポーン位置の実機確認（2026-12-02、ステージの床を置いた後）: スポーンはステージの上だった。各辺と各角では見えない壁に止められ、落ちなかった。
