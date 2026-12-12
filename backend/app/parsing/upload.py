"""Validation and decoding of uploaded export files (in memory — nothing is written to disk)."""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass

from .whatsapp import ChatParseError

ALLOWED_EXTENSIONS = (".txt", ".zip")


@dataclass(slots=True)
class DecodedUpload:
    text: str
    encoding: str


def _extension(filename: str) -> str:
    # Only the extension is inspected; the client-supplied name is never used as a path.
    name = filename.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return "." + name.rsplit(".", 1)[-1] if "." in name else ""


def decode_text(data: bytes) -> DecodedUpload:
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return DecodedUpload(data.decode("utf-16"), "utf-16")
        except UnicodeDecodeError as exc:
            raise ChatParseError("bad_encoding", "The file's text encoding could not be read.") from exc
    if b"\x00" in data[:4096]:
        raise ChatParseError("binary_file", "This file isn't a text file. Upload the .txt chat export.")
    try:
        return DecodedUpload(data.decode("utf-8-sig"), "utf-8")
    except UnicodeDecodeError:
        # Some older exports use a legacy Windows code page.
        return DecodedUpload(data.decode("cp1252", errors="replace"), "cp1252")


def extract_chat_text(filename: str, data: bytes, max_bytes: int) -> DecodedUpload:
    ext = _extension(filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise ChatParseError("unsupported_type", "Unsupported file type. Upload a WhatsApp export (.txt or .zip).")
    if not data:
        raise ChatParseError("empty_file", "The file is empty.")
    if len(data) > max_bytes:
        raise ChatParseError("too_large", f"The file is larger than the {max_bytes // (1024 * 1024)} MB limit.")

    if ext == ".zip":
        if not zipfile.is_zipfile(io.BytesIO(data)):
            raise ChatParseError("bad_zip", "The .zip file is damaged or not a zip archive.")
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            members = [
                i
                for i in zf.infolist()
                if not i.is_dir() and i.filename.lower().endswith(".txt") and "__macosx" not in i.filename.lower()
            ]
            if not members:
                raise ChatParseError("no_txt_in_zip", "The .zip doesn't contain a chat .txt file.")
            preferred = [
                i
                for i in members
                if i.filename.rsplit("/", 1)[-1].lower() in ("_chat.txt",) or "whatsapp" in i.filename.lower()
            ]
            member = (preferred or members)[0]
            if member.file_size > max_bytes:
                raise ChatParseError("too_large", "The chat inside the .zip is larger than the upload limit.")
            # Read with an explicit cap to defend against misreported sizes (zip bombs).
            with zf.open(member) as fh:
                payload = fh.read(max_bytes + 1)
            if len(payload) > max_bytes:
                raise ChatParseError("too_large", "The chat inside the .zip is larger than the upload limit.")
            return decode_text(payload)

    if data[:4] == b"PK\x03\x04":
        raise ChatParseError(
            "unsupported_type", "This file is a zip archive; rename it to .zip or upload the .txt inside it."
        )
    return decode_text(data)
