"""I01: explicit root and Steam metadata candidate discovery.
Does not persist settings, infer engine precedence or inspect saves.
"""
from dataclasses import dataclass, field
import os
from pathlib import Path
import re
import hashlib
import xml.etree.ElementTree as ET

from dd_viewer.backend.io_readonly import checked_path, read_checked, UnsafePath
from dd_viewer.shared.models.identity import SourceType, SourceStatus

CONTENT = ("heroes", "effects", "shared", "localization", "dlc", "features", "modes", "upgrades", "trinkets", "campaign", "dungeons", "curios", "monsters")

# Every data folder of an installed game. A pack that is copied over the game has only some of them.
GAME_FOLDERS = frozenset(("activity_log", "audio", "campaign", "colours", "curios", "cursors", "dlc", "dungeons",
    "effects", "fe_flow", "fonts", "fx", "game_over", "heroes", "inventory", "loading_screen", "localization", "loot",
    "maps", "modes", "monsters", "overlays", "panels", "props", "raid", "raid_results", "scripts", "scrolls",
    "shaders", "shared", "trinkets", "upgrades", "video"))
WHOLE_GAME = 25                      # this many of them = the game itself, not a pack
GAME_FOLDER, OVERWRITE = "game folder; register as base game", "overwrite pack"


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
    project_title: str | None = None
    published_file_id: str | None = None
    metadata_fingerprint: str | None = None


LINUX_PROGRAMS = ("_linux/darkest.bin.x86_64", "_linux/darkest.bin.x86")
# The macOS game keeps its data inside the program: Steam in _osx/Darkest.app, GOG in Darkest Dungeon.app.
MAC_DATA = ("Contents", "Resources", "data")


def in_mac_app(root):
    """Is this the data folder inside a macOS game program?"""
    root = Path(root)
    return root.parts[-3:] == MAC_DATA and root.parents[2].suffix.casefold() == ".app"


def game_data_folder(path):
    """The folder that holds heroes, effects and so on: ``path`` itself, or for the macOS game the data folder
    inside the program when the game folder or the program was picked. Only looked at, never searched deeper."""
    path = Path(path)
    if (path / "heroes").is_dir():
        return path
    try:
        apps = [path] if path.suffix.casefold() == ".app" else [
            c for folder in (path / "_osx", path) if folder.is_dir() for c in sorted(folder.iterdir()) if c.suffix.casefold() == ".app"]
    except OSError:
        return path
    found = [d for d in (app.joinpath(*MAC_DATA) for app in apps) if (d / "heroes").is_dir() and (d / "shared").is_dir()]
    return found[0] if len(found) == 1 else path


def _game_binaries(root):
    found = [".app"] if in_mac_app(root) else []
    for rel in ("Darkest.exe", "_windows/Darkest.exe", *LINUX_PROGRAMS):
        try:
            read_checked(root, rel, max_bytes=0)
        except FileNotFoundError:
            continue
        except ValueError as e:
            if str(e) != "read limit exceeded":
                raise
            found.append(rel)
    return found


