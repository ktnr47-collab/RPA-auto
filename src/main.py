from __future__ import annotations

import argparse
import logging
import random
import time
from datetime import datetime
from pathlib import Path

from src.platforms import PLATFORM_CLASSES
from src.platforms.base import LoginRequiredError, PostContent
from src.utils.content_loader import PostRecord, load_posts, save_posts

BASE_DIR = Path(__file__).resolve().parent.parent
SESSION_DIR = BASE_DIR / "sessions"
LOG_DIR = BASE_DIR / "logs"

logger = logging.getLogger("rpa")


def setup_logging() -> None:
    LOG_DIR.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(LOG_DIR / "rpa.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def get_poster(platform: str, headless: bool):
    cls = PLATFORM_CLASSES.get(platform)
    if cls is None:
        raise ValueError(
            f"未対応のプラットフォームです: {platform} "
            f"(対応: {', '.join(PLATFORM_CLASSES.keys())})"
        )
    return cls(session_dir=SESSION_DIR, headless=headless)


def cmd_login(args: argparse.Namespace) -> None:
    poster = get_poster(args.platform, headless=False)
    poster.interactive_login()


def _is_due(record: PostRecord, now: datetime) -> bool:
    if record.status != "pending":
        return False
    if not record.scheduled_at:
        return True
    try:
        scheduled = datetime.fromisoformat(record.scheduled_at)
    except ValueError:
        logger.warning("scheduled_at の形式が不正です (id=%s): %s -> 即時投稿扱いにします", record.id, record.scheduled_at)
        return True
    return scheduled <= now


def cmd_post(args: argparse.Namespace) -> None:
    file_path = Path(args.file)
    if not file_path.exists():
        raise FileNotFoundError(f"投稿予定ファイルが見つかりません: {file_path}")

    records = load_posts(file_path)
    now = datetime.now()
    due = [r for r in records if _is_due(r, now)]

    if not due:
        logger.info("投稿対象(status=pending かつ 予約時刻到達済み)はありません。")
        return

    logger.info("%d 件の投稿を処理します。", len(due))

    for record in due:
        logger.info("投稿開始: id=%s platform=%s type=%s", record.id, record.platform, record.type)

        if args.dry_run:
            logger.info("[dry-run] 投稿内容: text=%r media=%r", record.text, record.media_paths)
            continue

        try:
            poster = get_poster(record.platform, headless=args.headless)
            content = PostContent(text=record.text, media_paths=record.media_paths)
            poster.post(content)
            record.status = "posted"
            record.error = ""
            logger.info("投稿成功: id=%s", record.id)
        except LoginRequiredError as e:
            record.status = "failed"
            record.error = str(e)
            logger.error("ログインが必要です: %s", e)
        except Exception as e:  # noqa: BLE001 - 個別投稿の失敗で全体を止めない
            record.status = "failed"
            record.error = str(e)
            logger.exception("投稿に失敗しました: id=%s", record.id)
        finally:
            save_posts(file_path, records)

        delay = random.uniform(args.min_delay, args.max_delay)
        logger.info("次の投稿まで %.1f 秒待機します。", delay)
        time.sleep(delay)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="X / Instagram / Threads / TikTok 一括投稿RPAツール(ブラウザ自動操作、API不使用)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_login = sub.add_parser("login", help="指定プラットフォームにブラウザでログインし、セッションを保存する")
    p_login.add_argument("platform", choices=PLATFORM_CLASSES.keys())
    p_login.set_defaults(func=cmd_login)

    p_post = sub.add_parser("post", help="CSV/JSONに記載された投稿予定を処理する")
    p_post.add_argument("--file", required=True, help="投稿予定を記載したCSVまたはJSONファイルのパス")
    p_post.add_argument("--headless", dest="headless", action="store_true", default=True, help="ヘッドレスで実行する(既定)")
    p_post.add_argument("--no-headless", dest="headless", action="store_false", help="ブラウザ画面を表示して実行する(デバッグ用)")
    p_post.add_argument("--dry-run", action="store_true", help="実際には投稿せず、対象の内容をログに出力するのみ")
    p_post.add_argument("--min-delay", type=float, default=5.0, help="投稿間の最小待機秒数(既定: 5秒)")
    p_post.add_argument("--max-delay", type=float, default=15.0, help="投稿間の最大待機秒数(既定: 15秒)")
    p_post.set_defaults(func=cmd_post)

    return parser


def main() -> None:
    setup_logging()
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
