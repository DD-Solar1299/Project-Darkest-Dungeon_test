"""I01: explicit root and Steam metadata candidate discovery.
Does not persist settings, infer engine precedence or inspect saves.
"""
from dataclasses import dataclass, field
from pathlib import Path
import re

from dd_viewer.backend.io_readonly import checked_path, read_checked, UnsafePath
from dd_viewer.shared.models.identity import SourceType, SourceStatus

CONTENT = ("heroes", "effects", "shared", "localization", "dlc", "features", "modes", "upgrades", "trinkets", "campaign", "dungeons", "curios", "monsters")


@dataclass(frozen=True, slots=True)
class SourceCandidate:
    path: Path = field(repr=False)
    source_type: SourceType
    status: SourceStatus
    provider: str = "manual"
    reasons: tuple[str, ...] = ()
    exclusions: tuple[str, ...] = ()
    folder_name: str | None = None
    build_id: str | None = None
    root_identity: tuple[int, int] | None = None


def inspect_root(path: Path, source_type: SourceType, *, provider="manual", build_id=None):
    p = Path(path)
    if source_type not in (SourceType.BASE_GAME, SourceType.LOCAL_MOD, SourceType.STEAM_MOD, SourceType.USER_CUSTOM):
        raise ValueError("separate source scope not enabled")
    try:
        root = checked_path(p, directory=True)
        info = root.lstat()
        identity = (info.st_dev, info.st_ino)
        names = {x.name for x in root.iterdir()}
        if not names:
            status = SourceStatus.EMPTY if source_type is not SourceType.BASE_GAME else SourceStatus.INVALID
            return SourceCandidate(p, source_type, status, provider, ("empty",), folder_name=p.name, build_id=build_id, root_identity=identity)
        markers = []
        for name in CONTENT:
            if name in names:
                checked_path(root / name, directory=True)
                markers.append(name)
        if source_type is SourceType.BASE_GAME:
            if not {"heroes", "effects", "shared"}.issubset(markers):
                return SourceCandidate(p, source_type, SourceStatus.INVALID, provider, ("missing game structure",), build_id=build_id)
            binaries = []
            for rel in ("Darkest.exe", "_windows/Darkest.exe"):
                try:
                    read_checked(root, rel, max_bytes=0)
                except FileNotFoundError:
                    continue
                except ValueError as e:
                    if str(e) != "read limit exceeded":
                        raise
                    binaries.append(rel)
            # Candidate only: exact executable/platform and content validation remain separate.
            return SourceCandidate(p, source_type, SourceStatus.CANDIDATE, provider,
                ("structure:" + ",".join(markers), "binary_candidate:" + ",".join(binaries)),
                ("mods",) if "mods" in names else (), p.name, build_id, identity)
        if "project.xml" in names:
            read_checked(root, "project.xml", max_bytes=1024 * 1024)
            markers.append("project.xml")
        if "modfiles.txt" in names:
            read_checked(root, "modfiles.txt", max_bytes=8 * 1024 * 1024)
            markers.append("modfiles.txt")
        return SourceCandidate(p, source_type, SourceStatus.CANDIDATE if markers else SourceStatus.INVALID,
            provider, tuple(markers) or ("unrecognized structure",), folder_name=p.name, build_id=build_id, root_identity=identity)
    except FileNotFoundError:
        status, reason = SourceStatus.MISSING, "missing"
    except PermissionError:
        status, reason = SourceStatus.INACCESSIBLE, "inaccessible"
    except (OSError, ValueError):
        status, reason = SourceStatus.INVALID, "unsafe or unreadable structure"
    return SourceCandidate(p, source_type, status, provider, (reason,), build_id=build_id)


def parse_vdf(text: str):
    """Bounded quoted VDF subset, preserves duplicate keys as ordered pairs."""
    if len(text) > 2_000_000:
        raise ValueError("metadata limit")
    pattern = re.compile(r'\s+|//[^\r\n]*|"((?:\\.|[^"\\])*)"|[{}]')
    tokens = []
    pos = 0
    while pos < len(text):
        m = pattern.match(text, pos)
        if not m:
            raise ValueError("unsupported VDF token")
        pos = m.end()
        if m.group(1) is not None:
            tokens.append(("value", re.sub(r'\\([\\"])', r'\1', m.group(1))))
        elif m.group() in ("{", "}"):
            tokens.append((m.group(), ""))
    cursor = 0
    def block(depth=0):
        nonlocal cursor
        if depth > 16:
            raise ValueError("metadata depth")
        rows = []
        while cursor < len(tokens):
            kind, key = tokens[cursor]
            cursor += 1
            if kind == "}" and depth:
                return rows
            if kind != "value" or cursor >= len(tokens):
                raise ValueError("invalid VDF pair")
            kind, value = tokens[cursor]
            cursor += 1
            if kind == "{":
                value = block(depth + 1)
            elif kind != "value":
                raise ValueError("invalid VDF value")
            rows.append((key, value))
        if depth:
            raise ValueError("unclosed VDF")
        return rows
    return block()


def _one(rows, key):
    values = [v for k, v in rows if k.casefold() == key.casefold()]
    if len(values) != 1:
        raise ValueError("missing or duplicate metadata key")
    return values[0]


def steam_library_paths(text):
    rows = _one(parse_vdf(text), "libraryfolders")
    if not isinstance(rows, list):
        raise ValueError("invalid library list")
    paths = []
    for key, value in rows:
        if key.isdecimal():
            path = _one(value, "path") if isinstance(value, list) else value
            if not isinstance(path, str):
                raise ValueError("invalid library path")
            paths.append(path)
    return tuple(paths)


def steam_manifest(text):
    rows = _one(parse_vdf(text), "AppState")
    if not isinstance(rows, list) or _one(rows, "appid") != "262060":
        raise ValueError("unexpected Steam app")
    folder = _one(rows, "installdir")
    if not isinstance(folder, str) or not folder or folder in (".", "..") or any(c in folder for c in "/\\:"):
        raise ValueError("unsafe install folder")
    build = _one(rows, "buildid")
    if not isinstance(build, str):
        raise ValueError("invalid build")
    return folder, build


def steam_candidates(libraries):
    """Only caller-selected library roots; malformed metadata is reported per library."""
    candidates, diagnostics = [], []
    for library in libraries:
        try:
            root = checked_path(Path(library), directory=True)
            raw = read_checked(root, "steamapps/appmanifest_262060.acf", max_bytes=2_000_000)
            folder, build = steam_manifest(raw.decode("utf-8-sig"))
            candidates.append(inspect_root(root / "steamapps" / "common" / folder, SourceType.BASE_GAME, provider="steam", build_id=build))
        except (OSError, ValueError):
            diagnostics.append("manifest missing, unreadable or invalid")
        workshop = Path(library) / "steamapps" / "workshop" / "content" / "262060"
        try:
            checked_path(workshop, directory=True)
            for child in sorted(workshop.iterdir(), key=lambda p: (p.name.casefold(), p.name)):
                if child.is_dir():
                    candidates.append(inspect_root(child, SourceType.STEAM_MOD, provider="steam"))
        except (OSError, ValueError):
            diagnostics.append("workshop unavailable")
    return tuple(candidates), tuple(diagnostics)


def local_mod_candidates(container):
    """Enumerate explicit container children, preserving empty and nonstandard candidates."""
    root = checked_path(Path(container), directory=True)
    return tuple(inspect_root(child, SourceType.LOCAL_MOD)
        for child in sorted(root.iterdir(), key=lambda p: (p.name.casefold(), p.name))
        if child.is_dir())