def inspect_root(path: Path, source_type: SourceType, *, provider="manual", build_id=None):
    p = Path(path)
    if source_type not in (SourceType.BASE_GAME, SourceType.LOCAL_MOD, SourceType.STEAM_MOD, SourceType.USER_CUSTOM):
        raise ValueError("separate source scope not enabled")
    try:
        if p == p.parent:
            raise UnsafePath("drive/root-wide scope forbidden")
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
        game_structure = {"heroes", "effects", "shared"}.issubset(markers)
        if source_type is SourceType.BASE_GAME:
            if not game_structure:
                return SourceCandidate(p, source_type, SourceStatus.INVALID, provider, ("missing game structure",), build_id=build_id)
            binaries = _game_binaries(root)
            # Candidate only: exact executable/platform and content validation remain separate.
            return SourceCandidate(p, source_type, SourceStatus.CANDIDATE, provider,
                ("structure:" + ",".join(markers), "binary_candidate:" + ",".join(binaries)),
                ("mods",) if "mods" in names else (), p.name, build_id, identity)
        pack = (source_type is SourceType.USER_CUSTOM and "project.xml" not in names and "modfiles.txt" not in names
                and len(names & GAME_FOLDERS) < WHOLE_GAME)
        if pack:
            # Files meant to be copied over the game folder: no project.xml, the game's own folder layout.
            for name in sorted((names & GAME_FOLDERS) - set(CONTENT)):
                if (root / name).is_dir():
                    checked_path(root / name, directory=True)
                    markers.append(name)
            if markers:
                return SourceCandidate(p, source_type, SourceStatus.CANDIDATE, provider, (*markers, OVERWRITE),
                    folder_name=p.name, build_id=build_id, root_identity=identity)
        if game_structure and _game_binaries(root):
            # The game folder itself: as a mod it would mix the base game, its mods/ and DLC into one source.
            return SourceCandidate(p, source_type, SourceStatus.INVALID, provider, (GAME_FOLDER,),
                folder_name=p.name, build_id=build_id, root_identity=identity)
        title, published, fingerprint = None, None, None
        metadata_notes = []
        if "project.xml" in names:
            raw = read_checked(root, "project.xml", max_bytes=1024 * 1024)
            fingerprint = hashlib.sha256(raw).hexdigest()
            try:
                title, published, metadata_notes = project_metadata(raw)
                markers.append("project.xml")
                if source_type is SourceType.STEAM_MOD and published is not None and published != p.name:
                    metadata_notes.append("PublishedFileId differs from folder")
            except (ValueError, ET.ParseError, UnicodeError):
                metadata_notes.append("project.xml invalid or unsupported")
        if "modfiles.txt" in names:
            read_checked(root, "modfiles.txt", max_bytes=8 * 1024 * 1024)
            markers.append("modfiles.txt")
        return SourceCandidate(p, source_type, SourceStatus.CANDIDATE if markers else SourceStatus.INVALID,
            provider, tuple(markers + metadata_notes) or ("unrecognized structure",), folder_name=p.name, build_id=build_id, root_identity=identity,
            project_title=title, published_file_id=published, metadata_fingerprint=fingerprint)
    except FileNotFoundError:
        status, reason = SourceStatus.MISSING, "missing"
    except PermissionError:
        status, reason = SourceStatus.INACCESSIBLE, "inaccessible"
    except (OSError, ValueError):
        status, reason = SourceStatus.INVALID, "unsafe or unreadable structure"
    return SourceCandidate(p, source_type, status, provider, (reason,), build_id=build_id)


def source_note(root: Path, source_type: SourceType):
    """What the source list says about a folder beside its type: "reliquary", "overwrite" or ""."""
    root = Path(root)
    if source_type is SourceType.BASE_GAME:
        own = all((root / "heroes" / h / f"{h}.info.darkest").is_file() for h in ("dredge", "judicator"))
        return "reliquary" if own and not (root / "shared" / "quirk" / "quirk_library.json").is_file() else ""
    if source_type is SourceType.USER_CUSTOM and not any((root / n).is_file() for n in ("project.xml", "modfiles.txt")):
        return "overwrite" if any((root / n).is_dir() for n in GAME_FOLDERS) else ""
    return ""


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


def project_metadata(raw):
    """Read observed fields only, preserving absent/duplicate ID as unknown."""
    text = raw.decode("utf-8-sig")
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", text, re.IGNORECASE):
        raise ValueError("DTD/entities disabled")
    root = ET.fromstring(text)
    if root.tag.casefold() != "project":
        raise ValueError("unrecognized project root")
    notes = []
    def one(tag):
        values = [x.text for x in root if x.tag == tag and not len(x)]
        if len(values) != 1 or not values[0] or not values[0].strip():
            notes.append(tag + " missing or ambiguous")
            return None
        return values[0]
    return one("Title"), one("PublishedFileId"), notes


def read_steam_library_metadata(steam_root):
    """Return metadata path strings for user selection; no automatic cross-root reads."""
    raw = read_checked(Path(steam_root), "steamapps/libraryfolders.vdf", max_bytes=2_000_000)
    return steam_library_paths(raw.decode("utf-8-sig"))


# Where Steam keeps itself on Linux (package, .deb, Flatpak, Snap) and macOS, below the home folder.
STEAM_FOLDERS = {"linux": (".local/share/Steam", ".steam/steam", ".steam/debian-installation",
                           ".var/app/com.valvesoftware.Steam/.local/share/Steam", "snap/steam/common/.local/share/Steam"),
                 "darwin": ("Library/Application Support/Steam",)}


def _steam_roots(system, home):
    """Where Steam itself is. On Windows it says so in the registry, whatever drive it is on."""
    if system != "win32":
        return [Path(home) / place for place in STEAM_FOLDERS.get(system, ())]
    roots = []
    try:
        import winreg
    except ImportError:
        return roots
    for hive, key, name in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath")):
        try:
            with winreg.OpenKey(hive, key) as handle:
                value = winreg.QueryValueEx(handle, name)[0]
        except OSError:
            continue
        if isinstance(value, str) and value.strip():
            roots.append(Path(value))
    for variable in ("ProgramFiles(x86)", "ProgramFiles"):
        if os.environ.get(variable):
            roots.append(Path(os.environ[variable]) / "Steam")
    return roots


