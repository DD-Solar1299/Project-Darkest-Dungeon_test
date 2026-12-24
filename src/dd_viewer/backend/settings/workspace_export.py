"""Data Files > Export Mod (data.export): final check of a saved Workspace copy, then file output (requirement 1).

Output goes to a new sub-folder ``<UTC time>_<id8>`` of ``<app data>/exports`` or of a folder the
user picked. Never a game, mod, Save or registered source folder (the program does not install
mods; type 5 = guide only): a picked folder is refused when it overlaps a registered source or
program folder, sits in a Steam library, contains/is inside a game install (Darkest.exe), or
contains/is inside a Save folder (persist.*.json, Steam userdata). Every file
must pass the same syntax check the editor uses; if any file fails, nothing is written.
The folder is filled under a temporary name and renamed when complete, so a half-written
export never appears under its final name.

A combined mod from Tools > Mod Builder also holds images, sounds and other files this program
has no syntax check for. Those known types are written byte for byte and the manifest marks
them ``"checked": false``; any other unreadable type still blocks the export.

``*.string_table.xml`` files are exported as XML together with the ``<name>_<language>.loc2``
files the game reads (backend/localization/loc2.py). A table that cannot be compiled is still
exported as XML and listed in ``loc2_skipped`` with the reason.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import shutil
from uuid import uuid4

from dd_viewer.backend.discovery.sources import LINUX_PROGRAMS
from dd_viewer.backend.localization.loc2 import Loc2Error, compile_string_table
from dd_viewer.backend.settings.ui_layout_storage import _check_root
from dd_viewer.backend.workspace.serializer import is_string_table
from dd_viewer.shared.models.parsed import ParseStatus

FOLDER = "exports"
RESERVED = ("manifest.json", "README_내보내기.txt")
_RESERVED_KEYS = frozenset(name.casefold() for name in RESERVED)

GUIDE = """DD Viewer 내보내기 / Export
==========================

이 폴더는 DD Viewer 작업공간 저장본을 검사한 뒤 만든 출력입니다.
프로그램은 게임 설치 폴더·모드 폴더·Save 폴더에 직접 쓰지 않습니다.

적용 방법
1. 이 폴더의 파일을 하위 경로 그대로 모드 폴더(예: 게임 폴더\\mods\\<모드 이름>\\)에 넣습니다.
   덮어쓰기 전에 기존 파일을 따로 보관하세요.
2. 게임은 *.string_table.xml(번역 원문)이 아니라 언어별 .loc2를 읽습니다. .loc2는 이 폴더에
   함께 만들어 두었습니다. 모드에 같은 문장이 든 예전 .loc2가 있으면 따로 보관하고 빼 주세요.
   둘 다 있으면 파일 이름 순서가 뒤인 쪽이 쓰입니다.
   만들지 못한 번역 파일은 manifest.json의 loc2_skipped에 이유가 있습니다. 그 파일은 게임
   폴더의 공식 번역 빌드 도구(localization.exe)로 만드세요.
3. manifest.json에 파일별 SHA-256과 원본 출처가 있습니다.

