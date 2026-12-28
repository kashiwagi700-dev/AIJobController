# 導入ガイド — 最初は認証なし

このガイドは **安全な最小体験** を目的とします。公開Workflowの実運用コピーやPrivate正本への書込は行いません。

## 1. デモを動かす
Python 3.10以上を用意し、このリポジトリを取得してルートで実行します。

```sh
python demo.py
python demo.py --conflict
python -m unittest -v
```

通常デモはメモリ内で開始・保存案・検証・再開を示し、競合デモは `STOP RECORD_CHANGED` を示します。アカウント・クラウド設定は不要です。

<a id="kicker"></a>
## キッカーの使い方

[JobController_Kicker.txt](../examples/JobController_Kicker.txt) はチャットに添付する起動指示書です。Pythonを実行できる環境とリポジトリのファイルが必要です。ファイル単体に実行機能やアクセス権はありません。

1. リポジトリを取得し、使うAIが同じ作業環境で [起動手順](../examples/sync.md) と `demo.py` を参照できることを確認します。
2. サンプルをダウンロードし、チャットに添付するか全文を貼り付けます。命令を添えなければ「ジョブコン起動待機」と対象・モードが返る想定です。
3. 新しいメッセージで命令を1つ送ります。AIがPythonを実行できない場合は未実行です。手元で試す場合は下表のコマンドをリポジトリ直下で実行してください。

| チャットで送る命令 | 手元で試すコマンド | 期待する出力 |
| --- | --- | --- |
| 開始sync | `python demo.py 開始sync` | `DEMO READY` |
| 再開sync | `python demo.py 再開sync` | `DEMO READY` |
| 終了sync | `python demo.py 終了sync` | `DEMO ACTION_REQUIRED` |

各コマンドは独立した判定例です。前の実行状態は保存しません。空白を含む命令は `python demo.py "再開 sync"` と入力します。終了時の `ACTION_REQUIRED` は想定どおりの出力です。デモはここで終了します。

**停止時の例**　手順書を参照できない場合は「未実行。起動手順を取得できません。書込なし」と報告し、利用者の指示を待ちます。AIは自分で別の起動先を探したり、再実行したりしません。

### 自分のプロジェクトで使う場合

非公開の作業場所にサンプルをコピーし、設定欄の対象名・モード・起動手順・実行場所・実行方法を自分の環境に合わせて変更します。起動手順には利用者が管理する正式な手順書の場所を指定します。認証済みの接続、保存前の許可判定、保存後の再取得と検証を備えた実行先が必要です。モード名を書き換えるだけでは実運用に切り替わりません。秘密鍵やトークンは記入しないでください。

## 2. GitHub Actionsで公開サンプルを実行する（クラウド・秘密鍵不要）

1. このリポジトリをForkする（または自分のテスト用リポジトリに公開サンプルと必要なPythonファイルを配置する）。
2. リポジトリの **Actions** タブで `Example - read-only job controller` を選ぶ。
3. **Run workflow** を押し、実行結果とJob summaryを確認する。Workflowの手動実行はデフォルトブランチにWorkflowファイルが存在する必要があり、Actionsの実行権限が必要。
4. `Run unit tests`、`Check normal handoff`、`Check conflict stops safely` が成功したことを確認する。

使用するWorkflow: [example-readonly.yml](../.github/workflows/example-readonly.yml)。`permissions: contents: read`、Checkoutの認証情報を保持しない設定、認証情報不要のメモリ内デモです。GitHub Appのインストール、Secretsの登録、Google Cloudの設定は**不要**です。

**成功の意味**：公開版Pythonの単体テストとメモリ内の引継ぎ・競合停止の動作確認です。Private正本へのアクセス、保存、実運用の `verify_end COMPLETE` を証明しません。作者のGitHub Actionsで [run 52054297628](https://github.com/kashiwagi700-dev/AIJobController/actions/runs/52054297628) が **success**。Pythonセットアップ、単体テスト、正常引継ぎ、競合停止、結果要約の各ステップがPASSしました。第三者のFork環境での再現性・所要時間は未検証です。

## 3. 自分の運用を設計する
- [examples/sync.md](../examples/sync.md) を読み、AI・ジョブコン・利用者・認証済みアダプターの責務を決める。
- 正本の保存場所、版の取得方法、引継ぎの項目、停止条件を決める。
- AIの記憶を正本の代用にしない。

## 4. クラウドを使う場合だけ追加する
- [実行環境](execution-environments.md) からGitHubのみか、Google Cloud/Driveも必要か選ぶ。
- [アクセス権](access-permissions.md) に従い、まず読取専用でテストする。
- 本リポジトリの既存sync用Workflowには作者固有の参照先があるため、**そのままforkして本番に接続しない**。

## 5. 書込の前に
変更内容と承認範囲、最小権限、旧版条件、単回書込、保存後再取得、失敗時停止をすべて設計・検証する。認証済みの実アダプターがない場合は、メモリ内デモの `COMPLETE` を本番の正本保存完了と呼ばない。

**状態**：このガイドは説明資料です。第三者環境での導入時間やクラウド接続の再現性は未測定です。
