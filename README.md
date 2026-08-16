# RPA-auto

X(旧Twitter)・Instagram・Threads・TikTok に、**公式APIを使わずブラウザ自動操作(Playwright)**で
一括投稿するためのRPAツールです。CSV/JSONに書いた投稿予定を読み込み、順番にブラウザを操作して投稿します。

## 重要な注意事項(必ずお読みください)

- 本ツールは各SNSの公式APIではなく、ブラウザの自動操作によって投稿を行います。これは各サービスの
  **利用規約(Terms of Service)で禁止・制限されている場合があります**。利用は自己責任で行い、事前に
  各サービスの利用規約を確認してください。
- 各SNSのWebサイトはUI(画面構成やボタンの表示名など)を頻繁に変更します。そのたびに
  `src/platforms/*.py` 内のセレクタ(要素の指定方法)が使えなくなる可能性があります。
  投稿が失敗する場合は、実際にログインしたブラウザで対象の要素を確認し、該当ファイルを修正してください。
- ボット対策(reCAPTCHA、2段階認証、不審なログインの検知など)により、自動操作がブロックされることが
  あります。特にInstagram/TikTokはこの傾向が強いです。
- 短時間に大量投稿するとアカウントが制限・凍結されるリスクがあります。`--min-delay` / `--max-delay`
  で投稿間隔を十分に空けることを推奨します。
- ログイン情報(ID・パスワード)は本ツールに一切保持させません。初回のみ手動でブラウザにログインし、
  その際のセッション(Cookie)を `sessions/` に保存して再利用する方式です(`sessions/` はGit管理外)。

## ディレクトリ構成

```
RPA-auto/
├── content/
│   ├── posts.example.csv   # 投稿予定サンプル(CSV)
│   ├── posts.example.json  # 投稿予定サンプル(JSON)
│   └── media/               # 投稿する画像・動画を置く場所
├── sessions/                 # ログインセッション保存先(Git管理外・要秘匿)
├── logs/                     # 実行ログ
├── src/
│   ├── main.py               # CLIエントリーポイント
│   ├── platforms/
│   │   ├── base.py           # 共通処理(セッション管理・ブラウザ起動)
│   │   ├── x_twitter.py
│   │   ├── instagram.py
│   │   ├── threads.py
│   │   └── tiktok.py
│   └── utils/
│       └── content_loader.py # CSV/JSON読み書き
└── tests/
    └── test_content_loader.py
```

## セットアップ

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windowsは .venv\Scripts\activate

pip install -r requirements.txt
playwright install chromium
```

## 使い方

### 1. 各プラットフォームに初回ログイン

プラットフォームごとに1回だけ、ブラウザが開くので手動でログインしてください
(2段階認証がある場合もここで完了させます)。ログイン完了後、ターミナルでEnterキーを押すと
セッションが `sessions/<platform>.json` に保存されます。

```bash
python -m src.main login x
python -m src.main login instagram
python -m src.main login threads
python -m src.main login tiktok
```

セッションの有効期限が切れたら、同じコマンドを再実行してください。

### 2. 投稿予定ファイルを作成

`content/posts.example.csv`(または `.json`)をコピーして編集します。

| 列名 | 内容 |
|---|---|
| `id` | 任意の識別子 |
| `platform` | `x` / `instagram` / `threads` / `tiktok` のいずれか |
| `type` | `text` / `image` / `video`(Instagram・TikTokは`text`不可) |
| `text` | 投稿本文・キャプション |
| `media_path` | 画像/動画のパス。複数指定はカンマ区切り(`content/media/a.jpg,content/media/b.jpg`) |
| `scheduled_at` | 予約日時(ISO形式 `2026-08-20T09:00:00`)。空欄なら即時投稿対象 |
| `status` | `pending` / `posted` / `failed`。実行後に自動更新される |
| `error` | 失敗時のエラー内容が自動で記録される |

画像・動画ファイルは `content/media/` 以下に置くことを推奨します。

### 3. 投稿を実行

```bash
# 内容確認のみ(実際には投稿しない)
python -m src.main post --file content/posts.csv --dry-run

# 実行(ヘッドレス、既定の待機間隔5〜15秒)
python -m src.main post --file content/posts.csv

# 動作確認用にブラウザ画面を表示しながら実行
python -m src.main post --file content/posts.csv --no-headless

# 投稿間隔を広げる(例: 30〜90秒)
python -m src.main post --file content/posts.csv --min-delay 30 --max-delay 90
```

`status` が `pending` かつ `scheduled_at` が現在時刻以前(または空欄)のレコードのみが処理され、
成功すると `posted`、失敗すると `failed` と `error` 列にエラー内容が書き込まれます。
`failed` になったレコードは自動では再送されないため、原因を修正したうえで `status` を
`pending` に戻してから再実行してください。

### 4. 定期実行(cron / タスクスケジューラ)する場合

`scheduled_at` を活用し、cron等で定期的に以下を実行する運用を想定しています。

```cron
*/15 * * * * cd /path/to/RPA-auto && .venv/bin/python -m src.main post --file content/posts.csv >> logs/cron.log 2>&1
```

## テスト

CSV/JSON読み書きロジックのユニットテストのみ同梱しています(ブラウザ操作部分は実際のログイン
セッションが必要なため自動テスト対象外です)。

```bash
pip install pytest
pytest
```

## トラブルシューティング

- **要素が見つからずタイムアウトする**: 対象SNSのUIが変更された可能性があります。
  `--no-headless` でブラウザ画面を表示しながら実行し、止まった箇所の要素を確認、
  `src/platforms/<platform>.py` 内のセレクタ(`get_by_test_id` / `get_by_role` など)を
  実際の画面に合わせて修正してください。
- **ログインを要求される**: `sessions/<platform>.json` の期限切れ、またはアカウントが
  不審なログインとして検知された可能性があります。`login` コマンドを再実行してください。
- **キャプチャ(reCAPTCHA等)が出る**: 自動化を検知された状態です。しばらく間隔を空ける、
  投稿頻度を下げる、`--no-headless` で手動突破するなどの対応が必要です。

## 今後の拡張候補

- 各SNSの公式API(X API, Instagram/Threads Graph API, TikTok Content Posting API)への
  切り替え・併用(利用規約順守・安定性の観点で長期的にはこちらを推奨)
- Slack/メール通知による投稿結果の通知
- Googleスプレッドシート等の外部ソースからの投稿予定読み込み
