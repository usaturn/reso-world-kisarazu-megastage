# usaturn/reso-world-kisarazu-megastage の制作ルール

- このリポジトリは 1 作品（`world`）の制作ソースを管理する。用途別の手順は [制作ガイド](docs/production.md) を参照する。Git・Issue・PR の操作は agent-workspace（AW）の規則に従い、Spec・Plan は AW の親 main worktree の `docs_draft/superpowers/` に置く。作品リポジトリに commit しない。
- 制作は AW の登録後、このリポジトリ専用の常設 studio worktree で行う。clone や別の worktree、別セッションの state を使わない。live 作業の前に対象の接続先・セッションと親 Slot を確認する。共有の `Root` 自体を変更・削除せず、対象作品用の Slot だけを管理する。曖昧なら live 作業を始めない。
- `resoloop diff`・`resoloop apply` は直接実行しない。同梱 `resonite-build` の該当手順と `resoloop init` の案内は、AW の `studio_worktree.py run` に読み替える。state の初回の登録と復旧は AW の規則に従う。既存の制作物を再 init しない。
- 同梱スキルは編集せず、選んだ CLI と同じ版を AW の `.agents/projects/resoloop.md`「同梱スキル」の方法でセッションごとに読み込む。同期の衝突を上書き・削除で解消しない。
- ローカルの検証入口は `./scripts/verify.sh`。静的・オフライン検証の成功を実機の見た目・操作・保存再利用の確認としない。

## 作業の分担

利用者が決めた分担（2026-12-02）。自分の担当ではない作業は引き受けない。メインセッションとは、利用者が制作の進行を任せた Claude Code のセッションを指す。

- 2D の画像ファイル（観客の画像、パノラマの絵、夜空、看板のテクスチャなど）は Codex か Blender で作る。Meshy は使わない。Blender で描く画像は Antigravity CLI が作る。画像ごとにどちらで作るかは、その作業の引き継ぎ資料で決める。
- Meshy で生成したモデルを Resonite 用に変換する作業（Blender での材質の組み直し、寸法と原点の調整、`resoloop blender export`）は、メインセッションのエージェントが行う。メインセッションは、この作業をサブエージェントに任せてよい。Antigravity CLI と Codex には渡さない。
- Blender でモデルを作る作業（段々の客席、観客のカード、パノラマの円筒、トラス、スクリーンの枠など）は Antigravity CLI が行う。
- Antigravity CLI と Codex は、メインセッションが AW の `tmp/docs_draft/claude_handoffs/` に書いた引き継ぎ資料に従う。編集と commit は資料で指定したパスだけにする。Meshy の API（`scripts/meshy.py`）、実機への反映（`studio_worktree.py run`）、push、PR の作成は使わない。これらはメインセッションが行う。
