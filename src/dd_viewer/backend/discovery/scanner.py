"""I02: explicit source inventory, no DB or parser calls."""
from concurrent.futures import ThreadPoolExecutor
import os
import stat
from pathlib import Path
from uuid import uuid4

from dd_viewer.backend.io_readonly import checked_path, under, digest_checked, UnsafePath, signature
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.models.file_ref import FileRef, FileType, ReadStatus
from dd_viewer.shared.models.identity import Fingerprint, require_revision
from dd_viewer.shared.models.inventory import FileKind, ScanMode, HashStatus, ScanStatus, DeltaKind, FileEntry, FileDelta, ScanReport

CLASSIFIER_VERSION = "6"
# Opening and reading files is what takes the time (virus scanners check every open), and both
# release the interpreter lock, so a few files are read at once.
READERS = 4
OBSERVE_BYTES = 32 * 1024 * 1024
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
    parts = path.casefold().split("/")
    name = parts[-1]
    directories = parts[:-1]
    # Same suffix is used for monster definitions. V1 has no monster
    # normalization contract; preserve these as generic parsed DARKest files.
    # The nearest explicit actor domain wins, never a filename substring.
    actor_domain = next((p for p in reversed(directories) if p in ("heroes", "monsters")), None)
    if actor_domain == "monsters" and name.endswith(".info.darkest"):
        return FileKind.MONSTER_INFO, FileType.OTHER
    if actor_domain == "monsters" and name.endswith(".art.darkest"):
        return FileKind.MONSTER_ART, FileType.OTHER
    # Catalog domains: explicit folder + suffix, observed in the base install
    # (dungeons/<d>/<d>.dungeon.json, <d>[.N].mash.darkest, <d>.props.darkest,
    # campaign/town/buildings/<b>/<b>.building.json).
    if "dungeons" in directories:
        if name.endswith(".dungeon.json"):
            return FileKind.DUNGEON, FileType.OTHER
        if name.endswith(".mash.darkest"):
            return FileKind.DUNGEON_MASH, FileType.OTHER
        if name.endswith(".props.darkest"):
            return FileKind.DUNGEON_PROPS, FileType.OTHER
    if "buildings" in directories and name.endswith(".building.json"):
        return FileKind.TOWN_BUILDING, FileType.OTHER
    # curios/curio_type_library.csv (spreadsheet export, one block per curio) and
    # curios/curio_props.csv (dungeon prop name -> curio type), observed in the base install.
    if "curios" in directories:
        if name.endswith("curio_type_library.csv"):
            return FileKind.CURIO_LIBRARY, FileType.OTHER
        if name.endswith("curio_props.csv"):
            return FileKind.CURIO_PROPS, FileType.OTHER
    # Installation starting-save templates are not domain definition arrays.
    # They are generic JSON observations, never live Save registration.
    if name.endswith(".json") and any(
            a == "scripts" and b == "starting_save"
            for a, b in zip(directories, directories[1:])):
        return FileKind.JSON, FileType.OTHER
    if name == "project.xml":
        return FileKind.MOD_METADATA, FileType.OTHER
    if name == "modfiles.txt":
        return FileKind.MANIFEST, FileType.OTHER
    for suffix, kind, file_type in _SUFFIXES:
        if name.endswith(suffix):
            return kind, file_type
    return FileKind.OTHER, FileType.OTHER


