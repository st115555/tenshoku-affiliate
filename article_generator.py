"""
転職アフィリエイト記事生成スクリプト（Hugo 対応版）
- keywords.csv を読み込み、記事構成 + Anthropic API で本文生成
- 出力: site/content/posts/<slug>.md（Hugo フロントマター付き）
"""

import csv
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()

POSTS_DIR = Path("site/content/posts")
POSTS_DIR.mkdir(parents=True, exist_ok=True)

INTENT_PROMPT = {
    "情報収集": "読者は転職について情報収集中の段階です。悩みに共感しつつ、具体的な解決策と行動ステップを提供してください。",
    "比較": "読者は複数の選択肢を比較検討中です。各サービスの特徴・メリット・デメリットを公平に整理し、読者の状況別におすすめを示してください。",
    "登録": "読者は登録・申し込みに近い検討段階です。具体的な手順と登録後の流れを丁寧に説明し、行動を後押ししてください。",
}

INTENT_TAGS = {
    "情報収集": ["転職情報", "転職ガイド"],
    "比較": ["転職エージェント比較", "転職サイト比較"],
    "登録": ["転職エージェント", "転職登録"],
}

DIFFICULTY_TAGS = {
    "high": ["人気キーワード"],
    "mid": ["中難易度"],
    "low": ["ニッチキーワード", "ロングテール"],
}


def keyword_to_slug(keyword: str, index: int | None = None) -> str:
    # 英数字・ハイフンのみ残し、日本語はすべて除去してURLフレンドリーなスラッグを生成
    slug = re.sub(r"[^\w\s-]", "", keyword, flags=re.ASCII)
    slug = re.sub(r"\s+", "-", slug.strip()).strip("-").lower()
    prefix = f"{index:04d}" if index is not None else "article"
    # 英字を含まない（数字のみ・空）場合はインデックスで代替
    if not slug or not re.search(r"[a-z]", slug):
        return f"it-career-{prefix}"
    return f"{prefix}-{slug[:70]}"


def build_frontmatter(keyword: str, difficulty: str, intent: str) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+09:00")
    tags = INTENT_TAGS.get(intent, []) + DIFFICULTY_TAGS.get(difficulty, []) + ["IT転職"]
    tags_str = "\n".join(f'  - "{t}"' for t in tags)
    return f"""---
title: "【{keyword}】完全ガイド｜転職成功のポイントを徹底解説"
date: {now}
draft: false
description: "{keyword}について徹底解説。具体的な方法・手順・おすすめサービスまでIT転職のプロが解説します。"
tags:
{tags_str}
categories:
  - "転職ガイド"
showToc: true
TocOpen: false
---
"""


def build_outline_body(keyword: str, intent: str) -> str:
    lines = [
        "## はじめに",
        "",
        f"この記事では **「{keyword}」** について、具体的な方法・手順・おすすめサービスを徹底解説します。",
        "",
        "---",
        "",
        f"## {keyword} の基本知識",
        "",
        f"### そもそも {keyword} とは？",
        "",
        "<!-- ここに本文を記述 -->",
        "",
        "### よくある誤解と正しい理解",
        "",
        "<!-- ここに本文を記述 -->",
        "",
        "### 最新のトレンド・統計データ",
        "",
        "<!-- ここに本文を記述 -->",
        "",
        "---",
        "",
        "## 実際にどうすればいいか｜具体的なステップ",
        "",
        "### ステップ1: 現状を把握する",
        "",
        "<!-- ここに本文を記述 -->",
        "",
        "### ステップ2: 戦略を立てる",
        "",
        "<!-- ここに本文を記述 -->",
        "",
        "### ステップ3: 実行・改善する",
        "",
        "<!-- ここに本文を記述 -->",
        "",
        "---",
        "",
        f"## おすすめの転職エージェント・サービス比較（{intent}向け）",
        "",
        "### サービスA の特徴・評判",
        "",
        "<!-- ここに本文を記述 -->",
        "",
        "### サービスB の特徴・評判",
        "",
        "<!-- ここに本文を記述 -->",
        "",
        "### 状況別おすすめの選び方",
        "",
        "<!-- ここに本文を記述 -->",
        "",
        "---",
        "",
        "## よくある質問（FAQ）",
        "",
        f"### Q1: {keyword} は本当に可能ですか？",
        "",
        "<!-- ここに本文を記述 -->",
        "",
        "### Q2: 費用はかかりますか？",
        "",
        "転職エージェントは**完全無料**で利用できます。エージェントの報酬は企業側から支払われる仕組みです。",
        "",
        "### Q3: どのくらいの期間がかかりますか？",
        "",
        "<!-- ここに本文を記述 -->",
        "",
        "---",
        "",
        "## まとめ・次のステップ",
        "",
        f"- **{keyword}** は正しい方法で進めれば十分に実現可能です。",
        "- まずは無料の転職エージェントに登録して、プロのアドバイスを受けましょう。",
        "- 関連記事もあわせてご確認ください。",
        "",
    ]
    return "\n".join(lines)


