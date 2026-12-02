# ワールド制作

`content/main.json` はこの作品が所有するシーン root（`KisarazuMegaStage`、所有キー `world-kisarazu-megastage`）と、その中に追加する Slot や Component の宣言。共有の `Root` は親候補であって変更対象ではない。床・壁・移動範囲・見通しや照明は制作時に用意し、実機で通行と視点を確認する。保存して開き直したときの確認は Git の記録とは別に行う。

[共通の制作手順](studio.md) に従い、登録・常設 studio worktree・オフライン検証を済ませる。実機に適用した場合は再観測し、上記の移動と保存後の再オープンを確認する。

## 木更津メガステージ（ブロックアウト）

方角は北 = +Z、東 = +X。会場の中心（ステージの中心）が原点で、ステージの床の上面は y = 1.8 m。

- `content/megastage/stage.json`: 75 m x 75 m の床（歩ける）、低い柵（見た目）、高さ 2.5 m の見えない壁（衝突だけ）、バリケード帯（見た目）。
- `content/megastage/venue.json`: 灰色の箱による仮の会場。アリーナの観客の範囲、下段スタンド、上段スタンド、屋根の縁（r 170 m）、トラスとセンターハングビジョンの仮の箱、遠景の欠けを見る目印の板（r 170 m は赤、r 600 m は青）。
- 撮影のカメラは `content/main.json` の `cameras`（`center`・`edge-*`・`corner-*`・`overhead`）。撮影は `resoloop capture content/main.json --camera <名前> --output artifacts/blockout-<名前>.jpg`。
- 実機の反映は `.agents/scripts/studio_worktree.py run`（`--mode diff|apply`）だけで行う。新しい所有キーの初回の apply の前に `bind-state --initial` を使う。

遠景の確認（2026-12-02）: r 600 m の目印（青）は、ステージの中心とステージの縁・角のどのカメラからも欠けずに写った。外景の半径は初期値の 600 m 以上のままにする（縮めない）。確認した位置は y = 3.4 m（目の高さ）と上空 120 m までで、それより高い位置や遠い位置は見ていない。

スポーンの位置、skybox、取り除いたテンプレートの Slot は宣言の管理の外にある。記録は [world-setup.md](world-setup.md)。