def scan(scope: SourceScope, *, generation: int, previous=(), mode=ScanMode.FULL, cancelled=lambda: False, classifier_version=CLASSIFIER_VERSION,
        observe=None):
    """``observe(entry, raw)`` gets the verified bytes of each resource file up to OBSERVE_BYTES, so they
    are not read again later. It runs in a reader thread, one file per call."""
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
    exclusions = scope.read_exclusions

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

    def entry_of(path, kind, file_type, st, fingerprint, hash_status):
        ref = FileRef(path, file_type=file_type, source=scope.ref.source_type, exists=True,
            source_id=scope.ref.source_id, read_status=ReadStatus.PRESENT, fingerprint=fingerprint)
        return FileEntry(ref, kind, tuple(path.split("/")[:-1]), st.st_size, st.st_mtime_ns,
            (st.st_dev, st.st_ino), hash_status, classifier_version)

    def read_verified(path, kind, file_type, st):
        # digest_checked already performs checked_path/under, handle identity and post-read path
        # rechecks. Avoid a redundant walk of all ancestors for verified reads.
        initial = signature(st)
        keep = [] if observe is not None and kind is FileKind.RESOURCE and st.st_size <= OBSERVE_BYTES else None
        digest, st = digest_checked(root, path, cancelled=cancelled, keep=keep)
        if signature(st) != initial:
            raise UnsafePath("entry changed before hashing")
        entry = entry_of(path, kind, file_type, st, Fingerprint(digest), HashStatus.VERIFIED)
        if keep is not None:
            observe(entry, b"".join(keep))
        return entry

    stack = [""]
    readers = ThreadPoolExecutor(READERS, thread_name_prefix="scan")
    try:
        while stack:
            if cancelled():
                raise InterruptedError
            prefix = stack.pop()
            try:
                folder = root if not prefix else under(root, prefix, directory=True)
                before_dir = signature(folder.lstat())
                with os.scandir(folder) as children:
                    names = sorted((c.name for c in children), key=lambda n: (n.casefold(), n))
                visited_dirs[prefix] = (before_dir, tuple(names))
            except (OSError, ValueError):
                diagnostics.append("directory unavailable:" + prefix)
                continue
            waiting = []                       # (path, kind, future or ready entry) in name order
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
                    previous_entry = old.get(path)
                    kind, file_type = classify(path)
                    metadata_same = previous_entry is not None and (
                        previous_entry.size_bytes, previous_entry.mtime_ns, previous_entry.file_identity
                    ) == (st.st_size, st.st_mtime_ns, (st.st_dev, st.st_ino))
                    if mode is ScanMode.INCREMENTAL and metadata_same and previous_entry.ref.fingerprint is not None:
                        checked = under(root, path).lstat()
                        if signature(checked) != signature(st):
                            raise UnsafePath("entry changed before metadata reuse")
                        waiting.append((path, kind, entry_of(path, kind, file_type, st,
                            previous_entry.ref.fingerprint, HashStatus.METADATA_ONLY)))
                    else:
                        waiting.append((path, kind, readers.submit(read_verified, path, kind, file_type, st)))
                except InterruptedError:
                    raise
                except (OSError, ValueError):
                    diagnostics.append("entry unavailable:" + path)
            for path, kind, item in waiting:
                try:
                    entry = item if isinstance(item, FileEntry) else item.result()
                except InterruptedError:
                    raise
                except (OSError, ValueError):
                    diagnostics.append("entry unavailable:" + path)
                    continue
                previous_entry = old.get(path)
                if previous_entry is None:
                    change = DeltaKind.ADDED
                elif previous_entry.classifier_version != classifier_version or previous_entry.kind != kind:
                    change = DeltaKind.RECLASSIFIED
                elif previous_entry.ref.fingerprint != entry.ref.fingerprint:
                    change = DeltaKind.MODIFIED
                else:
                    change = DeltaKind.UNCHANGED
                entries.append(entry)
                deltas.append(FileDelta(path, change))
        # Recheck enumerated directory and file metadata before declaring coverage.
        # This catches observed mutations, not an OS handle/race safety proof.
        for relative, (before, names) in visited_dirs.items():
            if cancelled():
                raise InterruptedError
            try:
                folder = checked_path(root, directory=True) if not relative else under(root, relative, directory=True)
                after = signature(folder.lstat())
                # Directory allocation size is not content length on Windows.
                # Always re-enumerate the same directory and verify identity and
                # mtime around enumeration; membership changes remain fatal.
                current_names = None
                if before[:2] == after[:2]:
                    with os.scandir(folder) as children:
                        current_names = {c.name for c in children}
                    final = signature(folder.lstat())
                else:
                    final = after
                stable = (before[:2] == after[:2] == final[:2]
                    and before[3] == after[3] == final[3]
                    and current_names == set(names))
                if not stable:
                    diagnostics.append("directory changed:" + relative)
                    fields = ",".join(label for label, a, b in zip(
                        ("device", "inode", "size", "mtime_ns"), before, final) if a != b)
                    detail = "directory change detail:" + relative + " fields=" + fields
                    # Reuse the observed membership; never enumerate again
                    # after detecting that the directory was replaced.
                    if current_names is not None:
                        previous_names = set(names)
                        detail += f" added={len(current_names - previous_names)} removed={len(previous_names - current_names)}"
                    diagnostics.append(detail)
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
    finally:
        readers.shutdown(cancel_futures=True)


def unchanged(scope: SourceScope, inventory, *, cancelled=lambda: False):
    """True when the folder holds exactly the files of ``inventory`` with the same size and date.

    A quick look for the start of the program: directory listings only, no file is opened. A change that keeps
    size and date is not seen; a refresh always verifies the content.
    """
    left = {e.ref.path: (e.size_bytes, e.mtime_ns) for e in inventory}
    exclusions = scope.read_exclusions
    stack = [""]
    try:
        while stack:
            if cancelled():
                raise InterruptedError
            prefix = stack.pop()
            with os.scandir(scope.root / prefix if prefix else scope.root) as children:
                for child in children:
                    path = f"{prefix}/{child.name}" if prefix else child.name
                    key = path.casefold()
                    if any(key == e or key.startswith(e + "/") for e in exclusions):
                        continue
                    if child.is_dir(follow_symlinks=False):
                        stack.append(path)
                        continue
                    st = child.stat(follow_symlinks=False)
                    if left.pop(path, None) != (st.st_size, st.st_mtime_ns):
                        return False
    except OSError as error:
        if isinstance(error, InterruptedError):
            raise
        return False
    return not left
