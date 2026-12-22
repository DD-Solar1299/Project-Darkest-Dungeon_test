"""Balance analysis profiles in the application data folder only (SDD-V3-BA-020).

``<root>/analysis/balance/<profile id>/<revision>.json``: the chosen conditions, the metric
definition revision and the numbers of that run. Saving again adds a revision; an earlier file is
never replaced, so an old result stays readable after a rule, metric or source changes.
A file that fails a check is skipped and counted, never repaired or deleted.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from uuid import uuid4

SCHEMA = 1
MAX_BYTES = 8 * 1024 * 1024
MAX_PROFILES, MAX_REVISIONS, MAX_NAME = 200, 999, 80
KEYS = {"schema", "profile_id", "revision", "name", "saved_at", "scope", "filters", "metric_revision", "metrics", "rules", "rows"}


def _dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def encode(body):
    return _dump({**body, "sha256": sha256(_dump(body).encode()).hexdigest()}).encode()


def decode_body(raw, schema, keys):
    body = json.loads(raw.decode("utf-8"))
    if not isinstance(body, dict) or body.get("schema") != schema:
        raise ValueError("saved schema")
    if body.pop("sha256", None) != sha256(_dump(body).encode()).hexdigest():
        raise ValueError("saved digest")
    if set(body) != keys:
        raise ValueError("saved fields")
    return body


def decode(raw):
    body = decode_body(raw, SCHEMA, KEYS)
    if not isinstance(body["filters"], dict) or not isinstance(body["rows"], dict):
        raise ValueError("profile fields")
    return body


class BalanceProfileStorage:
    """``app_root`` None keeps the profiles in memory for this session."""

    def __init__(self, app_root=None):
        self._root = None if app_root is None else Path(app_root) / "analysis" / "balance"
        self._memory = {}
        self.load_errors = 0

    @property
    def persistent(self):
        return self._root is not None

    def _raw(self):
        if self._root is None:
            yield from self._memory.items()
            return
        if not self._root.is_dir():
            return
        for folder in sorted(self._root.iterdir()):
            if folder.is_symlink() or not folder.is_dir() or not re.fullmatch(r"[0-9a-f]{32}", folder.name):
                continue
            for file in sorted(folder.glob("*.json")):
                if not re.fullmatch(r"\d{3}\.json", file.name) or file.is_symlink():
                    continue
                try:
                    if file.stat().st_size > MAX_BYTES:
                        raise ValueError("profile size")
                    yield (folder.name, int(file.stem)), file.read_bytes()
                except (OSError, ValueError):
                    self.load_errors += 1

    def list(self):
        """Every readable revision, newest first."""
        self.load_errors, out = 0, []
        for (profile_id, revision), raw in self._raw():
            try:
                body = decode(raw)
                if (body["profile_id"], body["revision"]) != (profile_id, revision):
                    raise ValueError("profile name")
                out.append(body)
            except (KeyError, TypeError, ValueError):
                self.load_errors += 1
        return tuple(sorted(out, key=lambda b: (b["saved_at"], b["revision"]), reverse=True))

    def save(self, *, name, scope, filters, metric_revision, metrics, rules, rows, profile_id=None):
        name = " ".join(name.split())
        if not name or len(name) > MAX_NAME:
            raise ValueError("profile name")
        used = {}
        for (held, revision), _ in self._raw():
            used[held] = max(used.get(held, 0), revision)
        if profile_id is None:
            if len(used) >= MAX_PROFILES:
                raise ValueError("profile limit")
            profile_id = uuid4().hex
        elif profile_id not in used:
            raise ValueError("no such profile")
        revision = used.get(profile_id, 0) + 1
        if revision > MAX_REVISIONS:
            raise ValueError("revision limit")
        raw = encode({"schema": SCHEMA, "profile_id": profile_id, "revision": revision, "name": name, "scope": scope,
            "saved_at": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), "filters": filters, "metric_revision": metric_revision,
            "metrics": list(metrics), "rules": list(rules), "rows": rows})
        if len(raw) > MAX_BYTES:
            raise ValueError("profile size")
        if self._root is None:
            self._memory[(profile_id, revision)] = raw
        else:
            folder = self._root / profile_id
            folder.mkdir(parents=True, exist_ok=True)
            file = folder / f"{revision:03}.json"
            part = folder / f".{revision:03}.{uuid4().hex}.part"
            try:
                with open(part, "xb") as f:
                    f.write(raw)
                    f.flush()
                    os.fsync(f.fileno())
                if file.exists():
                    raise ValueError("revision exists")
                os.replace(part, file)
            finally:
                part.unlink(missing_ok=True)
        return decode(raw)
