"""Animation sets and skill effects of the registered sources (read only)."""
from dd_viewer.backend.parser.animations import MAX_ART, skill_effects
from dd_viewer.backend.resources.media import read_media
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.game_animations import AnimationPage, AnimationSet, ArtFile, SetFiles
from dd_viewer.shared.models.snapshot import Verification

MAX_SET_BYTES = 64 * 1024 * 1024
MAX_ARTS = 32 * 1024 * 1024


def _failure(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.IDENTITY, Severity.ERROR, key),))


def list_sets(inventory):
    """``inventory``: the resource browser's lookups; a mod's set may use pictures of another source."""
    out = []
    for item in inventory.files:
        if not item.path.casefold().endswith(".skel"):
            continue
        atlas = next(iter(inventory.partner(item)), None)
        homes = [(name, inventory.find_page(atlas, name)) for name in inventory.pages(atlas)] if atlas is not None else []
        pages = tuple((name, tuple(dict.fromkeys(f.path for f in found))) for name, found in homes)
        version = item.observation.metadata.get("header_version") if item.observation is not None else None
        out.append(AnimationSet(item.source_id, item.label, item.path, atlas.path if atlas else None, pages, str(version or ""),
            tuple(dict.fromkeys((f.source_id, f.path) for f in (item, *((atlas,) if atlas else ()), *(f for _, found in homes for f in found))))))
    return tuple(out)


def list_animations(inventory, scopes, revision, cancelled):
    by_id, arts, unreadable, total = {s.ref.source_id: s for s in scopes}, [], [], 0
    for item in inventory.files:
        if not item.path.casefold().endswith(".art.darkest"):
            continue
        if cancelled():
            return Result(ResultStatus.CANCELLED)
        try:
            if total + item.entry.size_bytes > MAX_ARTS:
                raise ValueError("too much")
            raw = read_media(by_id[item.source_id], item.entry.ref, max_bytes=MAX_ART)
            total += len(raw)
            if skill_effects(raw):
                arts.append(ArtFile(item.source_id, item.label, item.path, raw))
        except (OSError, ValueError):
            unreadable.append(item.path)
    return Result(ResultStatus.OK, AnimationPage(list_sets(inventory), tuple(arts), tuple(unreadable), revision),
        verification=Verification.UNVERIFIED)


def set_files(inventory, scopes, filters):
    """The bytes of the set with filters ``path`` (its skeleton) and ``source``."""
    path, source = str(filters.get("path") or ""), str(filters.get("source") or "")
    item = next((f for f in inventory.by_path.get(path.casefold(), ()) if str(f.source_id) == source and path.casefold().endswith(".skel")), None)
    atlas = next(iter(inventory.partner(item)), None) if item is not None else None
    if atlas is None:
        return _failure(ErrorCode.NOT_FOUND, "alpha.resource.motion.not_complete")
    pages = [(name, next(iter(inventory.find_page(atlas, name)), None)) for name in inventory.pages(atlas)]
    if not pages or any(f is None for _, f in pages):
        return _failure(ErrorCode.NOT_FOUND, "alpha.resource.motion.not_complete")
    if sum(f.entry.size_bytes for f in (item, atlas, *(f for _, f in pages))) > MAX_SET_BYTES:
        return _failure(ErrorCode.UNSUPPORTED, "alpha.resource.book.too_much")
    by_id = {s.ref.source_id: s for s in scopes}

    def read(f):
        return read_media(by_id[f.source_id], f.entry.ref, max_bytes=MAX_SET_BYTES)
    try:
        found = SetFiles(item.path, read(item), read(atlas), tuple((name, read(f)) for name, f in pages))
    except (OSError, ValueError):
        return _failure(ErrorCode.STALE_REVISION, "alpha.resource.media_unreadable")
    return Result(ResultStatus.OK, found, verification=Verification.UNVERIFIED)
