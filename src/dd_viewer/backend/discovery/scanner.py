"""I02: explicit source inventory, no DB or parser calls."""
import os
import stat
from pathlib import Path
from uuid import uuid4

from dd_viewer.backend.io_readonly import checked_path, under, digest_checked, UnsafePath, signature
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.models.file_ref import FileRef, FileType, ReadStatus
from dd_viewer.shared.models.identity import Fingerprint, require_revision
from dd_viewer.shared.models.inventory import FileKind, ScanMode, HashStatus, ScanStatus, DeltaKind, FileEntry, FileDelta, ScanReport

CLASSIFIER_VERSION = "3"
_SUFFIXES = (
    (".info.darkest", FileKind.HERO_INFO, FileType.INFO_DARKEST),
    (".art.darkest", FileKind.HERO_ART, FileType.ART_DARKEST),
    (".effects.darkest", FileKind.EFFECT, FileType.OTHER),
    (".darkest", FileKind.DARKEST, FileType.OTHER),
    (".buffs.json", FileKind.BUFF, FileType.OTHER),
    (".upgrades.json", FileKind.UPGRADE, FileType.OTHER),
    (".entries.trinkets.json", FileKind.TRINKET, FileType.OTHER),
    (".sets.trinkets.json", FileKind.TRINKET_SET, FileType.OTHER),
    ("quirk_library.json", FileKind.QUIRK_LIBRARY, FileType.OTHER),
    ("party_name_library.json", FileKind.PARTY_LIBRARY, FileType.OTHER),
    (".town_events.events.json", FileKind.TOWN_EVENT, FileType.OTHER),
    (".json", FileKind.JSON, FileType.OTHER),
    (".string_table.xml", FileKind.LOCALIZATION, FileType.OTHER),
    (".loc2", FileKind.LOCALIZATION, FileType.OTHER),
    (".loc", FileKind.LOCALIZATION, FileType.OTHER),
    (".xml", FileKind.XML, FileType.OTHER),
    (".png", FileKind.RESOURCE, FileType.TEXTURE_PNG),
    (".atlas", FileKind.RESOURCE, FileType.ATLAS),
    (".skel", FileKind.RESOURCE, FileType.SKEL),
)


def classify(path):
    name = path.rsplit("/", 1)[-1].casefold()
    if name == "project.xml":
        return FileKind.MOD_METADATA, FileType.OTHER
    if name == "modfiles.txt":
        return FileKind.MANIFEST, FileType.OTHER
    for suffix, kind, file_type in _SUFFIXES:
        if name.endswith(suffix):
            return kind, file_type
    return FileKind.OTHER, FileType.OTHER


