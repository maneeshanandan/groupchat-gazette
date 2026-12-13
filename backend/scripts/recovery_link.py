"""Print a recovery link for a stored chat, e.g. after the hosted link changed and visitors lost their session.

Usage (from backend/):
  .venv/bin/python -m scripts.recovery_link --data-dir data/hosted list
  .venv/bin/python -m scripts.recovery_link --data-dir data/hosted link CHAT_ID --base https://xyz.trycloudflare.com

`list` shows only ids, sizes and dates (never titles, names or messages). Whoever opens a recovery link takes the
chat over into their browser, so send each link only to the person who uploaded that chat.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.config import Settings
from app.crypto import Cipher
from app.db import Database
from app.services.store import Store, now_iso


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, help="data folder (default: DATA_DIR from backend/.env)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="list unexpired chats")
    link = sub.add_parser("link", help="print the recovery link for one chat")
    link.add_argument("chat_id")
    link.add_argument("--base", required=True, help="the site's current address, e.g. https://xyz.trycloudflare.com")
    args = parser.parse_args()

    settings = Settings(data_dir=args.data_dir) if args.data_dir else Settings()
    if not settings.db_path.exists():
        print(f"No database at {settings.db_path}", file=sys.stderr)
        return 1
    db = Database(settings.db_path)
    store = Store(db, Cipher(settings.data_encryption_key.get_secret_value()), settings.images_dir, 0)

    if args.command == "list":
        rows = db.fetchall(
            "SELECT id, created_at, expires_at, message_count, participant_count FROM chats"
            " WHERE expires_at >= ? ORDER BY created_at",
            (now_iso(),),
        )
        if not rows:
            print("No unexpired chats.")
        for r in rows:
            print(
                f"{r['id']}  {r['message_count']:>7,} messages  {r['participant_count']:>3} people"
                f"  uploaded {r['created_at']}  expires {r['expires_at']}"
            )
        return 0

    row = db.fetchone("SELECT 1 FROM chats WHERE id = ? AND expires_at >= ?", (args.chat_id, now_iso()))
    if row is None:
        print("No unexpired chat with that id.", file=sys.stderr)
        return 1
    base = args.base.rstrip("/")
    if not base.startswith(("https://", "http://")):
        print("--base must start with https:// or http://", file=sys.stderr)
        return 1
    print(f"{base}/recover#{store.recovery_token(args.chat_id)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