This folder was produced from a checked DD Viewer Workspace save. The program never writes
the game, mod or Save folders. Copy the files into a mod folder keeping their sub-paths.
The game reads per-language .loc2 files, built here next to each *.string_table.xml. Remove an
older .loc2 with the same texts from the mod: when both exist, the later file name wins. Tables
that could not be built are listed under loc2_skipped in manifest.json; build those with the
game's own localization tool (localization.exe).
manifest.json lists SHA-256 digests.
"""


# Types a mod carries that have no syntax reader here: copied as they are, never edited.
OPAQUE = (".png", ".atlas", ".skel", ".loc2", ".bank", ".ogg", ".wav", ".mp3", ".ttf", ".fnt", ".font", ".bik",
          ".mp4", ".wmv", ".csv", ".txt", ".dm", ".tga", ".dds", ".jpg", ".jpeg", ".bk2", ".fsb", ".ogv", ".webm")


def file_problem(inspect, workspace_id, file):
    """(why the file may not be exported or None, whether its syntax was checked)."""
    if file.path.casefold() in _RESERVED_KEYS:
        return "RESERVED_NAME", False
    try:
        syntax = inspect(workspace_id, file).syntax
    except (ValueError, TypeError, UnicodeError, RecursionError):
        syntax = ParseStatus.ERROR
    if syntax is ParseStatus.OK:
        return None, True
    if syntax is ParseStatus.UNSUPPORTED and file.path.casefold().endswith(OPAQUE):
        if not file.content or (file.path.casefold().endswith(".png") and not file.content.startswith(b"\x89PNG\r\n\x1a\n")):
            return ParseStatus.ERROR.value, False
        return None, False
    return syntax.value, False


@dataclass(frozen=True, slots=True)
class ExportOutcome:
    folder: str | None
    files: tuple[str, ...]
    blocked: tuple[tuple[str, str], ...]
    string_tables: int
    loc2_skipped: tuple[tuple[str, str], ...] = ()


def _target(base, path):
    rel = PurePosixPath(path)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise ValueError("canonical relative path required")
    out = base.joinpath(*rel.parts)
    if not out.resolve().is_relative_to(base.resolve()):
        raise ValueError("export path escapes folder")
    return out


SAVE_MARKERS = ("persist.game.json", "persist.roster.json", "persist.estate.json")


def _holds_game(folder, names):
    """An installed game of any system: its Windows or Linux program, or a macOS program (nothing is written into one)."""
    return ("darkest.exe" in names or "darkest.bin.x86_64" in names or "darkest.bin.x86" in names
            or ("_windows" in names and (folder / "_windows" / "darkest.exe").exists())
            or any((folder / p).is_file() for p in LINUX_PROGRAMS) or "_osx" in names
            or folder.suffix.lower() == ".app" and "contents" in names)


def refuse_reason(folder, forbidden=(), below=True):
    """Why a user-picked export folder is not allowed, or None. Checks the folder and every parent;
    ``below`` also refuses a folder that holds a protected one."""
    here = Path(folder)
    if not here.is_absolute():
        return "not_absolute"
    here = here.resolve()
    for other in forbidden:
        other = Path(other).resolve()
        if here == other or here.is_relative_to(other) or below and other.is_relative_to(here):
            return "source_or_program_folder"
    parts = [p.lower() for p in here.parts]
    if "steamapps" in parts:
        return "steam_library"
    if "userdata" in parts:
        return "save_folder"
    for level in (here, *here.parents):
        try:
            names = {p.name.lower() for p in level.iterdir()} if level.is_dir() else set()
        except OSError:
            continue
        if _holds_game(level, names):
            return "game_folder"
        if any(m in names for m in SAVE_MARKERS):
            return "save_folder"
    if not below:
        return None
    # Below the picked folder: refuse if it holds a game install or a Save folder directly.
    try:
        for child in (c for c in here.iterdir() if c.is_dir()) if here.is_dir() else ():
            names = {p.name.lower() for p in child.iterdir()}
            if _holds_game(child, names):
                return "game_folder"
            if any(m in names for m in SAVE_MARKERS):
                return "save_folder"
    except OSError:
        pass
    return None


def _compile_tables(files):
    """(generated (path, bytes, xml path) rows, skipped (xml path, reason) rows)."""
    made, skipped = [], []
    taken = {f.path.casefold() for f in files}
    for f in files:
        if not is_string_table(f.path):
            continue
        try:
            rows = compile_string_table(f.path, f.content)
        except Loc2Error as exc:
            skipped.append((f.path, exc.code))
            continue
        if any(path.casefold() in taken for path, _ in rows):
            skipped.append((f.path, "LOC2_NAME_CONFLICT"))
            continue
        taken.update(path.casefold() for path, _ in rows)
        made.extend((path, raw, f.path) for path, raw in rows)
    return made, tuple(skipped)


def _write(base, path, content):
    out = _target(base, path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "xb") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())


def export_project(root, project, *, inspect, forbidden=(), clock=None, destination=None):
    """Check every file, then write the whole copy or nothing. Returns ExportOutcome."""
    blocked, checked = [], {}
    for f in project.files:
        problem, checked[f.path] = file_problem(inspect, project.workspace_id, f)
        if problem is not None:
            blocked.append((f.path, problem))
    tables = sum(1 for f in project.files if is_string_table(f.path))
    if blocked or not project.files:
        return ExportOutcome(None, (), tuple(blocked) or (("-", "EMPTY"),), tables)
    if destination is not None:
        reason = refuse_reason(destination, forbidden)
        if reason is not None:
            raise PermissionError("export folder refused: " + reason)
        base = Path(destination).resolve()
        if not base.is_dir():
            raise FileNotFoundError("export folder does not exist")
    else:
        base = _check_root(Path(root)) / FOLDER
        for other in forbidden:
            other = Path(other).resolve()
            here = base.resolve() if base.exists() else base.absolute()
            if here == other or here.is_relative_to(other) or other.is_relative_to(here):
                raise PermissionError("export folder overlaps a source or protected folder")
    stamp = (clock or (lambda: datetime.now(timezone.utc)))()
    name = f"{stamp.strftime('%Y%m%d-%H%M%S')}_{str(project.workspace_id)[:8]}"
    final = base / name
    if final.exists():
        raise FileExistsError("export folder already exists")
    made, skipped = _compile_tables(project.files)
    base.mkdir(parents=True, exist_ok=True)
    temp = base / f".tmp-{uuid4().hex}"
    temp.mkdir()
    try:
        rows = []
        for f in project.files:
            _write(temp, f.path, f.content)
            o = f.origin
            rows.append({"path": f.path, "size": len(f.content), "sha256": sha256(f.content).hexdigest(),
                         "checked": checked[f.path],
                         "source_type": o.source_ref.source_type.value if o else None,
                         "source_path": o.file_ref.path if o else None,
                         "source_sha256": o.file_ref.fingerprint.digest if o else None,
                         "changed": bool(o) and f.fingerprint != o.file_ref.fingerprint})
        for path, content, source in made:
            _write(temp, path, content)
            rows.append({"path": path, "size": len(content), "sha256": sha256(content).hexdigest(),
                         "built_from": source})
        manifest = {"schema": 1, "workspace_id": str(project.workspace_id), "generation": project.generation,
                    "saved_at": project.saved_at, "exported_at": stamp.isoformat(timespec="seconds"),
                    "string_tables": tables, "loc2_built": bool(made),
                    "loc2_skipped": [{"path": p, "reason": why} for p, why in skipped], "files": rows}
        (temp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        (temp / "README_내보내기.txt").write_text(GUIDE, encoding="utf-8")
        os.replace(temp, final)
    except BaseException:
        shutil.rmtree(temp, ignore_errors=True)
        raise
    return ExportOutcome(str(final), (*(f.path for f in project.files), *(path for path, _, _ in made)),
                         (), tables, skipped)