def scan(scope: SourceScope, *, generation: int, previous=(), mode=ScanMode.FULL, cancelled=lambda: False, classifier_version=CLASSIFIER_VERSION):
    require_revision(generation, "generation")
    if not isinstance(mode, ScanMode):
        raise TypeError("typed scan mode required")
    previous = tuple(previous)
    if any(e.ref.source_id != scope.ref.source_id for e in previous):
        raise ValueError("previous inventory source mismatch")
    old = {e.ref.path: e for e in previous}
    if len(old) != len(previous):
        raise ValueError("duplicate previous path")
    entries, diagnostics, deltas = [], [], []
    folded = {}
    visited_dirs = {}
    exclusions = tuple(x.casefold() for x in scope.exclusions)

    def report(status, complete):
        if status is ScanStatus.CANCELLED:
            return ScanReport(uuid4(), scope.ref.source_id, scope.ref.source_revision, generation, (), (), False, tuple(diagnostics), status)
        observed = {e.ref.path for e in entries}
        for path in old.keys() - observed:
            deltas.append(FileDelta(path, DeltaKind.REMOVED if complete else DeltaKind.UNKNOWN))
        return ScanReport(uuid4(), scope.ref.source_id, scope.ref.source_revision, generation,
            tuple(sorted(entries, key=lambda e: e.ref.path)), tuple(sorted(deltas, key=lambda d: d.path)), complete, tuple(diagnostics), status)

    try:
        root = checked_path(scope.root, directory=True)
        root_stat = root.lstat()
        if scope.root_identity is not None and scope.root_identity != (root_stat.st_dev, root_stat.st_ino):
            raise UnsafePath("source root changed")
    except (OSError, ValueError):
        diagnostics.append("source unavailable")
        return report(ScanStatus.FAILED, False)

    stack = [""]
    try:
        while stack:
            if cancelled():
                raise InterruptedError
            prefix = stack.pop()
            try:
                folder = root if not prefix else under(root, prefix, directory=True)
                visited_dirs[prefix] = signature(folder.lstat())
                with os.scandir(folder) as children:
                    names = sorted((c.name for c in children), key=lambda n: (n.casefold(), n))
            except (OSError, ValueError):
                diagnostics.append("directory unavailable:" + prefix)
                continue
            for name in names:
                if cancelled():
                    raise InterruptedError
                path = f"{prefix}/{name}" if prefix else name
                key = path.casefold()
                if any(key == e or key.startswith(e + "/") for e in exclusions):
                    continue
                if key in folded and folded[key] != path:
                    diagnostics.append("case collision:" + path)
                    continue
                folded[key] = path
                try:
                    candidate = root.joinpath(*path.split("/"))
                    st = candidate.lstat()
                    if stat.S_ISDIR(st.st_mode):
                        under(root, path, directory=True)
                        stack.append(path)
                        continue
                    under(root, path)
                    previous_entry = old.get(path)
                    kind, file_type = classify(path)
                    metadata_same = previous_entry is not None and (
                        previous_entry.size_bytes, previous_entry.mtime_ns, previous_entry.file_identity
                    ) == (st.st_size, st.st_mtime_ns, (st.st_dev, st.st_ino))
                    if mode is ScanMode.INCREMENTAL and metadata_same and previous_entry.ref.fingerprint is not None:
                        fingerprint = previous_entry.ref.fingerprint
                        hash_status = HashStatus.METADATA_ONLY
                    else:
                        digest, st = digest_checked(root, path, cancelled=cancelled)
                        fingerprint = Fingerprint(digest)
                        hash_status = HashStatus.VERIFIED
                    ref = FileRef(path, file_type=file_type, source=scope.ref.source_type, exists=True,
                        source_id=scope.ref.source_id, read_status=ReadStatus.PRESENT, fingerprint=fingerprint)
                    entry = FileEntry(ref, kind, tuple(path.split("/")[:-1]), st.st_size, st.st_mtime_ns,
                        (st.st_dev, st.st_ino), hash_status, classifier_version)
                    if previous_entry is None:
                        change = DeltaKind.ADDED
                    elif previous_entry.classifier_version != classifier_version or previous_entry.kind != kind:
                        change = DeltaKind.RECLASSIFIED
                    elif previous_entry.ref.fingerprint != fingerprint:
                        change = DeltaKind.MODIFIED
                    else:
                        change = DeltaKind.UNCHANGED
                    entries.append(entry)
                    deltas.append(FileDelta(path, change))
                except InterruptedError:
                    raise
                except (OSError, ValueError):
                    diagnostics.append("entry unavailable:" + path)
        # Recheck enumerated directory and file metadata before declaring coverage.
        # This catches observed mutations, not an OS handle/race safety proof.
        for relative, before in visited_dirs.items():
            if cancelled():
                raise InterruptedError
            try:
                folder = root if not relative else under(root, relative, directory=True)
                if signature(folder.lstat()) != before:
                    diagnostics.append("directory changed:" + relative)
            except (OSError, ValueError):
                diagnostics.append("directory changed or unavailable:" + relative)
        for entry in entries:
            if cancelled():
                raise InterruptedError
            try:
                after = under(root, entry.ref.path).lstat()
                if (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns) != (*entry.file_identity, entry.size_bytes, entry.mtime_ns):
                    diagnostics.append("file changed:" + entry.ref.path)
            except (OSError, ValueError):
                diagnostics.append("file changed or unavailable:" + entry.ref.path)
        root_after = checked_path(root, directory=True).lstat()
        if (root_after.st_dev, root_after.st_ino) != (root_stat.st_dev, root_stat.st_ino):
            diagnostics.append("source root changed")
        complete = not diagnostics
        return report(ScanStatus.SUCCEEDED if complete else ScanStatus.PARTIAL, complete)
    except InterruptedError:
        diagnostics.append("cancelled")
        return report(ScanStatus.CANCELLED, False)
    except (OSError, UnsafePath):
        diagnostics.append("source changed or unavailable")
        return report(ScanStatus.FAILED, False)
