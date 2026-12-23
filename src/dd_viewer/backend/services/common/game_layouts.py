"""The layout files of the registered sources, with their bytes (read only)."""
from dd_viewer.backend.parser.layouts import MAX_LAYOUT, read_fields
from dd_viewer.backend.resources.media import read_media
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.models.game_layouts import LayoutFile, LayoutPage, is_layout
from dd_viewer.shared.models.snapshot import Verification

MAX_TOTAL = 32 * 1024 * 1024
MAX_PICTURES = 40


class GameLayoutService:
    def __init__(self, store):
        self._store = store

    def list(self, sources, scopes, cancelled):
        by_id, files, unreadable, total = {s.ref.source_id: s for s in scopes}, [], [], 0
        for source_id, label in sources:
            entries = self._store.list_inventory(source_id)
            found = [e for e in entries if is_layout(e.ref.path)]
            folders = {e.ref.path.casefold().rpartition("/")[0]: [] for e in found}
            for e in entries if found else ():
                name = e.ref.path.casefold()
                if name.endswith(".png") and name.rpartition("/")[0] in folders:
                    folders[name.rpartition("/")[0]].append(e.ref.path)
            for e in found:
                if cancelled():
                    return Result(ResultStatus.CANCELLED)
                path = e.ref.path
                try:
                    if total + e.size_bytes > MAX_TOTAL:
                        raise ValueError("too much")
                    raw = read_media(by_id[source_id], e.ref, max_bytes=MAX_LAYOUT)
                    read_fields(raw)
                except (OSError, ValueError):
                    unreadable.append(path)
                    continue
                total += len(raw)
                pictures = sorted(folders[path.casefold().rpartition("/")[0]], key=str.casefold)
                files.append(LayoutFile(source_id, label, path, raw, tuple(pictures[:MAX_PICTURES])))
        files.sort(key=lambda f: (f.path.casefold(), f.source_label))
        return Result(ResultStatus.OK, LayoutPage(tuple(files), tuple(unreadable), self._store.revision),
            verification=Verification.UNVERIFIED)
