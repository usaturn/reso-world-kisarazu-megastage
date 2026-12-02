# 看板テクスチャ（`content/megastage/images/signage/`）

木更津メガステージの下段スタンド背の壁の上（半径 113.8 m、高さ 22.4〜30.4 m）に配置する 4 枚の曲面看板（`SignN`・`SignS`・`SignE`・`SignW`）用の LED 看板テクスチャである。Resonite 側では不透明の Unlit 材質として表示する前提のため、アルファは全面 255 とし、文字まわりの発光のにじみ（グロー）を画像内に焼き込んでいる。

## 出力ファイル

| ファイル | 寸法 | 形式 | 対応オブジェクト | 内容 |
| --- | --- | --- | --- | --- |
| `sign-megastage.png` | 2048 × 256（8:1） | PNG / RGBA 8-bit（alpha 全面 255） | `SignN`・`SignS`（64 m × 8 m） | 上段「木更津メガステージ」、下段「KISARAZU MEGA STAGE」 |
| `sign-nova.png` | 1024 × 256（4:1） | PNG / RGBA 8-bit（alpha 全面 255） | `SignE`・`SignW`（32 m × 8 m） | 「N◎VA」の 1 行 |

1 px は 3.125 cm に相当する。画像はそのまま見て左右反転せず読める向きで出力している（看板メッシュの UV が会場中心から見て左から右へ増加する向きに揃えてある）。

## 作り方

- **生成スクリプト**: `blender/signage.py`
- **レンダリング方式**: Blender 5.0.1 の Cycles CPU（正射影カメラ、`samples = 16`、`view_transform = Standard`、`look = None`、`film_transparent = False`）で発光（Emission）シェーダを描画し、Compositor の `Glare` ノード（`Type = Bloom`, `Quality = High`）で発光のにじみを合成している。
- **使用フォント（コンテナ内システムフォントを参照。リポジトリにはコピーしていない）**:
  - 日本語（「木更津メガステージ」）: `/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf`（IPA Pゴシック / IPAPGothic、ライセンス: **IPAフォントライセンスv1.0** / `IPA-1`）。看板としての視認性を高めるため `offset = 0.036` m でわずかに太らせている。
  - 英字（「KISARAZU MEGA STAGE」「N」「V」「A」）: `/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf`（Liberation Sans Bold、ライセンス: **SIL Open Font License 1.1** / `SIL-OFL-1.1`）。
- **`◎` の描き方**:
  - フォントのグリフは使わず、`bmesh` で 96 分割の同心の輪（リング状の平面メッシュ）を 2 つ生成し、2 文字目に配置している。
  - 外径は `N`・`V`・`A` の評価後バウンディングボックスから実測した大文字高さ `cap_h`（約 4.78 m、板の高さの約 59.8%）に揃えている。
  - 外の輪の半径範囲は `[0.375 * cap_h, 0.500 * cap_h]`（太さ `0.125 * cap_h`）、内の輪の半径範囲は `[0.130 * cap_h, 0.250 * cap_h]`（太さ `0.120 * cap_h`）とし、`N`・`V`・`A` の線幅に揃えた上で 2 つの輪の間と中心に明確な暗部を確保している。
- **配色（Emission 設定と仕上がり）**:
  - 下地の板: 暗い紺色のグラデーション（外縁 sRGB `(5, 8, 21)` 〜 中央 sRGB `(9, 15, 34)`、文字の無い板内側のサンプルは sRGB `(6, 9, 22)` 付近）。
  - `sign-megastage.png`:
    - 「木更津メガステージ」: マゼンタ〜ピンク発光（linear `(1.0, 0.18, 0.64)`, strength `2.65`）
    - 「KISARAZU MEGA STAGE」: シアン発光（linear `(0.10, 0.88, 1.0)`, strength `2.35`）
    - 縁取り: 細いシアン発光ライン（linear `(0.06, 0.75, 1.0)`, strength `1.55`）＋四隅のマゼンタ角アクセント（linear `(1.0, 0.14, 0.62)`, strength `2.05`）
  - `sign-nova.png`:
    - 「N」「V」「A」: 白〜シアン発光（linear `(0.64, 0.94, 1.0)`, strength `2.45`）
    - 「◎」（同心円 2 輪）: マゼンタ発光（linear `(1.0, 0.14, 0.60)`, strength `2.70`）
    - 縁取り: 細いマゼンタ発光ライン（linear `(0.95, 0.14, 0.62)`, strength `1.50`）＋四隅のシアン角アクセント（linear `(0.10, 0.86, 1.0)`, strength `2.05`）

## 作り直しのコマンド

studio worktree のルートで実行する（同じ引数で同じ画像を再生成できる）。

```bash
resoloop blender run blender/signage.py \
  --arg=--output-dir --arg=content/megastage/images/signage \
  --json
```
