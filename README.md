# AIJobController

## はじめて利用する方へ — 公開ガイド

このリポジトリは**Pythonの判定ロジックと試作デモ**を公開しています。実プロジェクトのPrivate正本を自動更新する完成済みサービスではありません。

1. [導入ガイド](docs/setup-guide.md) — アカウント不要のデモから開始
2. [キッカーのサンプル](examples/JobController_Kicker.txt) と [使い方](docs/setup-guide.md#kicker) — チャットから命令を渡す手順
3. [開始・再開・終了syncの汎用サンプル](examples/sync.md) — AIとジョブコンの責務分担
4. [実行環境の選び方](docs/execution-environments.md) — GitHub Actions、Google Cloud、Drive、ChatGPTの違い
5. [認証・アクセス権の設計](docs/access-permissions.md) — GitHub App、OIDC、最小権限と安全確認

**公開上の注意**：既存の `.github/workflows/*sync*preflight.yml` は作者の試験環境向けで、汎用テンプレートではありません。Privateコード・本文・秘密鍵を公開CIへ持ち込まないでください。読取専用のジョブ実行成功と、正本の保存・再検証完了は別の状態です。

## AIJobControllerとは

AIとソフトウェアを共同開発していると、チャットを切り替えた際に「前回どこまで確認したか」「次は何をするか」が曖昧になることがあります。AIJobControllerは、**確認済み・未確認・次回の作業**を引継ぎとして扱い、開始時の版照合、終了時の保存前判定、保存後の再照合を行うPythonの試作です。

**AIが判断を増やすのではなく、ジョブコンが手順と停止判定を担当する**設計です。AIは起動と結果報告を担当し、利用者が承認・アクセス権を管理します。

## 何ができるか

| 項目 | 現状 |
| --- | --- |
| 引継ぎの開始・終了・競合停止 | 認証不要のメモリ内デモで確認可能 |
| GitHub Actions上の公開デモ | [実行例（PASS）](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52054297628) |
| GitHub Appによる限定的なAPIアクセス | 作者の試験環境で一部検証済み |
| Private正本を含む本番終了syncの自動完走 | **未統合・未検証** |

## まず試す（アカウント・秘密鍵不要）

Python 3.10以上でリポジトリのルートから実行します。

```sh
python demo.py
python demo.py --conflict
python -m unittest -v
```

### 引継ぎの入力漏れを防ぎ、AIに渡す情報量を減らす

[短縮表示と引継ぎ生成の例](examples/sync.md#summary) では、架空の版を使って実装履歴の生成、変更件数の集計、判定結果の短縮表示を試せます。既存のデモは従来どおり動作します。利用量の削減幅は実行環境や入力によって変わります。

### 日本語の命令を試す

キッカーは、AIに「どのジョブを起動し、どこで止まって報告するか」を伝えるテキストです。[サンプル](examples/JobController_Kicker.txt)の添付だけでは実行されません。まずは次のコマンドで判定例を試せます。

```sh
python demo.py 開始sync
python demo.py 再開sync
python demo.py 終了sync
```

開始と再開は `DEMO READY`、終了は `DEMO ACTION_REQUIRED` を表示します。これはエラーがないと仮定した判定例です。外部接続や保存は行いません。

Python からは `assess("開始sync", errors)` のように、命令と検証で得たエラーのタプルを渡せます。開始・再開は `start`、終了は `end` と同じ判定です。空白なし、半角空白1つ、全角空白1つに対応し、空白を含む場合は `python demo.py "開始 sync"` のように引用符で囲みます。`sync` 単独や複数の命令は拒否します。

### 通常デモの表示例

```text
READY 並び順を確認
PREPARED
COMPLETE
READY 0件の表示を確認
```

競合デモは `STOP RECORD_CHANGED` で停止します。これは**メモリ内の模擬保存**であり、Private正本を更新しません。

GitHub上で試す場合は [読取専用Workflow](.github/workflows/example-readonly.yml) と [導入ガイド](docs/setup-guide.md) を参照してください。

## 意見をいただきたい点

- 「AIとの開発を再開する際の引継ぎ」という課題設定は伝わるか。
- AI・ジョブコン・利用者の責務分担は妥当か。
- 初めて利用する人に不足している説明や、危険な設定例はないか。

感想・改善案は [GitHub Issues](https://github.com/kashiwagi700-dev/AIJobController/issues) で受け付けます。GitHubアカウントがなくても、公開ページの閲覧は可能です。

## 開始と終了の判定

| 処理 | 照合するもの | 成功時 |
| --- | --- | --- |
| `start` | 引継ぎに記録した開発版と実際の開発版 | 開始時点の記録を返す |
| `prepare_end` | 開始時と現在の文書、変更確認の結果、更新案と開発版 | 保存条件となる旧版と更新案を返す |
| `verify_end` | 保存応答の版、再取得した文書全体、最新の開発版 | `COMPLETE` を返す |

## 公開部分と非公開部分

公開するのは判定処理、架空データのデモ、テストです。デモ内の保存はメモリ上で行い、終了すると消えます。

実プロジェクトでは、非公開側が正本の取得、変更履歴の調査、本人の承認確認、保存、再取得を担当します。保存先で旧版を条件に更新し、競合時は停止してください。`reviewed=True` は呼出側の申告であり、認証やアクセス制御の機能はありません。

デモとは別に、GitHub Actionsで試験ブランチへの書込を実証していますが、実際の引継ぎや正本の更新は未統合です。秘密鍵・非公開本文をコードやログに残さないでください。

## 開発記録

この節を汎用ジョブコンの開発経緯・進捗・実証結果の正本とする。利用者固有の設定、試験対象、実行記録は各利用者が非公開で管理する。

**2026-12-27 進捗｜T16とT17の公開スモーク試験PASS。次は実運用統合、T13〜T15の異常系・安全性。**

[手動実行 t09-t12.yml](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52044993235) で、公開・非公開各1件の一時ブランチ上で試験データを作成・取得・更新・再照合し、後処理まで成功。対象の正本は変更していない。

2026-12-27 T16: GPTのGitHubコネクタから `.jobcon/trigger.txt` を作成（commit `6bef4d2`）→ `.github/workflows/t16-gpt-trigger.yml` のpush起動→実行ID `52045661187` をGPTが取得→ジョブ・ログを再取得。8単体テストとデモがPASS、実行ID・コミットSHA一致、job conclusion=success。利用者の手動起動なし。これは公開側のスモーク試験であり、Private正本取得・保存・終了syncへの自動統合ではない。起動は専用dispatch APIではなくGitHubのファイル書込を利用し、現行の試験用トリガーは初回作成方式。繰返し起動・重複防止・認証失敗時・ログ機密の検証は未実施。T13〜T15、T17のトークン新規発行・重複防止、T18を継続管理する。

2026-12-27 T17部分確認: `.jobcon/trigger.txt` をGPTからSHA条件付きで更新（commit `9482c17`）し、2回目のpush起動 [run 52046055615](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52046055615) がsuccess。手動起動なしで繰返し起動できた。ただしこの公開スモークWorkflowはGitHub Appトークンを発行せず、正本への書込も行わないため、T17の新規トークン取得と重複書込防止は未実証。

### 目的と責務

チャットやモデルが変わっても、利用者が前回の合意を覚えていなくても、確認済み事項・未確認事項・次の作業を復元できるようにする。日常の定型処理は手動操作なしで完了することを目指す。

- GPT は起動指示と結果受領を担当する。
- ジョブコンは処理順序、版の照合、異常停止、結果の生成を担当する。
- 利用者側はジョブ定義、認証、アクセス権、保存先、承認条件を管理する。判断を要する方針変更は利用者に相談する。

### 工程A・Bの経緯

1. **工程A完了**。開始・終了、正本照合、権限確認、保存前後の判定を棚卸しした。以後は変更箇所を確認する。全呼出経路と動的依存の網羅検証は対象外。
2. **工程Bの切り出し**。初版 `630160a` から共通判定の分離を進めた。`job_controller.py` の `assess` は開始時に `READY` または `DIFF_STOP`、終了時に `ACTION_REQUIRED`、`DIFF_REVIEW_REQUIRED`、`STOP` を返す。不正な入力は `Stop`。終了時の判定は保存完了を意味しない。
3. `verify_advance` は取得済みの祖先関係の証跡、`verify_document` は保存応答と再取得本文を照合する。どちらも外部通信や書込認可は行わない。利用者側で `assess` を任意に呼び出す接続口を試作した。既定経路の切替と統合試験は未完了。
4. **試験結果**。`1f215e8` の `test_job_controller.py` はローカルで8件成功。別の模擬通信試験では2件の読取成功と、取得拒否・空の認証データ・2件目の取得失敗・本文破損の4条件で停止を確認。この模擬試験後、別途Pythonで実通信試験を行った。
5. **認証方針**。手動で発行する短期PAT案から、実行ごとに短期トークンを取得するGitHub App方式に変更した。接続先への権限と実行場所を分けて検討する。利用者の承認により、公開Workflowの実行時にActions Secret `JOBCON_APP_PRIVATE_KEY` を使って署名する方式を採用した。DriveのOIDC読取試験とは独立し、GitHub認証にDriveやApps Scriptは不要。

### ジョブコン全工程の実現性調査

| ID | 工程 | 確認状況 |
|---|---|---|
| 00 | 実行環境 | 公開ActionsでDrive読取とGitHub読み書きを別々に実証 |
| 00-1 | アクセス権 | 下記T01〜T03 |
| 00-2 | 永続性・再現性 | セッション切替後は未実証 |
| 00-3 | Python環境 | ローカルと公開Actionsで確認 |
| 00-4 | 非公開リポジトリの読み書き | 公開Actionsから公開・非公開各1件の試験データを読み書き成功 |
| 00-4a | Drive資産取得 | 試験用JSONの内容一致を確認 |
| 00-4b | WorkflowからDrive認証 | 手動起動のWorkflowでOIDC認証成功 |
| 00-4c | GitHub認証 | ActionsでApp署名・短期トークン発行成功 |
| 00-4d | 読取 | Actionsで2件成功 |
| 00-4e | 書込 | Actionsで両試験ブランチへの作成・更新成功 |
| 00-4f | 再取得・一致確認 | Actionsで両方の本文・版が一致 |
| 00-4g | 一時情報破棄 | 正常時の試験ブランチ削除とトークン失効を確認 |
| 01 | GPTから起動 | 公開側push起動のスモーク試験PASS。実運用統合は未完了 |
| 02 | Python実行 | ローカルと公開Actionsで確認 |
| 03 | ジョブ定義読込 | 未統合 |
| 04 | 公開版取得 | 取得確認済み |
| 04-1 | 固定版取得 | 成功 |
| 04-2 | 同一性 | 同じ版で2回一致 |
| 05 | 汎用ジョブコン組込 | 任意の判定呼出しまで |
| 06 | 正本取得 | 模擬のみ |
| 07 | 差分・整合性判定 | 共通判定を実装 |
| 08 | 書込前検証・承認確認 | 利用者側との統合が必要 |
| 08-1 | 終了承認・引継ぎ情報 | 入力仕様あり |
| 09 | 正本書込 | 未実証 |
| 09-1 | 書込障害復旧 | 未実証 |
| 10 | 再取得・保存結果照合 | 試験ファイルで実証済み。実運用は未確認 |
| 11 | ステータス返却 | GPTがrun ID・job・ログを取得しPASS確認。実運用の状態返却は未統合 |
| 12 | 無料運用 | 追加費用は未確定 |
| 13 | 機密情報保護 | 鍵はActions Secretから実行時のみ受け渡す。公開ログ等の網羅確認はT14 |

### 00-4 アクセストークン実証ミッション

Driveは秘密を含まない設定の受渡しに使う案。発行済みトークンをDriveに保管しない。Google認証とGitHub認証は個別に確認する。

| ID | 合格条件 | 状況 |
|---|---|---|
| T01 | GitHub Appによる自動発行を選定 | 方針確定 |
| T02 | 対象2件、Contents読取・書込に限定 | 対象2件で確認済み |
| T03 | 利用者専用Appを登録・インストールし対象と権限を照合 | 登録・インストール・対象と権限の照合成功 |
| T04 | 署名方式と費用を確認 | Pythonで署名成功。後に利用者承認でActions内署名を採用。費用未確認 |
| T05 | OIDC連携とDrive設定ファイルへの読取権限を確認 | 試験用JSONの閲覧に限定して設定済み |
| T06 | 起動元を限定した検証Workflowと実行規則・ログ保護を照合 | 手動起動の読取試験を設置。ログ保護の網羅検証はT14 |
| T07 | Google認証後にDriveの試験設定を取得 | [実行 #1](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52042735938) 成功。SHA-256一致 |
| T08 | 署名済みJWTで有効期間1時間のインストールアクセストークンを要求 | [t08-app.yml](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52044493348) 成功 |
| T09 | 発行先・有効期限・対象・権限を照合し不一致なら停止 | Actionsで対象2件・所有者・権限・残存時間を照合成功。異常系はT13 |
| T10 | 専用試験ファイルと版を取得 | Actionsで両方の試験ファイルを作成し本文・版を取得成功 |
| T11 | 取得版を条件に試験ファイルだけ更新 | Actionsで両方とも取得したSHAを指定して更新成功 |
| T12 | 再取得した本文・版を保存応答と照合 | Actionsで両方とも送信本文と保存応答のSHAに再取得結果が一致 |
| T13 | 無効・期限切れ・権限不足・版競合で停止。応答不明時は再取得し自動再送しない | 未実証 |
| T14 | ログ・例外・成果物に秘密情報や非公開本文を残さない | 未実証 |
| T15 | 成否を問わず短期トークンの失効処理と一時情報の破棄を行う | Actionsで正常時の両試験ブランチ削除・削除確認とトークン失効に成功。異常時は未実証 |
| T16 | 実行IDと結果をGPTへ返す | [run 52045661187](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52045661187) PASS。公開側の起動・結果取得のみ。実運用は未統合 |
| T17 | 再実行時に自動で新しいトークンを取得し重複書込を防ぐ | GPTから2回目の自動起動 [run 52046055615](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52046055615) PASS。トークン新規取得・重複防止は未実証 |
| T18 | 後処理を確認し、公開可能な合否・未確認事項・再開点をここに記録 | T12時点の中間記録済み。最終確認は未実施 |

## テスト

```sh
python -m unittest -v
```

2026-12-27 開始sync読取プレフライト: GPTが `.jobcon/start-trigger.txt` を作成し、[run 52046158122](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52046158122) を自動起動。GitHub App短期トークン発行PASS、Private `ContextEngine` の4正本読取PASS、handoff存在確認PASS。`START_SYNC STOP REFERENCE_ACCESS_INCOMPLETE` で安全停止。登録参照先（RelationshipMemory、FreeCAD_Plant_Concept、FreeCAD_Plant）を現在のApp選択リポジトリ2件では網羅できない。権限追加は未承認・未実施。正本の書込なし。次工程は利用者の明示承認後のApp対象追加、再実行、SHA照合の判定確認。READY未達。

2026-12-27 開始sync再試験: 利用者がGitHub Appの対象にRelationshipMemory・FreeCAD_Plant_Concept・FreeCAD_Plantを追加後、GPTからSHA条件付きで `.jobcon/start-trigger.txt` を更新（commit `6288fdf`）、[run 52046625580](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52046625580) がsuccess。ログで `START_SYNC CANONICAL_READ PASS`、`HANDOFF_PRESENT PASS`、`REFERENCES_MATCH PASS`、`READY` を確認。GitHub App読取権限でPrivate ContextEngineの4文書と参照3件のSHA/HEADを照合。公開ログにPrivate本文なし。これは開始syncの読取・照合プレフライトのREADYであり、次回再開点の詳細返却や既存sync_controller.pyとの完全統合を意味しない。終了syncの書込処理は未実装・未実行。

2026-12-27 開始sync引継ぎ検証: Workflow `start-sync-preflight.yml` に最新handoffの必須項目・開発commit一致チェックを追加し、公開ログには日付・キー・confirmed/unverified/nextのSHA256のみ出力。[run 52046817047](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52046817047) success、`HANDOFF_DATE 2026-12-25`、`REFERENCES_MATCH PASS`、`READY`。正本本文のGPT返却は現状GitHubコネクタでの別途読取が必要で、ジョブコンからの安全な本文受渡しは未統合。終了sync書込未実装。

2026-12-27 終了sync保存前プレフライト試作: `.github/workflows/end-sync-preflight.yml` を公開側に追加し、GPTのpush起動 [run 52046965021](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52046965021) success。GitHub App読取トークンでPrivate正本・参照を取得し `CANONICAL_READ PASS`、`DEVELOPMENT_UNCHANGED`、`REFERENCES_OBSERVED PASS`、`PREWRITE_REVIEW_REQUIRED`。これは保存承認ではなく、書込なしの観測試験。実際の差分の祖先検証、変更内容レビュー、prewrite_gate統合、対象ごとの条件付き書込、保存後再取得、最終COMPLETEは未実装・未実証。終了syncの正式完了とは呼ばない。

2026-12-27 終了sync保存経路の共通安全機構: 既存Private `ContextEngine` の `prewrite_gate.authorize/guarded_write`、`sync_controller.prepare_document/verify_document/prepare_end/verify_end` を確認。既存正本の書込規則は connector のみ許可、公開ActionsでPrivate正本の書込を実行しない。Public `AIJobController/job_controller.py` に外部ゲートcallback・単回書込・保存後読取・照合を扱う `guarded_document_update` を追加。模擬データで許可時1回書込、拒否時0回、書込結果不明時自動再送0回、本文不一致STOP、受領照合不一致STOPを含む計13単体テストが [run 52047120407](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52047120407) でPASS。Public共通機構とPrivate既存ゲートの実配線、実データ差分レビュー、承認付き書込、再取得・最終COMPLETEは未実装・未検証。テスト成功を正式終了syncの成功とみなさない。

2026-12-27 終了syncのコネクタ接続アダプター試作: Public `connector_bridge.py` に、Private側既存 `sync_controller.prepare_document` / `verify_document` を外部callbackとして利用する `execute_prepared_document` を追加。canonical gate拒否、更新対象変更、書込応答不明、保存後不一致、応答欠落を含む公開側計19件の単体テストが [run 52047267371](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52047267371) でPASS。アダプターは1回の文書書込後に `DOCUMENT_VERIFIED` までを返す。`COMPLETE` は返さず、Private側 `prepare_end` / `verify_end` による台帳最終保存と全参照再照合が別途必要。Private側への実配線、実データを用いた承認付き保存は未実装・未検証。Private本文・秘密鍵はPublic CIに渡していない。

2026-12-27 終了sync最終台帳接続アダプター: `connector_bridge.execute_final_registry` に、Private既存 `sync_controller.prepare_end` / `verify_end` をcallbackで呼ぶ最終更新・全snapshot再取得経路を追加。更新有無の双方で再照合、書込応答不明時の再送禁止、STOP結果のCOMPLETE拒否を含む公開側26件の模擬単体テストが [run 52047395243](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52047395243) でPASS。公開側アダプターの模擬COMPLETEであり、Private実正本の終了sync COMPLETEではない。Privateコネクタでの実呼出し・本人承認済み実差分の書込・再取得は未実施。Private本文と秘密情報は公開CIへ投入していない。

## 2026-12-27 現在位置・本番移行の引継ぎ

本人指示により、この時点の進捗をAIJobControllerの既存READMEに確定記録する。模擬テストの追加を目的化せず、次の工程は**認証済みGitHubコネクタによる本番の終了sync**。本番実行は正本 `ContextEngine/main/sync.md` のジョブコン起動、最新正本・参照・実HEADの再取得、Git祖先関係・実変更・承認範囲の確認、既存 `prewrite_gate.py` と `sync_controller.py` の書込前判定、対象文書のSHA条件付き単回更新、再取得・全参照照合、`verify_end` の `COMPLETE` 確認まで一連で実施する。正常な開発HEAD進行を旧登録SHAとの差だけで拒否しない。失敗時は原因調査・修復・再検証を行い、書込結果不明時は盲目的に再送しない。Private正本の内容や秘密情報を公開CIへ転送せず、Private Actionsを起動しない。

**確認済み**: 開始sync読取・照合 run 52046817047 PASS、終了sync読取専用プレフライト run 52046965021 PASS。公開側共通安全機構・connector_bridge の模擬26件 run 52047395243 PASS。公開側アダプター実装コミット `8e66eeb`、単体試験コミット `4af25a9`。本READMEの更新前は `c5437a8`。

**未確認・未完了**: Private実正本を用いた本番コネクタ接続、実差分の書込前ゲート判定、承認済みPrivate文書の条件付き書込、保存後の全参照再取得と正式 `COMPLETE`。公開側模擬テストの `COMPLETE` を本番完了と混同しない。Private正本への書込は別途明示的な対象・内容・承認確認を必要とする。今回のREADME更新はPublic AIJobControllerのみであり、終了sync実行を意味しない。

**次回再開点**: まず本番終了syncの最新観測を取得し、実際に更新が必要な正本と差分を提示する。書込許可が揃えば承認済み対象のみ更新し、全参照を再取得して `COMPLETE` まで検証する。不要な補助台帳を増やさず、既存READMEとPrivate正本をそれぞれの責務で更新する。

### 2026-12-27 「終了 sync」実行記録（本番観測・書込未実施）

本人の終了指示を受け、AIJobController `.jobcon/end-trigger.txt` をSHA条件付きで更新してジョブコンを最優先起動（trigger commit `2bf0efeb45bf168860cf28e0b6c36d94620395a2`）。[read-only preflight run 52048115347](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52048115347) は `success`。ログの実行結果は `CANONICAL_READ PASS`、`HANDOFF_PRESENT PASS`、`DEVELOPMENT_UNCHANGED`、`REFERENCES_OBSERVED PASS`、`HANDOFF_DATE 2026-12-25`、`HANDOFF_KEY current_handoff_2026_12_25`、`PREWRITE_REVIEW_REQUIRED`。GitHubコネクタによる個別実取得でも、ContextEngine登録のRelationship blob `e8bd968`、Concept blob `3c61db8` が一致。FreeCAD_Plant開発ブランチの比較は登録 `a390488` 対実HEAD `a390488`、ahead 0 / behind 0、差分なし。ContextEngineの `rules/context.md` blob `6d57958` も台帳のrule_blobと一致。

この区間の実装・単体検証はPublic AIJobControllerのみで、26件の模擬テストPASS（run 52047395243）。本人の本番移行指示と、正式な終了syncの本番完了は区別する。今回Private正本は未更新。現行の終了ジョブは読取専用であり、Private既存 `sync_controller.prepare_end/verify_end` を使った認証済みconnectorの正式終了判定は未実行。したがって **本番終了syncは `PREWRITE_REVIEW_REQUIRED`（未完了）**、`COMPLETE` を宣言しない。

次回再開点: Public側 `connector_bridge` とPrivate側 `sync_controller` の実接続を認証済みconnector経路で行い、本人承認済み対象・差分を確定。必要な正本だけ条件付きで保存し、全参照を再取得して `verify_end` の `COMPLETE` を確認する。既存FreeCAD_PlantのS1/S2引継ぎ `current_handoff_2026_12_25` は維持。Private Actions・Private資産の公開CI転送は禁止。

### 2026-12-27 本番「終了 sync」再実行

本人の明示指示によりジョブコン起動（trigger `44bf49fac2b56f9c5faf397ef63382cb9e731112`）。[run 52048269865](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52048269865) の read-only preflight は success。認証済みGitHubコネクタでContextEngine/mainのREADME・rules/context.md・sync.md・projects/freecad_plant.jsonを再取得。規則SHA一致、Relationship/Conceptのblob一致、FreeCAD_Plant開発HEADは登録 `a390488` と実HEAD一致（ahead 0 / behind 0）。FreeCAD_Plant側に同期すべき新規変更なし。Private正本への書込なし。

**重要**: 既存本番 `sync_controller.prepare_end/verify_end` の実呼出しと正式 `COMPLETE` は今回も未実施。read-only workflow successは正式な終了sync完走の証拠ではない。次回は公開側プレフライトを再度繰り返すのではなく、Private connector経路で既存本番最終判定を実行する。書込が不要なら no-op の `prepare_end` / `verify_end` により全参照の再照合を完了させる。書込が必要なら事前承認とSHA条件付き単回保存を要する。

### 2026-12-27 出戻り防止の実装棚卸し

Public `job_controller.py`、`connector_bridge.py`、`test_job_controller.py`、`end-sync-preflight.yml` と、Private `ContextEngine/main/sync_controller.py`、`prewrite_gate.py` の実コードを照合。既存の最終判定はPrivate側 `prepare_end` / `verify_end` が正本で、Publicアダプターはcallbackのみを持つ。現行Public Actionsは認証付き**読取専用**で、Private canonical Python関数を実行しない。Public CIへのPrivateソース転送は禁止。したがって、同じread-only workflowの再実行だけでは正式COMPLETEにならない。実装と実行境界の未接続が根本原因であり、模擬callbackテスト追加では解消しない。

既存 `end-sync-preflight.yml` でConcept/RelationshipのSHA差分や開発HEAD差分を出力するだけでsuccess扱いする問題を修正。差分時はSTOP、正常読取時も `COMPLETE NOT_REACHED_READ_ONLY` を明示（commit `54b5bc3`）。検証トリガー `1446aa3`、[run 52048497968](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52048497968) を起動。再取得したジョブ `160933675024` は success。実行ログに `CANONICAL_READ PASS`、`DEVELOPMENT_UNCHANGED`、`REFERENCES_OBSERVED PASS`、`PREWRITE_REVIEW_REQUIRED`、`COMPLETE NOT_REACHED_READ_ONLY` を確認。読取専用の正常動作PASS、正式終了COMPLETEは未達。

**次の実装ゲート**: 認証済みGitHubコネクタとPrivate `sync_controller.prepare_end/verify_end` を同一の保護された実行経路で呼べるようにする。現行利用可能な公開ActionsにPrivate Pythonを取り込む案は採用しない。安全な実行経路がない限り正式COMPLETEと称さない。FreeCAD_Plant開発HEAD、Concept、Relationshipは最新実測で登録値一致。既存の2026-12-25 handoffを上書きしない。

### 2026-12-27 Private canonical 統合エントリポイント実装

Public `end_sync_integration.py` を追加（commit `8f25feb`）。Private保護環境で既存 `ContextEngine.sync_controller` モジュールを `canonical` として注入し、認証済みconnectorの `fetch_snapshot` / `update_file` を渡す構成。実行時は新規snapshot取得→Private `run('end',snapshot)`→事前承認済みreviewのチェック値一致→Private `prepare_end`→必要時のみ単回connector書込→新規snapshot再取得→Private `verify_end` が `COMPLETE` のときのみ完了を返す。変更なしでも書込を省いて再照合する。承認・handoff不一致、旧checks、実行環境欠落はSTOP。Privateコード・認証情報をPublic CIへ含めない。

`test_job_controller.py` に no-op正式callback経路・承認欠落・旧review拒否の3試験を追加（commit `9de5de3`）。公開試験トリガー `87ed770`、[run 52048681372](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52048681372)。**重要**: これは実行経路の接続インターフェースの実装であり、Private保護実行ホストへの配備、実GitHub connector callbackの提供、Private canonical本体の実呼出しは未完了。公開テストは架空callbackであり、正式本番終了sync COMPLETEを意味しない。既存の読取専用Actionsを本番完了ジョブへ名称変更しない。

統合エントリポイント公開CI結果: 初回 run 52048681372 はテストfixtureのcanonical stub欠落で29件中1件FAIL。テスト入力を修正（`bd48e24`）、再実行 [run 52048745949](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52048745949) は **29件PASS / T16 RESULT PASS**。Private本体の実行証拠ではないため、Private本番 `COMPLETE` は引き続き未確認。
