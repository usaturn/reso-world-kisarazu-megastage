# reso-world-kisarazu-megastage

Resonite のワールド「木更津メガステージ」の制作リポジトリ。夜のライブ会場で、円形のステージを観客と客席が囲み、上空のスクリーン・照明・ドローンの演出を、操作パネルから切り替えられる。宣言（`content/`）と ProtoFlux（`flux/`）から、ResoLoop で実機のワールドへ反映する。

詳しい記録は [制作ガイド](docs/production.md)（各子 Issue の節）と [ワールドの設定の記録](docs/world-setup.md)（宣言の外で変えた設定）にある。このファイルは入口で、手順の詳細はリンク先に書いている。

## 会場の構成

方角は北 = +Z、東 = +X。会場の中心（ステージの中心）が原点。

| もの | 今の配置 | 記録 |
|---|---|---|
| ステージ | 直径 50 m の円形の床（上面 y = 1.8 m）と台。柵・見えない壁は無い。床・台・スロープ・アリーナの床・下段スタンドには素材の分かる繰り返しのテクスチャを貼り、下段スタンドの通路 16 本は細かい階段にした。中央にドラムライザーとバックバンドの楽器・機材 | [円形のステージ（round-stage）](docs/production.md#円形のステージround-stage)、[床と段の質感（surfaces）](docs/production.md#床と段の質感surfaces)、[バックバンドの楽器と機材（backband）](docs/production.md#バックバンドの楽器と機材backband) |
| 落ちたとき | 縁から落ちるとアリーナの床で止まり、南のスロープでステージへ戻れる（利用者が歩いて確かめた。2026-12-03）。アリーナの床（140 m 四方）の外には、見た目の無い衝突判定だけの床（1,400 m 四方）を足した。利用者が歩いて、下段スタンドの前の壁（中心から 70 m）を越えても落ちないことと、そこから南のスロープでステージへ戻れることを確かめた（2026-12-04）。下段スタンドの背の壁（中心から 113.2 m）より外を歩いたかは確かめていない | [アリーナの外の床（finish）](docs/production.md#アリーナの外の床finish)、[仕上げの確認（finish）](docs/production.md#仕上げの確認finish) |
| スポーン | ステージの南、中心 (0, 1.81, −17)・半径 2.5 m の円（宣言の外の設定） | [world-setup.md の「南への移動（2026-12-04）」](docs/world-setup.md#南への移動2026-12-04) |
| ステージの縁と上空 | 床の縁の近くに演出機・フォグマシン・中継カメラ・操作卓、台のすぐ外にサブウーファー 24 台。上空の半径 23.5 m のリングのトラスに、ムービングライト 32 台とラインアレイ 8 台 | [円形のトラスと照明（round-rig）](docs/production.md#円形のトラスと照明round-rig)、[スピーカー（speakers）](docs/production.md#スピーカーspeakers) |
| スクリーン | 中心の上空に曲面のスクリーン 4 枚（画像の面は内向きと外向きの 8 面）。1 周 300 秒で回り、上下の縁の虹色のリングが逆向きに 1 周 15 秒で回る | [円形のスクリーン（round-screens）](docs/production.md#円形のスクリーンround-screens)、[上空のスクリーンの回転（screens-spin）](docs/production.md#上空のスクリーンの回転screens-spin)、[スクリーンの縁の虹色のリング（screens-rim）](docs/production.md#スクリーンの縁の虹色のリングscreens-rim) |
| アリーナと客席 | ロープと支柱の外に観客のカードとペンライト、その上を警備ドローン 16 台が飛ぶ。外側に段々の下段スタンド、その外に上段スタンド・屋根の縁と、木更津湖と街の外景のパノラマ、看板（木更津メガステージ・N◎VA）、夜空 | [アリーナの観客とロープ（round-arena）](docs/production.md#アリーナの観客とロープround-arena)、[警備ドローン（drones）](docs/production.md#警備ドローンdrones)、[遠景のパノラマ・看板・夜空](docs/production.md#遠景のパノラマ看板夜空) |
| 演出パネル | 操作卓のパネルと、持ち運び用のパネル（操作卓のパネルのボタンで出し直せる）。照明のプリセット 8 つ・明るさ・スクリーンの表示（ライブ映像・動画・画像・模様）とカメラ・URL・消音と音量・観客の揺れ・BPM を操作する | [演出の設定値と操作パネル（show-panel）](docs/production.md#演出の設定値と操作パネルshow-panel)、[持ち運び用のパネルの出し直し（panel-respawn）](docs/production.md#持ち運び用のパネルの出し直しpanel-respawn) |

## リポジトリの構成

| 場所 | 中身 |
|---|---|
| `content/` | 宣言。入口は `content/main.json`（所有キー `world-kisarazu-megastage`、root の Slot `KisarazuMegaStage`、撮影用のカメラ）。会場は `content/megastage/` の 7 つ（`stage.json`・`venue.json`・`rig.json`・`props.json`・`screens.json`・`show.json`・`band.json`）に分け、Blender・Meshy から書き出した bundle は `content/megastage/bundles/`、画像は `content/megastage/images/`・`content/megastage/sky/` |
| `flux/` | ProtoFlux のソース（`*.pg`）と manifest `flux/resoloop.flux.json`。モジュールは `Init`・`Lighting`・`ScreenDrive`・`Crowd`・`Drones`・`ScreenSpin`・`PanelRespawn` の 7 つ |
| `scripts/` | `verify.sh`（オフラインの検証）、`meshy.py`（Meshy の生成・取得と予算のガード）、`test_meshy.py`、`bundle_fragment.py`（bundle を include できる断片に変える） |
| `blender/` | Blender のスクリプト（観客のカード・客席・パノラマの円筒・トラス・スクリーンの枠・ロープ・ステージの床・バンドの小物の mesh、看板の画像、Meshy のモデルの取り込みと切り分け）。`.blend` と大きな元素材は `blender/local/`（Git の外） |
| `assets/meshy/` | Meshy の生成する物の一覧 `models.json`、上限 `budget.json`、消費の台帳 `ledger.jsonl`。ダウンロードした glb とテクスチャは `assets/local/meshy/`（Git の外） |
| `docs/` | [制作ガイド](docs/production.md)、[ワールドの設定の記録](docs/world-setup.md)、[常設 studio worktree での制作](docs/studio.md) |

撮影の画像と検証のログは `artifacts/` に置く（Git の外）。`.resoloop/state/`・`.resoloop/flux-state/` は実機と結び付く作業データで、Git に入れず、手で書き換えない。

## 制作の手順

制作は、agent-workspace（AW）に登録した上で、このリポジトリ専用の常設 studio worktree（AW の `.claude/worktrees/studio-resonite-acceptance-world`）で行う。用意と初回の state の結び付けは [常設 studio worktree での制作](docs/studio.md#制作開始)。初期化済みなので `resoloop init` は実行し直さない。state の結び付けと復旧は、[常設 studio worktree での制作](docs/studio.md) と AW の規則に従う。`resoloop diff`・`resoloop apply` は直接実行せず、AW の `studio_worktree.py run` を使う。接続先は `resoloop discover` で探し、セッション名を確かめる（ワールドを開き直すとポートが変わることがある）。

1. **宣言:** `content/main.json`・`content/megastage/*.json` を書き、studio worktree の root で `resoloop validate content/main.json` を通す。Meshy・Blender のモデルは bundle に書き出し、`scripts/bundle_fragment.py` で断片にして include する（[Meshy のモデルの作り方](docs/production.md#meshy-のモデルの作り方)）
2. **diff:** AW の root で、反映の前に範囲を読む。変更が `KisarazuMegaStage` の下だけで、意図したものだけであることを確かめる

   ```bash
   uv run --project tools/devenv --locked python .agents/scripts/studio_worktree.py run \
       --path .claude/worktrees/studio-resonite-acceptance-world \
       --mode diff --apply-file content/main.json -- --url ws://localhost:<ポート>/
   ```

3. **apply:** 同じコマンドの `--mode diff` を `--mode apply` にする。消す物があるときだけ `--prune --yes` を付ける。apply の後にもう一度 diff を取り、0 件を確かめる
4. **deploy（ProtoFlux）:** studio worktree の root で次を実行する。ソースと binding が変わったモジュールだけが置き換わる。ワールドを開き直した後の最初の deploy は、すべてのモジュールを作り直す見込みなので、前後の確かめ方は [作り直された 5 つのモジュール（screens-spin）](docs/production.md#作り直された-5-つのモジュールscreens-spin) を読む。manifest の決まりは [照明の演出（show-lighting）の「ProtoFlux」](docs/production.md#protoflux)

   ```bash
   resoloop flux validate-manifest flux/resoloop.flux.json --json
   resoloop flux check flux/<Module>.pg --project flux --json
   resoloop flux deploy-manifest flux/resoloop.flux.json --url ws://localhost:<ポート>/ --json
   ```

5. **撮影:** `content/main.json` の `cameras` で撮る。画像は `artifacts/` に置き、Git に入れない

   ```bash
   resoloop capture content/main.json --camera <カメラ> --output artifacts/<名前>.jpg --url ws://localhost:<ポート>/
   ```

宣言の外で変えたワールドの設定（skybox・環境光・スポーン・取り除いたテンプレートの Slot・夜空の有効化）は、[ワールドの設定の記録](docs/world-setup.md)の手順で行う。

## Meshy の台帳の見方

API キーは環境変数だけから読む（変数の名前と手順は [Meshy のモデルの作り方](docs/production.md#meshy-のモデルの作り方)）。

- `assets/meshy/budget.json`: `cap` は累計の上限（2,000 クレジット）で、`generate` はこれを超える request を出さない。`target` は目標（1,500）。`max_attempts` は spec ごとの試行の上限（3）
- `assets/meshy/ledger.jsonl`: 1 行が 1 つの記録で、追記だけする（手で直さず、行を消さない）。`spec_id` は `models.json` の `id`、`attempt` は試行の番号、`request` は `preview`（20 クレジット）か `refine`（10 クレジット）、`task_id` は Meshy の task、`status` は `REQUESTING`（送る前）・`CREATED`（受け付けられた）・`SUCCEEDED` など、`estimated_credits` は見込み、`consumed_credits` は Meshy が返した消費（未確定なら null）、`at` は書いた時刻
- 合計の出し方: `spec_id`・`attempt`・`request` の組ごとに最後の行を取り、`consumed_credits` があればその値、無ければ `estimated_credits` を足す（`scripts/meshy.py` の上限の判定と同じ）。`uv run --script scripts/meshy.py plan` は API に接続せずに、この合計と spec ごとの試行の回数を表示する
- 今の合計: 840 クレジット（2026-12-04。56 の request、23 の spec。[Meshy の消費の合計（finish）](docs/production.md#meshy-の消費の合計finish)）

## Claude Code・Antigravity・Codex の分担

利用者が決めた分担（2026-12-02）。制作の計画では、担当を [CC]（Claude Code）・[AG]（Antigravity CLI）・[CX]（Codex）・[U]（利用者）の印で分けた。同じルールを [AGENTS.md](AGENTS.md#作業の分担) に書いている。

| 担当 | 作業 |
|---|---|
| Claude Code（[CC]。メインセッション） | 宣言、Meshy の生成と台帳、Meshy のモデルの Resonite 用への変換（Blender での材質の組み直し・`resoloop blender export`）、ProtoFlux・UIX、実機への反映（`studio_worktree.py run`・deploy）・撮影、文書、Issue・PR。Antigravity・Codex に渡す作業の引き継ぎ資料も書く |
| Antigravity CLI（[AG]） | Blender でのモデル作り（段々の客席・観客のカード・パノラマの円筒・トラス・スクリーンの枠など）と、Blender で描く 2D 画像。`blender/` と、Blender のモデルの bundle を書く |
| Codex（[CX]） | 2D の画像ファイル（観客のアトラス・パノラマの絵・夜空・床のテクスチャなど）のうち、Codex で作ると決めたもの |
| 利用者（[U]） | Resonite のワールドの用意と ResoniteLink の有効化、Antigravity・Codex の起動、実機での歩行・見た目・操作の確認 |

- Meshy は 2D 画像に使わない。Antigravity・Codex は、Meshy の API・実機への反映・push・PR の作成を行わず、引き継ぎ資料で指定されたパスだけを編集・commit する

## 確認の手順

1. **オフライン:** studio worktree の root で `./scripts/verify.sh </dev/null`（`git diff --check`、ignore の対象なのに追跡しているファイルの検査、`resoloop validate`、同梱スキルの同期の検査、`scripts/test_meshy.py`）。通っても、実機の見た目・操作・保存して開き直した後の動きは確かめていない
2. **反映の前の diff:** 上の「制作の手順」の 2。変更が意図した物だけで、`relocate`・`recreate`・`STABLE_COMPONENT_AMBIGUOUS`・`APPLY_ASSET_MIGRATION_UNVERIFIED` が出ないことを確かめる。マイクスタンドをつかんでいる人がいると `relocate` が出るので、apply しない。開き直した後に出る既知の変更と、そのときにエージェントが行うことは [同期と保存後の確認（show-sync）](docs/production.md#開き直した後にエージェントが行うことshow-sync) にある
3. **撮影:** 上の「制作の手順」の 5。各節の「反映と撮影」に、撮ったカメラと所見を書く
4. **利用者の VR の確認:** 利用者がふだん使う VR の環境で、歩行（落ちても戻れる）・見た目・パネルの操作・演出の快適さを確かめる。各節の「利用者に確かめてほしいこと」に項目を書く（例: [アリーナの外の床（finish）の「利用者に確かめてほしいこと（外の床）」](docs/production.md#利用者に確かめてほしいこと外の床)）。2026-12-04 に頼んだ 8 項目と結果は [仕上げの確認（finish）](docs/production.md#仕上げの確認finish) にある。2 人での確認と、10 人が同時に入った状態の負荷は、確かめていない。プリセット「ゆっくりした明滅」は、操作卓で操作しづらいとの答え（確認 7）を受けて光の幕を操作卓から外し、直した後に利用者が操作卓に立って、操作のしやすさと幕の見え方を確かめ直した（回答は「OK」で問題なし）

## 負荷の目安

会場全体の三角形・頂点・材質・テクスチャの推定メモリ・ライト・カメラ・ProtoFlux のノード数は、[資源の合計（finish）](docs/production.md#資源の合計finish) にある（三角形 約 171 万（演出パネルを除く）、テクスチャの推定メモリ 約 671 MiB、ライト 14、カメラ 5、ProtoFlux 2,512 ノード）。三角形とテクスチャの推定メモリは記録と計算から出した値、ライトとカメラは実機で数えた値、ProtoFlux のノードは `resoloop flux build` で数えた値。フレーム時間と人数による負荷は測っていない。利用者がふだんの VR の環境で、照明のプリセット「虹色の追いかけ」と観客の揺れを動かした状態の酔いやすさ・見にくさ・重さを見て、問題なしと答えた（[仕上げの確認（finish）](docs/production.md#仕上げの確認finish) の確認 1）。10 人が同時に入った状態は確かめていない。
