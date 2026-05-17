# tenshoku-affiliate

転職アフィリエイトサイト運営を自動化するPythonスクリプト集です。

## ファイル構成

```
tenshoku-affiliate/
├── keyword_generator.py   # キーワード100個をCSV出力
├── article_generator.py   # 記事構成・本文を生成しMarkdown保存
├── wp_poster.py           # MarkdownをWordPressに下書き投稿
├── articles/              # 生成記事の保存先
├── keywords.csv           # keyword_generator.py の出力（自動生成）
├── requirements.txt
├── .env                   # 実際の認証情報（Gitに含めない）
└── .env.example           # 環境変数のテンプレート
```

## セットアップ

```bash
# 仮想環境を作成・有効化
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Mac/Linux

# 依存パッケージをインストール
pip install -r requirements.txt

# 環境変数ファイルを作成
copy .env.example .env
# .env を編集して実際の値を設定する
```

## 使い方

### 1. キーワードを生成する

```bash
python keyword_generator.py
```

`keywords.csv` が生成されます（100件・列: keyword / difficulty / search_intent）。

---

### 2. 記事を生成する

**構成（アウトライン）のみ生成（無料・API不要）**

```bash
python article_generator.py --limit 5
```

**Anthropic API で本文まで自動生成**

```bash
python article_generator.py --limit 5 --api
```

| オプション | 説明 |
|-----------|------|
| `--csv`   | 読み込むCSVファイルのパス（デフォルト: `keywords.csv`）|
| `--limit` | 処理するキーワード数。`0` で全件（デフォルト: 5）|
| `--api`   | Anthropic API で本文も生成する |

生成記事は `articles/` フォルダに Markdown 形式で保存されます。

---

### 3. WordPress に投稿する

**動作確認（投稿せずに内容を確認）**

```bash
python wp_poster.py --dry-run
```

**下書きとして投稿**

```bash
python wp_poster.py
```

| オプション    | 説明 |
|-------------|------|
| `--dry-run` | 実際には投稿せず、処理内容をログ出力するだけ |
| `--no-skip` | 投稿済みのスラッグでも再投稿する |

投稿は必ず **下書き（draft）** 状態で保存されます。公開前に WordPress 管理画面で内容を確認してください。

---

## WordPress アプリケーションパスワードの取得方法

1. WordPress 管理画面にログイン
2. 「ユーザー」→「プロフィール」を開く
3. ページ下部「アプリケーションパスワード」セクションで名前を入力し「新しいアプリケーションパスワードを追加」
4. 表示されたパスワードを `.env` の `WP_PASS` に貼り付ける

> **注意**: アプリケーションパスワードは画面を閉じると再表示できません。必ず `.env` に保存してください。

---

## 注意事項

- `.env` ファイルは **絶対に Git にコミットしない**でください（`.gitignore` への追記を推奨）。
- Anthropic API の利用にはクレジットが必要です。`--limit` で件数を絞って動作確認することをお勧めします。
- 生成記事の公開前に必ず内容を確認・編集してください。