def steam_libraries(system, home):
    """Every library folder Steam lists, its own first. Nothing else on the disk is looked at."""
    libraries = []
    for place in _steam_roots(system, home):
        steam = Path(os.path.realpath(place))
        try:
            listed = tuple(map(Path, read_steam_library_metadata(steam)))
        except (OSError, ValueError):
            listed = ()
        libraries += [Path(os.path.realpath(p)) for p in (steam, *listed) if p.is_absolute()]
    return tuple(p for p in dict.fromkeys(libraries) if p.is_dir())


# Folders a game is often in when Steam does not list it, below each fixed drive.
OTHER_PLACES = ("", "SteamLibrary/steamapps/common", "Steam/steamapps/common", "Games", "Games/Steam/steamapps/common",
    "Games/SteamLibrary/steamapps/common", "GOG Games", "Epic Games", "Program Files/Epic Games",
    "Program Files (x86)/GOG Galaxy/Games", "Program Files (x86)/Steam/steamapps/common", "Program Files/Steam/steamapps/common")


def fixed_drives():
    """Built-in drives of a Windows PC. Network and removable drives may answer slowly or not at all."""
    if os.name != "nt":
        return ()
    import ctypes
    kernel = ctypes.windll.kernel32
    mask = kernel.GetLogicalDrives()
    drives = [f"{chr(65 + i)}:\\" for i in range(26) if mask >> i & 1]
    return tuple(Path(d) for d in drives if kernel.GetDriveTypeW(d) == 3)


# The name of the game's folder does not change; the drive and the folders before it do.
GAME_NAMES = (("original", "darkestdungeon"), ("reliquary", "blackreliquary"))


def named_games(places):
    """{"original": folder, "reliquary": folder} of the games found by folder name directly in ``places``.

    Upper and lower case and spaces do not matter. The exact name wins; otherwise a folder with something before
    or after the name is taken (a copy). It must hold the game's data and program, so Darkest Dungeon II or an
    empty folder with the name is not taken."""
    found, similar = {}, {}
    for place in places:
        try:
            children = sorted(Path(place).iterdir(), key=lambda c: (c.name.casefold(), c.name))
        except OSError:
            continue
        for child in children:
            name = "".join(child.name.casefold().split())
            for game, wanted in GAME_NAMES:
                if wanted not in name or game in found or (name != wanted and game in similar):
                    continue
                folder = Path(os.path.realpath(child))
                data = game_data_folder(folder)
                if (data / "heroes").is_dir() and _game_binaries_or_none(data):
                    (found if name == wanted else similar)[game] = folder
    return {**similar, **found}


def default_games(libraries, drives=()):
    """The installed games: in Steam's libraries, and for one that is not there in the usual places of the drives."""
    games = named_games([library / "steamapps" / "common" for library in libraries])
    if len(games) < len(GAME_NAMES) and drives:
        games = {**named_games([drive / place if place else drive for drive in drives for place in OTHER_PLACES]), **games}
    return games


def steam_game_folder(system, home):
    """The original game in one of Steam's own libraries, or None."""
    return default_games(steam_libraries(system, home)).get("original")


def _game_binaries_or_none(root):
    try:
        return _game_binaries(root)
    except (OSError, ValueError):
        return []


def discover_selected(*, manual=(), steam_libraries=(), local_containers=()):
    """Collect explicit input candidates; report conflicting paths without guessing identity."""
    candidates, diagnostics = [], []
    manual, steam_libraries, local_containers = tuple(manual),tuple(steam_libraries),tuple(local_containers)
    if sum(map(len,(manual,steam_libraries,local_containers))) > 4096:
        raise ValueError("discovery input limit")
    for path, kind in manual:
        candidates.append(inspect_root(path,kind))
    steam, issues = steam_candidates(steam_libraries)
    candidates.extend(steam)
    diagnostics.extend(issues)
    for container in local_containers:
        try:
            candidates.extend(local_mod_candidates(container))
        except (OSError,ValueError):
            diagnostics.append("local mod container unavailable")
    unique, physical = {}, {}
    for candidate in candidates:
        key = (candidate.path,candidate.source_type)
        if key in unique:
            if unique[key] != candidate:
                diagnostics.append("multiple observations for one candidate path")
            # Preserve distinct observations, suppress only exactly identical ones.
            if unique[key] == candidate:
                continue
        unique[key] = candidate
        if candidate.root_identity is not None:
            other = physical.get(candidate.root_identity)
            if other is not None and other != key:
                diagnostics.append("physical root candidate conflict")
            physical[candidate.root_identity] = key
    return tuple(dict.fromkeys(candidates)),tuple(diagnostics)
