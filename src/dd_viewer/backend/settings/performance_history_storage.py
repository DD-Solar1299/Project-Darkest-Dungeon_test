"""Saved performance results in the application data folder only (SDD-V3-PERF-021, 022).

``<root>/analysis/performance/<result id>.json``, one file per saved run and never rewritten or
removed by the program. A file that fails a check is skipped and counted, never repaired.
"""
from datetime import datetime, timezone
import os
from pathlib import Path
import re
from uuid import uuid4
from dd_viewer.backend.settings.balance_profile_storage import decode_body, encode

SCHEMA = 1
MAX_BYTES, MAX_RESULTS, MAX_NAME = 2 * 1024 * 1024, 500, 80
KEYS = {"schema", "result_id", "name", "saved_at", "environment", "conditions", "data", "measures", "checks"}


def decode(raw):
    body = decode_body(raw, SCHEMA, KEYS)
    if not all(isinstance(body[k], dict) for k in ("environment", "conditions", "measures")):
        raise ValueError("result fields")
    if any(not isinstance(v, list) or any(type(x) not in (int, float) for x in v) for v in body["measures"].values()):
        raise ValueError("result numbers")
    return body


class PerformanceHistoryStorage:
    """``app_root`` None keeps the results in memory for this session."""

    def __init__(self, app_root=None):
        self._root = None if app_root is None else Path(app_root) / "analysis" / "performance"
        self._memory = {}
        self.load_errors = 0

    @property
    def persistent(self):
        return self._root is not None

    def _raw(self):
        if self._root is None:
            yield from self._memory.items()
        elif self._root.is_dir():
            for file in sorted(self._root.glob("*.json")):
                if not re.fullmatch(r"[0-9a-f]{32}", file.stem) or file.is_symlink():
                    continue
                try:
                    if file.stat().st_size > MAX_BYTES:
                        raise ValueError("result size")
                    yield file.stem, file.read_bytes()
                except (OSError, ValueError):
                    self.load_errors += 1

    def list(self):
        """Every readable result, newest first."""
        self.load_errors, out = 0, []
        for result_id, raw in self._raw():
            try:
                body = decode(raw)
                if body["result_id"] != result_id:
                    raise ValueError("result name")
                out.append(body)
            except (KeyError, TypeError, ValueError):
                self.load_errors += 1
        return tuple(sorted(out, key=lambda b: b["saved_at"], reverse=True))

    def save(self, name, body):
        name = " ".join(name.split())
        if not name or len(name) > MAX_NAME:
            raise ValueError("result name")
        if sum(1 for _ in self._raw()) >= MAX_RESULTS:
            raise ValueError("result limit")
        result_id = uuid4().hex
        raw = encode({**body, "schema": SCHEMA, "result_id": result_id, "name": name,
            "saved_at": datetime.now(timezone.utc).isoformat(timespec="milliseconds")})
        saved = decode(raw)
        if len(raw) > MAX_BYTES:
            raise ValueError("result size")
        if self._root is None:
            self._memory[result_id] = raw
            return saved
        self._root.mkdir(parents=True, exist_ok=True)
        part = self._root / f".{result_id}.part"
        try:
            with open(part, "xb") as f:
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
            os.replace(part, self._root / f"{result_id}.json")
        finally:
            part.unlink(missing_ok=True)
        return saved
