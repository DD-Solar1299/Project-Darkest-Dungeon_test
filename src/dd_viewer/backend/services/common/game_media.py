"""Sounds, videos and what connects them, from the registered files (read only)."""
from dd_viewer.backend.parser.media_files import event_rows, list_when, load_order, read_bank
from dd_viewer.backend.resources.media import MediaChanged, read_media
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.game_media import BankAnswer, MediaList, MediaRow, SoundEvent, kind_of
from dd_viewer.shared.models.resource_browser import MAX_MEDIA_BYTES, PLAYABLE
from dd_viewer.shared.models.snapshot import Verification

MAX_LIST = 4 * 1024 * 1024


def _failure(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.IDENTITY, Severity.ERROR, key),))


class GameMediaService:
    def __init__(self, store):
        self._store = store

    def list(self, sources, scopes, cancelled):
        by_id, media, places, events, unreadable = {s.ref.source_id: s for s in scopes}, [], {}, [], []
        paths = {}
        for source_id, label in sources:
            for entry in self._store.list_inventory(source_id):
                path = entry.ref.path
                name = path.casefold()
                if kind_of(name) is not None:
                    media.append((source_id, label, entry))
                    paths.setdefault(name, []).append(source_id)
                elif name.endswith(".sub"):
                    places.setdefault((source_id, name[:-4] + ".ogv"), []).append(path)
                elif name.endswith((".load_order.json", ".guid_overrides.json")):
                    if cancelled():
                        return Result(ResultStatus.CANCELLED)
                    try:
                        raw = read_media(by_id[source_id], entry.ref, max_bytes=MAX_LIST)
                        if name.endswith(".load_order.json"):
                            folder = name.rpartition("/")[0]
                            for bank in load_order(raw):
                                places.setdefault((source_id, f"{folder}/{bank.casefold()}"), []).append(path)
                        else:
                            events += [SoundEvent(e, g, list_when(path), path, label) for e, g in event_rows(raw)]
                    except (OSError, ValueError):
                        unreadable.append(path)
        rows = tuple(MediaRow(source_id, label, e.ref.path, kind_of(e.ref.path), e.size_bytes,
            e.ref.path.casefold().endswith(PLAYABLE), tuple(places.get((source_id, e.ref.path.casefold()), ())),
            sum(s != source_id for s in paths[e.ref.path.casefold()])) for source_id, label, e in media)
        return Result(ResultStatus.OK, MediaList(tuple(sorted(rows, key=lambda r: (r.kind, r.path.casefold(), r.source_label))),
            tuple(events), tuple(unreadable), self._store.revision), verification=Verification.UNVERIFIED)

    def bank(self, filters, sources, scopes):
        """What one registered bank holds."""
        path, wanted = str(filters.get("path") or ""), str(filters.get("source") or "")
        for source_id, _ in sources:
            if str(source_id) != wanted:
                continue
            for entry in self._store.list_inventory(source_id):
                if entry.ref.path == path:
                    if entry.size_bytes > MAX_MEDIA_BYTES:
                        return _failure(ErrorCode.UNSUPPORTED, "alpha.resource.media_limit")
                    try:
                        raw = read_media(next(s for s in scopes if s.ref.source_id == source_id), entry.ref, max_bytes=MAX_MEDIA_BYTES)
                        return Result(ResultStatus.OK, BankAnswer(source_id, path, read_bank(raw)), verification=Verification.UNVERIFIED)
                    except MediaChanged:
                        return _failure(ErrorCode.STALE_REVISION, "alpha.resource.media_unreadable")
                    except (OSError, ValueError):
                        return _failure(ErrorCode.RESOURCE_MISSING, "alpha.resource.sound.bank_unreadable")
        return _failure(ErrorCode.NOT_FOUND, "alpha.resource.file_missing")
