# 認証とアクセス権の設計

**原則：認証（誰か）・認可（何をできるか）・実行場所（どこで動くか）を分ける。** まず読取専用で始め、書込権限は必要な対象にのみ追加する。以下は設計ガイドであり、現在の各サービスの設定画面・プラン条件は公式資料で再確認してください。

| 主体・認証方式 | 主な設定 | 最初の権限 | 書込が必要な場合 |
| --- | --- | --- | --- |
| GitHub Actionsの `GITHUB_TOKEN` | Workflowの `permissions:` | `contents: read` または不要なら `permissions: {}` | 対象Workflowに必要な権限だけ付与。別repoのアクセスには通常別の認証が必要 |
| GitHub App installation token | App登録、秘密鍵、インストール先リポジトリ選択 | Repository permissions: Contents **Read-only** | 必要な対象だけ Contents **Read and write**。発行したtokenの対象・権限・期限を照合 |
| GitHub Actions Secrets | App秘密鍵等をSecretsへ登録 | Secretsを出力しない | 環境保護、利用Workflowの限定、ローテーション・失効を検討 |
| Google Cloud OIDC / Workload Identity Federation | GitHub OIDCの発行元、repo、ref等の信頼条件とサービスアカウント | 必要なGoogle APIのみ | 対象リソースに必要なIAMロールのみ |
| Google Drive API | OAuthスコープとファイル共有権限の両方 | 対象ファイルの閲覧に限定 | 対象ファイルへの編集権限と必要なAPIスコープを別途検討 |
| ChatGPTのGitHub接続 | 利用者が接続・許可するアカウントと操作 | 必要な読取操作 | 書込操作は接続先の権限と本人承認の範囲内に限定 |

## GitHub Appの設定順
1. 専用GitHub Appを登録し、対象を **Only select repositories** で限定する。
2. Repository permissionsの **Contents** を最初は **Read-only** にする。不要なIssues、Pull requests、Administration権限を追加しない。
3. Appを対象アカウントにインストールし、アクセス可能なリポジトリ一覧を確認する。
4. 秘密鍵はActions Secret等の保護された保存先に置く。コード、Driveの平文ファイル、ログに置かない。
5. 実行時にAppのインストールトークンを発行し、所有者・対象リポジトリ・権限・有効期限を確認する。
6. 読取テスト後、必要性が確定した場合のみContents Read and writeを検討する。権限変更は既存インストールの承認を要する場合がある。
7. 版を指定した単回更新、再取得、応答不明時の停止、期限切れ・権限不足の異常系をテストする。

## Google Cloud / Driveの注意
- GitHub ActionsのOIDCをGoogle Cloudで受ける場合、**どのリポジトリ・ブランチ・Workflowからのトークンを信頼するか**を明示的に制限する。
- サービスアカウントにプロジェクト全体の編集者権限を与えない。
- DriveではAPIスコープだけでなく、対象ファイルをその主体が閲覧・編集できるかを確認する。
- GitHub認証のためにGoogle CloudやDriveを導入する必要はない。

## 公開前の検査
- [ ] 実在する秘密鍵、token、Private本文、個人のファイルIDをコミットしていない
- [ ] Appの対象リポジトリとContents権限が目的に対して最小限
- [ ] Workflowの権限、Secretsの利用範囲、ログ、Artifactsを確認した
- [ ] 無効・期限切れtoken、権限不足、SHA競合、書込応答不明で安全に停止する
- [ ] 正本の更新を実施した場合は保存後の再取得・本文照合を行う

**検証状況**：作者の一時試験ブランチでGitHub Appの短期tokenと条件付き書込、Google Cloud OIDCによるDrive試験ファイル読取を確認しています。一方、異常系・ログ保護の網羅検証と実正本の終了sync統合は未完了です。これらを実証済みとして扱わないでください。
