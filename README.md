# reso-world-kisarazu-megastage

Resonite の `world` 制作用リポジトリ。いまは「木更津メガステージ」（ライブ会場のワールド）を作っている。宣言の入口は `content/main.json`（ステージと会場は `content/megastage/` に分けている）、ProtoFlux のソースと manifest は `flux/` にある。

agent-workspace に登録してから、そのリポジトリ専用の常設 studio worktree で制作する。登録、同梱スキルの読み込み、制作開始は [制作ガイド](docs/production.md) を参照する。すでに初期化済みのため `resoloop init` は実行し直さない。ワールドの設定の変更の記録は [world-setup.md](docs/world-setup.md)。

オフライン検証: `./scripts/verify.sh`。実機での動作と保存後の確認は別に行う。
