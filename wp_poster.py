"""
WordPress REST API 自動投稿スクリプト
- articles/ フォルダの Markdown を WordPress に下書き投稿
- .env で WP_URL / WP_USER / WP_PASS を管理
"""

import base64
import os
import re
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.environ.get("WP_URL", "").rstrip("/")
WP_USER = os.environ.get("WP_USER", "")
WP_PASS = os.environ.get("WP_PASS", "")
ARTICLES_DIR = Path("articles")


def get_auth_header() -> dict:
    token = base64.b64encode(f"{WP_USER}:{WP_PASS}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


def markdown_to_html(md: str) -> tuple[str, str]:
    """
    簡易変換: H1 をタイトルとして抽出し、残りを HTML に変換。
    本格運用では markdown2 や mistletoe ライブラリを使うことを推奨。
    """
    lines = md.splitlines()
    title = ""
    body_lines = []

    for line in lines:
        # H1 をタイトルとして取り出す
        if not title and line.startswith("# "):
            title = line[2:].strip()
            continue
        # H2
        if line.startswith("## "):
            body_lines.append(f"<h2>{line[3:].strip()}</h2>")
        # H3
        elif line.startswith("### "):
            body_lines.append(f"<h3>{line[4:].strip()}</h3>")
        # blockquote
        elif line.startswith("> "):
            body_lines.append(f"<blockquote>{line[2:].strip()}</blockquote>")
        # list item
        elif line.startswith("- "):
            body_lines.append(f"<li>{line[2:].strip()}</li>")
        # comment (skip)
        elif line.strip().startswith("<!--"):
            continue
        # blank line → paragraph break
        elif line.strip() == "":
            body_lines.append("<br>")
        else:
            body_lines.append(f"<p>{line.strip()}</p>")

    html = "\n".join(body_lines)
    # <li> を <ul> で囲む（連続する li をまとめる）
    html = re.sub(r"(<li>.*?</li>)(\n<li>.*?</li>)+", lambda m: f"<ul>{m.group(0)}</ul>", html, flags=re.DOTALL)
    return title or "無題", html


def get_existing_slugs() -> set[str]:
    """投稿済みのスラッグを取得して重複投稿を防ぐ。"""
    slugs = set()
    page = 1
    headers = get_auth_header()
    while True:
        r = requests.get(
            f"{WP_URL}/wp-json/wp/v2/posts",
            params={"per_page": 100, "page": page, "status": "any"},
            headers=headers,
            timeout=15,
        )
        if r.status_code != 200 or not r.json():
            break
        for post in r.json():
            slugs.add(post.get("slug", ""))
        page += 1
    return slugs


def post_to_wordpress(title: str, html: str, slug: str) -> dict:
    """WordPress REST API に下書き投稿する。"""
    payload = {
        "title": title,
        "content": html,
        "status": "draft",
        "slug": slug,
    }
    r = requests.post(
        f"{WP_URL}/wp-json/wp/v2/posts",
        json=payload,
        headers={**get_auth_header(), "Content-Type": "application/json"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def validate_env() -> bool:
    missing = [v for v in ("WP_URL", "WP_USER", "WP_PASS") if not os.environ.get(v)]
    if missing:
        print(f"[エラー] .env に以下の変数が設定されていません: {', '.join(missing)}")
        return False
    return True


def main(dry_run: bool = False, skip_existing: bool = True) -> None:
    """
    Args:
        dry_run:       True にすると WP への投稿をスキップしてログだけ出力
        skip_existing: True にすると投稿済みスラッグをスキップ
    """
    if not validate_env():
        sys.exit(1)

    md_files = sorted(ARTICLES_DIR.glob("*.md"))
    if not md_files:
        print(f"[情報] {ARTICLES_DIR} に Markdown ファイルが見つかりません。")
        print("       先に article_generator.py を実行してください。")
        return

    existing = get_existing_slugs() if (skip_existing and not dry_run) else set()
    print(f"[開始] {len(md_files)} ファイルを処理します (dry_run={dry_run})")

    success, skipped, failed = 0, 0, 0

    for md_path in md_files:
        slug = md_path.stem
        if slug in existing:
            print(f"  [スキップ] {slug} (投稿済み)")
            skipped += 1
            continue

        md_text = md_path.read_text(encoding="utf-8")
        title, html = markdown_to_html(md_text)

        if dry_run:
            print(f"  [DRY RUN] タイトル: {title} / スラッグ: {slug}")
            success += 1
            continue

        try:
            result = post_to_wordpress(title, html, slug)
            post_id = result.get("id")
            edit_url = f"{WP_URL}/wp-admin/post.php?post={post_id}&action=edit"
            print(f"  [成功] ID={post_id} | {title}")
            print(f"         編集URL: {edit_url}")
            success += 1
        except requests.HTTPError as e:
            print(f"  [失敗] {slug}: {e.response.status_code} {e.response.text[:200]}")
            failed += 1

    print(f"\n[完了] 成功={success} / スキップ={skipped} / 失敗={failed}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="WordPress 自動投稿ツール")
    parser.add_argument("--dry-run", action="store_true", help="投稿せずに内容を確認")
    parser.add_argument("--no-skip", action="store_true", help="投稿済みでも再投稿する")
    args = parser.parse_args()

    main(dry_run=args.dry_run, skip_existing=not args.no_skip)
