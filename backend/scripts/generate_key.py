"""Create backend/.env from .env.example with a freshly generated DATA_ENCRYPTION_KEY.

Usage (from backend/):  .venv/bin/python -m scripts.generate_key
Refuses to overwrite an existing key.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from app.crypto import generate_key

BACKEND = Path(__file__).resolve().parent.parent
ENV = BACKEND / ".env"
EXAMPLE = BACKEND / ".env.example"


def main() -> int:
    text = ENV.read_text("utf-8") if ENV.exists() else EXAMPLE.read_text("utf-8")
    match = re.search(r"^DATA_ENCRYPTION_KEY=(.*)$", text, flags=re.M)
    if match and match.group(1).strip():
        print("backend/.env already has a DATA_ENCRYPTION_KEY; leaving it unchanged.")
        return 0
    key = generate_key()
    if match:
        text = text[: match.start()] + f"DATA_ENCRYPTION_KEY={key}" + text[match.end() :]
    else:
        text += f"\nDATA_ENCRYPTION_KEY={key}\n"
    ENV.write_text(text, "utf-8")
    ENV.chmod(0o600)
    print("Wrote a new DATA_ENCRYPTION_KEY to backend/.env")
    return 0


if __name__ == "__main__":
    sys.exit(main())
