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
