"""Symmetric encryption for private data at rest (chat messages, analysis artifacts, images)."""

from __future__ import annotations

import json
from typing import Any

from cryptography.fernet import Fernet, InvalidToken


class EncryptionError(RuntimeError):
    pass


class Cipher:
    def __init__(self, key: str) -> None:
        try:
            self._fernet = Fernet(key.encode("ascii"))
        except (ValueError, TypeError) as exc:  # malformed key
            raise EncryptionError("DATA_ENCRYPTION_KEY is not a valid Fernet key (32 url-safe base64 bytes).") from exc

    def encrypt(self, data: bytes) -> bytes:
        return self._fernet.encrypt(data)

    def decrypt(self, token: bytes) -> bytes:
        try:
            return self._fernet.decrypt(token)
        except InvalidToken as exc:
            raise EncryptionError("Stored data could not be decrypted (wrong key?).") from exc

    def encrypt_json(self, obj: Any) -> bytes:
        return self.encrypt(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))

    def decrypt_json(self, token: bytes) -> Any:
        return json.loads(self.decrypt(token).decode("utf-8"))


def generate_key() -> str:
    return Fernet.generate_key().decode("ascii")
