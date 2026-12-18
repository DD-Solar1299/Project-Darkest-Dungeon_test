"""STEP 2 — Loader: bytes/text load, encoding, existence. No write."""

from __future__ import annotations

from pathlib import Path


class FileLoader:
    def read_text(self, path: Path, encoding: str = "utf-8") -> str | None:
        if not path.is_file():
            return None
        # [TODO] try encodings used by DD1 files if needed
        return path.read_text(encoding=encoding, errors="replace")

    def read_bytes(self, path: Path) -> bytes | None:
        if not path.is_file():
            return None
        return path.read_bytes()
