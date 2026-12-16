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

## 2026-12-16 12:00 JST KURI04で既定の自動分解能探索をMTZ生成から分離

[NIKUDANGO-024](https://github.com/kuntaro0524/zoo-hub/pull/13) の方針更新。[PR #7](https://github.com/kuntaro0524/kamo_mycomments/pull/7) の `feature/NIKUDANGO-024-final-mtz` で `893c0aa5bc59f58adb7827071c73bde2e509575f` からコード `f6054a64917055dc4cd1a178d1877fe69bfd81da` へ更新。開始時とコードのコミット直後は未コミット変更なし。GitHubでコードの反映を確認し、記録時点では未マージ。取り込み済み本家は `b4b12bd979886e50a537e28ab78ad13050776205` のまま。

- `kamo.auto_multi_merge` のXSCALE自動分解能探索では常に各段階の統計と `xscale.hkl` で候補を選び、分解能が確定した段階の全クラスター・全runからMTZ変換する。既定ではその後に途中のMTZも生成する。`rescut.final_mtz_only=true` は途中の変換を省く。`kamo.multi_merge` 単独、AIMLESS、分解能固定での既定の変換順は維持する。
- 中間段階のCAD失敗は警告し、最終結果を保持する。分解能を決められなければ `_failed` とし、既定では診断用に変換する。最終MTZがすべて空または欠落なら `_final` を作らず、直接実行では残りの試料を処理してから失敗を返す。読み取れないxtriageログは警告し、そのrunのWilson Bを未算出にする。
- DIALS 3.23.0 / Python 3.11.11。ホスト固有のパスは09:06の項、実行は11:39のコマンド。コード変更前に末尾を `tests/test_auto_multi_merge_failures.py -k 'conversion_after_search and default' --show-capture=no --maxfail=1` とすると、最初の既定設定で `defer_mtz=False` のため1件失敗（終了値1）。変更後に `tests --show-capture=no --maxfail=2` で、以前の入力不足テストの模擬パラメータに `program` がなく2件失敗（終了値1）。実際のPHILに合わせて処理方式と自動分解能設定を補った。
- 最終結果は `114 passed, 67 warnings in 7.80s`（終了値0）。BLEND・CCの直列・並列経路で候補選択、分解能決定、集計と変換順を検査。クラスタリング、反射データ、数値推定、XSCALE、CAD、ジョブは模擬した。kunpyの `check_kamo_env` は作業版で両設定を受理し、稼働版 `cfef2bf` では既定を受理、新設定を拒否した。
- 共通環境と実験データの変更、Slurm投入はなし。次は合意した小規模な実データで旧版、修正版の既定、最終段階のみを比較する。採用反射、MTZの内容、処理時間、複数段階の集計を保持する間のピークメモリは未確認。CAD失敗そのものの原因は引き続き調査する。

## 2026-12-16 11:39 JST KURI04で最終段階だけのMTZ生成を模擬検証

[NIKUDANGO-024](https://github.com/kuntaro0524/zoo-hub/blob/main/docs/work-items/NIKUDANGO-024.md) で、分解能を探す途中のMTZ変換失敗による候補の脱落を防ぐ。`main` の `8bf189db915e456de941db23502a1475650219e5` から `feature/NIKUDANGO-024-final-mtz` を作成。コード `b32c55ae3f7cb4f6b867c5ce1ef13f95b038369b` をコミットし、`git ls-remote` で同じ版を確認した。開始時とコードのコミット後は未コミット変更なし。本記録の作成時点で未マージ。取り込み済み本家は `b4b12bd979886e50a537e28ab78ad13050776205` のまま。

- `kamo.auto_multi_merge` に `rescut.final_mtz_only=true` を指定した場合に限り、XSCALEの統計と `xscale.hkl` で分解能を決め、最終段階で結果のある全クラスターの全runをMTZ変換する。初回で確定してもXSCALEを再実行しない。探索中はWilson Bを未算出とし、最終段階でxtriageの結果を反映する。既定値は `false`。分解能が決まらない場合は変換しない。最終MTZの一部欠落は警告し、空でないMTZが一つもなければ例外にする。
- DIALS 3.23.0 / Python 3.11.11。下の09:06の手順と同じKURI固有の `dials.python` で作業コピーを優先し、リポジトリ直下から次を実行した。

```bash
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$PWD" dials.python -B -c 'import sys,os;sys.path.insert(0,os.getcwd());import pytest;sys.exit(pytest.main(["-p","no:cacheprovider","-q","--tb=short","--disable-warnings"]+sys.argv[1:]))' tests --show-capture=no
```

`62 passed, 67 warnings in 6.54s`（終了値0）。`tests/test_auto_multi_merge_failures.py` で段階の選択、変換、例外処理を模擬。kunpyの投入前確認では、稼働版 `cfef2bf` で新設定を指定すると拒否され、作業コピーで受理された。共通環境、実行中の試験、保存済みデータは変更していない。

実データでの分解能・MTZの内容・所要時間への影響とCADエラーの根因は未確認。次は対象と実行の合意後に、分離したSlurm試験で同じ入力を使い、新設定の有無で候補・分解能・最終MTZを比較する。

## 2026-12-16 09:25 JST KURI04でMTZ変換例外後の保存先を修正

[NIKUDANGO-024](https://github.com/kuntaro0524/zoo-hub/blob/main/docs/work-items/NIKUDANGO-024.md) の追加調査。前項と同じ上流版、DIALS 3.23.0、Python 3.11.11、`fix/KAMO-011-merge-errors`。開始時は [PR #6](https://github.com/kuntaro0524/kamo_mycomments/pull/6) の `46f4145` で作業ツリーに変更なし。修正後のコード `58caa037415bda3ddbc57e30172ba6c957c945aa` はローカルで確認、コミット直後に変更なし。本記録作成時は追加分の公開・マージ前。

- 42クラスターで `result.pkl` が `run_*/ccp4/` に残った。`yamtbx.util.call` は例外時に作業場所が戻らない。外部コマンドの実行場所は `Popen(cwd=...)` で指定し、入出力の確認も同じ場所で行う。MTZ変換で例外が起きたら従来の `merge.log` に加えて標準エラーにも警告を残す。
- 下記コマンドの末尾を `tests/test_auto_multi_merge_failures.py -k cluster_result --show-capture=no` にして修正前に実行。入力欠落・出力欠落・起動失敗の3件で保存先がずれ、正常系1件は通過（終了値1）。修正後は変換失敗の模擬試験も追加し、下記の全件実行で `46 passed, 67 warnings in 6.12s`（終了値0）。先の41件で確認した警告は既存コードの非推奨APIと文字列のエスケープ。
- CADの `Datum less than VRSET_MAGIC` は別の課題。数値の変更や除外は行っていない。変換そのものの復旧は未確認。次は共通関数を使う他の処理への影響と、実データでの出力・欠測の扱いを確認する。稼働版・共有環境・保存済み出力は変更なし。

## 2026-12-16 09:06 JST KURI04での大規模試験に伴う回帰試験

- [KAMO-011](https://github.com/kuntaro0524/zoo-hub/blob/main/docs/work-items/KAMO-011.md) の入力不足と [NIKUDANGO-024](https://github.com/kuntaro0524/zoo-hub/blob/main/docs/work-items/NIKUDANGO-024.md) の異常終了を再現。初期状態は `main` の `90727ea24b7280754c2d53e1340acc0024f23f4f` で変更なし。`fix/KAMO-011-merge-errors` のコードは `b081ddb1f41bf2cf49bf201d805f2225ae59497e`。コードのコミット直後は変更なし。本記録作成時点ではローカルで検証済み、公開・マージは未確認。
- 取り込み済み本家 `b4b12bd979886e50a537e28ab78ad13050776205` は変更なし。KURIの試験環境は DIALS 3.23.0 / Python 3.11.11、実行中のKAMOは `cfef2bf` のまま。作業コピーのモジュールを先に読み込んで検証した。ホスト固有の実行ファイルは `/staff/Common/kuntaro/kamodev/runtimes/dials-3.23.0-kamo-cfef2bf/build/bin/dials.python`。

DIALSとpytestのある環境でリポジトリ直下から実行する。実験データは使わない。

```bash
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$PWD" dials.python -B -c 'import sys,os;sys.path.insert(0,os.getcwd());import pytest;sys.exit(pytest.main(["-p","no:cacheprovider","-q","--tb=short","--disable-warnings"]+sys.argv[1:]))' tests --show-capture=no
```

| 条件 | 結果 |
| --- | --- |
| 修正前に新しい試験を含む2ファイルを実行 | `7 failed, 16 passed`、終了値1。参照なし・再指数付け候補複数・入力0件と1件で `rb` が未定義。参照ありでも入力不足時に不要な処理が走った。ほかにR-measの変換例外、模擬終了値7が0に変わる現象、終了値の記録漏れを再現 |
| コード変更後に上記を実行 | `41 passed, 67 warnings in 6.10s`、終了値0。テストでは選別とマージ本体を模擬し、生成シェルは終了値0・7を返す代替プログラムで確認 |

入力不足は再指数付け前にログへ残す。`sh` では待機終了条件を維持して終了値を別途記録し、全件を待って親に伝える。R-meas欄の `*********` だけを警告付きの欠測値とする。次はPRの確認と、実環境での終了値伝達、下流集計での欠測表示の検証。実ジョブの再投入、共有環境の切り替え、実データでの再検証は未実施。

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
