"""
記事生成 → Hugo ビルド確認 → Git コミット → プッシュ を一発実行するスクリプト
"""

import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HUGO_EXE = (
    r"C:\Users\syota\AppData\Local\Microsoft\WinGet\Packages"
    r"\Hugo.Hugo.Extended_Microsoft.Winget.Source_8wekyb3d8bbwe\hugo.exe"
)
SITE_DIR = Path("site")


def run(cmd: list[str], cwd: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    print(f"\n$ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd, text=True, capture_output=False)
    if check and result.returncode != 0:
        print(f"[エラー] コマンドが失敗しました (exit {result.returncode})")
        sys.exit(result.returncode)
    return result


def step_generate(limit: int, use_api: bool) -> None:
    print("\n=== [1/4] 記事を生成 ===")
    cmd = [sys.executable, "article_generator.py", "--limit", str(limit)]
    if use_api:
        cmd.append("--api")
    run(cmd)


def step_hugo_build() -> None:
    print("\n=== [2/4] Hugo でビルド確認 ===")
    run([HUGO_EXE, "--minify"], cwd=str(SITE_DIR))
    print("[OK] Hugo ビルド成功")


def step_git_commit(message: str) -> None:
    print("\n=== [3/4] Git にコミット ===")
    run(["git", "add", "-A"])
    result = run(["git", "diff", "--cached", "--quiet"], check=False)
    if result.returncode == 0:
        print("[スキップ] コミットする変更がありません")
        return
    run(["git", "commit", "-m", message])
    print(f"[OK] コミット完了: {message}")


def step_git_push(branch: str) -> None:
    print(f"\n=== [4/4] GitHub にプッシュ ({branch}) ===")
    run(["git", "push", "origin", branch])
    print("[OK] プッシュ完了 → GitHub Actions が自動でデプロイを開始します")


def main() -> None:
    parser = argparse.ArgumentParser(description="記事生成からデプロイまで一発実行")
    parser.add_argument("--limit", type=int, default=5, help="生成する記事数 (デフォルト: 5)")
    parser.add_argument("--api", action="store_true", help="Anthropic API で本文も生成する")
    parser.add_argument("--no-push", action="store_true", help="プッシュをスキップ（ローカル確認のみ）")
    parser.add_argument("--branch", default="main", help="プッシュ先ブランチ (デフォルト: main)")
    parser.add_argument(
        "--message",
        default=f"記事追加: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        help="コミットメッセージ",
    )
    args = parser.parse_args()

    print("=" * 50)
    print("IT転職アフィリエイト 自動公開パイプライン")
    print("=" * 50)

    step_generate(limit=args.limit, use_api=args.api)
    step_hugo_build()
    step_git_commit(message=args.message)

    if args.no_push:
        print("\n[情報] --no-push が指定されたためプッシュをスキップしました。")
        print("       準備ができたら以下を実行してください:")
        print(f"         git push origin {args.branch}")
    else:
        step_git_push(branch=args.branch)

    print("\n=== 完了 ===")
    print("GitHub Pages のデプロイ状況は以下で確認できます:")
    print("  https://github.com/st115555/tenshoku-affiliate/actions")


if __name__ == "__main__":
    main()
