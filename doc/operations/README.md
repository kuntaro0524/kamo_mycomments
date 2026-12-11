# 運用・バージョン記録

作業ごとの実務記録と、別環境で再開するための入口。

ZOOおよび関連ツール群の作業を開始または再開するときは、repository固有の確認より先にcross-repository architectureの正本である`zoo-hub/START_HERE.md`を読んでください。

```text
git@github.com:kuntaro0524/zoo-hub.git
```

## 現在の版

| 項目 | 値 |
| --- | --- |
| 統合コード commit | `eb00c8928dc23abc9a74bffd026c3959b55ab121`（KAMO-002・004・005・006・007・009を含む） |
| 作業 branch | `main`および`integration/upstream-20260911`（2026-12-11時点で同じcommit） |
| 現在の実体・記録 HEAD | `eb00c89`（本記録更新commit前。再開時は `git log -1` を正とする） |
| 統合前 Fork | 662864d474c87d67e351c3599e44a57debc86239 |
| 取り込み済み本家 | b4b12bd979886e50a537e28ab78ad13050776205 |
| 元 Fork の退避 branch | archive/fork-before-upstream-20260911 |
| 検証ホスト | robo04 / Ubuntu 22.04.5、kuri04・kuri05・kuri-c09 / Ubuntu 24.04.4、x86_64 |
| 検証環境 | DIALS 3.23.0-g7aff524e7-release / Python 3.11.11（robo04私有版、kuri共有版） |
| 段階 | forkの`main`へ統合済み。kuri共有runtimeは未更新。XDS 2026/06基本起動確認済み、H5ToXds不合格、実データ baseline未確立 |
| 公開状態 | `main`と`integration/upstream-20260911`が`eb00c89`で一致することをremoteで確認済み（2026-12-11） |

統合前後の commit は Git merge の両親としても保持されている。
将来この表を更新しても、その時点の値は Git 履歴に残る。

## 2026-12-11 履歴整理とmainへの統合

- `integration/upstream-20260911`と関連feature branchのcommit messageから、`Co-Authored-By: Claude ...`の署名行10件を除いた。コード・試験・文書のtreeは、対象8 branchすべてで書き換え前後が一致することを確認した。
- 関連単体試験39件が成功した。既存の非推奨APIに関するwarning 61件は残る。
- 書き換え後の`integration/upstream-20260911`を`eb00c89`としてpushし、forkの`main`を同じcommitへfast-forwardした。
- 書き換え前の完全な履歴は、全16 refを含むGit bundle `~/Staff/kuntaro/kamo-history-backup-20261211.bundle`へ保全した。`git bundle verify`で正常と確認し、SHA-256は`7b7327aa11b2a87b5f39e27320efe70524ba9f489b9cc4936cc9977a30766a7d`。一時的に作った公開backup branchは、非公開bundleの検証後に削除した。
- 共有runtime、試験版runtime、実験データ、処理結果は変更していない。

主なSHAの対応:

| 内容 | 書き換え前 | 書き換え後 |
| --- | --- | --- |
| KAMO-002 feature先頭 | `ea558f1` | `2442928` |
| KAMO-004 | `3525b3f` | `e53f255` |
| KAMO-005 | `4488855` | `317d7ed` |
| KAMO-006 feature先頭 | `b0c9d98` | `bdbc865` |
| KAMO-007 feature先頭 | `6a6bcb4` | `9645dbf` |
| KAMO-007 統合commit | `457c10d` | `ee1b5fb` |
| KAMO-009 feature先頭 | `5c64bf3` | `118f04a` |
| KAMO-009 統合commit | `bdeb5ae` | `668ede6` |
| KAMO-006 統合commit・旧統合branch先頭 | `0beb21b` | `eb00c89` |

## 記録一覧

- [robo04 初期調査](robo04-survey-20260911.md)（統合前の観測）
- [Fork と本家の比較](fork-upstream-survey-20260911.md)（統合前の調査）
- [統合手順・検証結果](../upstream-integration-20260911.md)
- [実務記録 2026-09-11](worklog-20260911.md)
- [別環境での再開手順](startup.md)
- [独立 runtime 構築・検証](runtime-20260911.md)
- [クラスタ・module 環境の調査と起動設計](cluster-environment-design.md)（設計時点の記録。実機結果は後続記録）
- [kuri04 接続引き継ぎ情報](kuri04-connection-20260911.md)（接続直後の記録。調査前状態）
- [kuri04 OS・共有パス・Slurm 初期調査](kuri04-environment-survey-20260911.md)
- [kuri partition 代表ノード調査](kuri-node-survey-20260911.md)
- [kuri Ubuntu 共有 DIALS/KAMO runtime 構築](kuri-shared-runtime-20260911.md)
- [XDS / XSCALE 実体調査と移植方針](xds-xscale-portability-20260911.md)
- [Kay 特殊 build の個人利用方針](xds-kay-personal-use-20260911.md)
- [由来未確認データの試験・追加処理停止記録](smoke100-20260911.md)（baseline 不採用）
- [次回再開用 handoff](handoff-20260911.md)
- [GitHub push 記録](push-20260911.md)
- [installation check の保存ログ](evidence/20260911-installation.txt)

各記録には対象コード commit を記載し、記録そのものの版は Git commit で管理する。
