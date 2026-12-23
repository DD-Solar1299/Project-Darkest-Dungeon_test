"""The user's word list: app data ``glossary.json`` only. An unreadable file is kept and never overwritten."""
import json
from dd_viewer.backend.settings.ui_layout_storage import _check_root, write_json_atomic
from dd_viewer.shared.models.glossary import MAX_TERMS, Term

FILE_NAME = "glossary.json"
MAX_BYTES = 16 * 1024 * 1024
_FIELDS = ("reference", "language", "source", "target", "fixed", "note")


class GlossaryStorage:
    """``root`` None keeps the list in memory."""

    def __init__(self, root=None):
        self._root = _check_root(root) if root is not None else None
        self._terms, self.load_failed = (), False
        if self._root is None:
            return
        path = self._root / FILE_NAME
        try:
            if path.exists():
                if path.is_symlink() or path.stat().st_size > MAX_BYTES:
                    raise ValueError("glossary file")
                rows = json.loads(path.read_text(encoding="utf-8"))["terms"]
                self._terms = tuple(Term(**{k: row[k] for k in _FIELDS}) for row in rows)
        except (OSError, ValueError, TypeError, KeyError):
            self.load_failed = True

    def load(self):
        return self._terms

    def save(self, terms):
        terms = tuple(terms)
        if self.load_failed:
            raise OSError("the word list could not be read; it is not overwritten")
        if len(terms) > MAX_TERMS:
            raise ValueError("too many terms")
        if self._root is not None:
            write_json_atomic(self._root, self._root / FILE_NAME,
                {"version": 1, "terms": [{k: getattr(t, k) for k in _FIELDS} for t in terms]}, max_bytes=MAX_BYTES)
        self._terms = terms
