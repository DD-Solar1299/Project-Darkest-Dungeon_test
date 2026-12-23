"""The user's own wording for the program's screens: app-data copies, and files to hand over and take back."""
import json
from pathlib import Path

from dd_viewer.backend.settings.new_file import refused_folder, write_new
from dd_viewer.backend.settings.ui_layout_storage import _check_root, write_json_atomic
from dd_viewer.shared.models.ui_words import MAX_FILE_BYTES, WordsError, parse_words, words_json

FOLDER = "ui_words"


def _read(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
        raise WordsError("format")
    return json.loads(path.read_text(encoding="utf-8-sig"))


class UiWordsService:
    def __init__(self, app_root=None, protected=()):
        self.root = _check_root(app_root) / FOLDER if app_root is not None else None
        self.guard = tuple(protected)      # folders a file is never written to

    def load(self, english, languages):
        """language -> {key: text}. A file that cannot be read is skipped and left where it is."""
        out = {}
        for language in languages:
            path = self.root / (language + ".json") if self.root is not None else None
            if path is None or not path.exists():
                continue
            try:
                found = parse_words(_read(path), english, (language,))
            except (OSError, ValueError, RecursionError):
                continue
            if found.words:
                out[language] = found.words
        return out

    def save(self, language, words, english):
        """Raises OSError or ValueError; without an app folder the words last for this session."""
        if self.root is not None:
            write_json_atomic(self.root, self.root / (language + ".json"), words_json(language, words, english),
                              max_bytes=MAX_FILE_BYTES)

    def read_file(self, path, english, languages):
        """WordsFile, or WordsError."""
        try:
            return parse_words(_read(path), english, languages)
        except WordsError:
            raise
        except (OSError, ValueError, RecursionError):
            raise WordsError("format") from None

    def write_file(self, folder, language, words, english):
        """{"path", "refused"}: a new file in the picked folder; nothing is overwritten."""
        refused = refused_folder(folder, guard=self.guard)
        if refused:
            return {"path": None, "refused": refused}
        text = json.dumps(words_json(language, words, english), ensure_ascii=False, indent=1)
        return {"path": str(write_new(folder, "dd-viewer-words-" + language, ".json", text.encode("utf-8"))), "refused": None}


def create(app_root=None):
    from dd_viewer.bootstrap import _export_guard
    from dd_viewer.modules import app_context
    return UiWordsService(app_root, _export_guard(app_context().protected_roots, app_root))