def generate_body_with_api(
    keyword: str,
    intent: str,
    outline: str,
    model: str = "claude-sonnet-4-6",
) -> str:
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    system_prompt = (
        "あなたは転職メディアの専門ライターです。"
        "SEOに強く、読者の悩みに寄り添った実践的な記事を書いてください。"
        "文体は丁寧でわかりやすく、具体例や数字を積極的に使ってください。"
        "Markdownで出力し、フロントマターは出力しないでください。"
    )

    user_prompt = f"""以下の情報をもとに、転職アフィリエイト記事の本文をMarkdown形式で書いてください。

【キーワード】{keyword}
【読者の状況】{INTENT_PROMPT.get(intent, '')}
【記事構成（アウトライン）】
{outline}

各セクションに400〜600字程度の本文を書いてください。
<!-- ここに本文を記述 --> のコメントをすべて実際の本文に置き換えてください。
アフィリエイトリンクのプレースホルダーは [サービス名](https://example.com) のように記述してください。"""

    message = client.messages.create(
        model=model,
        max_tokens=4096,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return message.content[0].text


def process_keyword(row: dict, use_api: bool = False, index: int = 0) -> Path:
    keyword = row["keyword"].strip()
    difficulty = row["difficulty"].strip()
    intent = row["search_intent"].strip()

    frontmatter = build_frontmatter(keyword, difficulty, intent)
    outline_body = build_outline_body(keyword, intent)

    if use_api:
        print(f"  API生成中: {keyword}")
        body = generate_body_with_api(keyword, intent, outline_body)
        content = frontmatter + body
    else:
        content = frontmatter + outline_body

    slug = keyword_to_slug(keyword, index=index)
    output_path = POSTS_DIR / f"{slug}.md"
    output_path.write_text(content, encoding="utf-8")
    return output_path


def main(
    csv_path: str = "keywords.csv",
    limit: int = 5,
    use_api: bool = False,
) -> None:
    """
    Args:
        csv_path: キーワードCSVのパス
        limit:    処理するキーワード数 (0 = すべて)
        use_api:  True にすると Anthropic API で本文も生成する
    """
    with open(csv_path, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    if limit:
        rows = rows[:limit]

    print(f"[開始] {len(rows)} 件の記事を生成します (API={use_api})")
    print(f"       出力先: {POSTS_DIR.resolve()}")
    for i, row in enumerate(rows, 1):
        path = process_keyword(row, use_api=use_api, index=i)
        print(f"  [{i}/{len(rows)}] 保存: {path}")
        if use_api:
            time.sleep(1)

    print(f"\n[完了] {POSTS_DIR} を確認してください。")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="転職記事ジェネレーター（Hugo対応版）")
    parser.add_argument("--csv", default="keywords.csv", help="キーワードCSVのパス")
    parser.add_argument("--limit", type=int, default=5, help="処理件数 (0=全件)")
    parser.add_argument("--api", action="store_true", help="Anthropic APIで本文生成")
    args = parser.parse_args()

    main(csv_path=args.csv, limit=args.limit, use_api=args.api)
