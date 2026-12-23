"""Tools > Mod Builder > Make DLC (data.dlc_export): turn a finished mod into a folder for the game's ``dlc``.

Input is a mod folder (read only) or a saved Workspace copy. Output is a new folder

    <exports or picked folder>/<UTC time>_dlc_<name>/dlc/<number>_<name>/...

with a guide and manifest.json beside ``dlc``. It is never written into a game, mod or Save folder:
the user copies ``dlc`` into the game. Rules (docs/architecture/DLC-EXPORT-20261223.md):

* the game looks at every folder directly under ``dlc``; ``<number>_<name>`` gives the name used in
  the text keys ``str_dlc_title_<name>`` and ``str_confirm_dlc_<name>...``;
* the content layout is a mod's, without project.xml and modfiles.txt;
* a DLC added to an estate cannot be switched off again, so the screen asks before writing;
* with ``features/<name>/`` folders (Crimson Court has three) the game offers each feature on its own
  instead of the DLC itself. Content directly in the DLC folder is shared: it loads with any feature.
"""
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
from uuid import UUID, uuid4
from xml.sax.saxutils import escape
import zlib

from dd_viewer.backend.localization.loc2 import Loc2Error, compile_string_table
from dd_viewer.backend.services.modding import mod_builder as mb
from dd_viewer.backend.settings.ui_layout_storage import _check_root
from dd_viewer.backend.settings.workspace_export import _write, refuse_reason
from dd_viewer.backend.workspace.serializer import is_string_table
from dd_viewer.shared.models.dlc_package import (
    DEFAULT_NUMBER, NAME, NUMBER, OFFICIAL_NAMES, OFFICIAL_NUMBERS, ROUTE, suggest_name)

FOLDER = "exports"
ICON = "preview_icon.png"
ICON_SIZE = 64  # every official DLC icon checked is 64x64
PNG = b"\x89PNG\r\n\x1a\n"
LANGUAGES = ("english", "koreana", "schinese", "japanese", "french", "german", "spanish", "brazilian",
             "russian", "polish", "italian", "czech")
# (question, yes, no) on the in-game window that adds the DLC to an estate.
WINDOW = {"english": ("Add {} to this estate? It cannot be removed later.", "Add", "Cancel"),
          "koreana": ("이 영지에 {}을(를) 추가할까요? 나중에 해제할 수 없습니다.", "추가", "취소")}

GUIDE = """DD Viewer DLC 만들기 / Make DLC
==============================

DLC 이름: {title}
폴더: dlc/{folder}
{features}
먼저 알아 둘 점
- 영지에 한 번 추가한 DLC는 게임 안에서 해제할 수 없습니다. 뺄 수도 있는 콘텐츠라면 모드로 쓰세요.
- 폴더를 지우는 것은 정확한 제거 방법이 아닙니다. 다시 넣으면 자동으로 추가됩니다.
- 넣기 전에 Save 폴더를 따로 복사해 두고, 새 영지에서 먼저 확인하세요.

넣는 방법
1. 게임을 끕니다.
2. 이 폴더의 dlc 폴더를 게임 설치 폴더에 복사합니다. 게임 폴더 안에
   dlc/{folder} 가 바로 보여야 합니다. dlc/dlc/... 처럼 겹치면 읽히지 않습니다.
3. 같은 내용의 모드를 켜 두었다면 끕니다. 모드가 DLC보다 나중에 읽혀 모드 값이 쓰입니다.
4. 게임을 켜고 영지를 만들거나 고를 때 DLC 목록에서 추가합니다.

프로그램은 게임 설치 폴더에 직접 쓰지 않습니다. 다른 사람의 모드로 만든 DLC는 원작자 허락 없이
배포하지 마세요.

Copy the dlc folder into the game folder (dlc/{folder} must sit directly below it), then add the DLC
when creating or choosing an estate. A DLC added to an estate cannot be switched off again: back up
your saves and try a new estate first. Do not share a DLC made from someone else's mod without
their permission.
"""


PART_FIELDS = ("name", "title", "title_en", "details", "details_en")


class DlcRefused(ValueError):
    def __init__(self, reason, detail=""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason, self.detail = reason, detail


@dataclass
class DlcPlan:
    name: str
    folder: str
    title: str
    source: str
    files: dict = field(default_factory=dict)      # path in the DLC folder -> (size, reader, origin)
    findings: list = field(default_factory=list)   # {"level", "code", "count", "paths"}
    features: list = field(default_factory=list)   # {"name", "title", "source"}, each added on its own in the game

    @property
    def ok(self):
        return not any(f["level"] == "error" for f in self.findings)

    def add(self, level, code, paths=(), **values):
        self.findings.append({"level": level, "code": code, "count": len(paths), "paths": list(paths), "values": values})

    @property
    def digest(self):
        """Of what the user saw: paths and sizes, and the bytes of files made here."""
        h = sha256(self.folder.encode())
        for path in sorted(self.files):
            size, reader, origin = self.files[path]
            h.update(f"\0{path}\0{size}\0{origin}\0".encode())
            if origin != "mod":
                h.update(reader())
        return h.hexdigest()

    def as_dict(self):
        return {"ok": self.ok, "name": self.name, "folder": "dlc/" + self.folder, "title": self.title,
                "source": self.source, "features": self.features, "digest": self.digest, "findings": self.findings,
                "size": sum(size for size, _, _ in self.files.values()),
                "files": [{"path": p, "size": f[0], "origin": f[2]} for p, f in sorted(self.files.items())]}


def plain_icon(rgb=(120, 24, 24), size=ICON_SIZE):
    """A one-colour PNG for mods without an icon."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    row = b"\0" + bytes(rgb) * size
    return (PNG + chunk(b"IHDR", struct.pack(">2I5B", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(row * size)) + chunk(b"IEND", b""))


def png_size(raw):
    return struct.unpack(">II", raw[16:24]) if raw.startswith(PNG) and raw[12:16] == b"IHDR" and len(raw) > 24 else None


def window_texts(entries):
    """string_table.xml with the texts of the in-game DLC window, for every game language.

    ``entries``: (name, {"english", "koreana"} titles, the same for details), one per entry in that window."""
    out = ['<?xml version="1.0" encoding="UTF-8"?>', "<root>"]
    for language in LANGUAGES:
        own = "koreana" if language == "koreana" else "english"
        ask, yes, no = WINDOW[own]
        out.append(f'  <language id="{language}">')
        for name, titles, details in entries:
            for key, text in ((f"str_dlc_title_{name}", titles[own]), (f"str_confirm_dlc_{name}", ask.format(titles[own])),
                              (f"str_confirm_dlc_{name}_yes", yes), (f"str_confirm_dlc_{name}_no", no),
                              (f"str_confirm_dlc_details_{name}", details[own])):
                out.append(f'    <entry id="{key}">{escape(text)}</entry>')
        out.append("  </language>")
    return ("\n".join([*out, "</root>"]) + "\n").encode()


def _find(root, path):
    """``path`` below ``root`` ignoring letter case, or None."""
    here = root
    for part in path.split("/"):
        exact = here / part
        if not exact.exists():
            try:
                exact = next((p for p in here.iterdir() if p.name.lower() == part.lower()), None)
            except OSError:
                return None
            if exact is None:
                return None
        here = exact
    return here if here.is_file() else None


def _installed(game):
    """[(DLC folder name, content folder)] of the game: each DLC and its separately added features."""
    folder, out = game / "dlc", []
    for dlc in sorted(p for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else ():
        out.append((dlc.name, dlc))
        features = dlc / "features"
        out += [(dlc.name, p) for p in sorted(features.iterdir()) if p.is_dir()] if features.is_dir() else []
    return out


def _inner(plan, path):
    """``path`` as the game sees it: without the features/<name>/ of a separately added feature."""
    parts = path.split("/", 2)
    own = len(parts) == 3 and parts[0] == "features" and parts[1] in {f["name"] for f in plan.features}
    return parts[2] if own else path


def _compare(plan, game):
    """Whole files that replace a file of the game or meet another installed DLC."""
    paths = [p for p, (_, _, origin) in plan.files.items() if origin == "mod"]
    replaced = [p for p in paths if _find(game, _inner(plan, p))]
    if replaced:
        plan.add("info", "replaces_original", replaced)
    others = [(name, root) for name, root in _installed(game) if name.lower() != plan.folder]
    meets = sorted({f"{p} ← {name}" for name, root in others for p in paths if _find(root, _inner(plan, p))})
    if meets:
        plan.add("warning", "meets_other_dlc", meets)
    names = {p.name.lower() for p in (game / "dlc").iterdir()} if (game / "dlc").is_dir() else set()
    if plan.folder in names:
        plan.add("warning", "already_installed", ["dlc/" + plan.folder])
    used = {plan.name, *(f["name"] for f in plan.features)}
    same = {n for n in names if n != plan.folder and (n in used or n.split("_", 1)[0].isdigit() and n.split("_", 1)[-1] in used)}
    # A feature is known by its own name, so another DLC's feature can clash as well.
    same |= {f"{name}/features/{root.name}" for name, root in others if root.parent.name == "features" and root.name.lower() in used}
    if same:
        plan.add("warning", "same_name_installed", ["dlc/" + n for n in sorted(same)])


def _shared_paths(plan):
    """Files that two features, or a feature and the shared part, both bring: only one is read."""
    seen = {}
    for path in plan.files:
        seen.setdefault(_inner(plan, path).lower(), []).append(path)
    clash = sorted(" · ".join(sorted(paths)) for paths in seen.values() if len(paths) > 1)
    if clash:
        plan.add("warning", "features_overlap", clash)


def _add_loc2(plan, files, saved, kept, failed):
    """The game reads .loc2 only: build the missing ones, never replace one the mod brought."""
    taken = {p.lower() for p in files}
    ready = {p.rsplit("_", 1)[-1] for p in taken if p.startswith("localization/") and p.endswith(".loc2")}
    for path in sorted(p for p in files if is_string_table(p)):
        try:
            rows = compile_string_table(path, files[path][1]())
        except Loc2Error as error:
            failed.append((path, f" ({error.code})"))
            continue
        for made, raw in rows:
            # A finished mod's .loc2 may hold these texts under another file name; a second, possibly
            # older, set must not compete with it. Saved copies follow Export Mod: only names count.
            if made.lower() in taken or not saved and made.lower().rsplit("_", 1)[-1] in ready:
                kept.append((made, ""))
                continue
            taken.add(made.lower())
            files[made] = (len(raw), lambda raw=raw: raw, "built")


def _add_part(plan, mod, prefix, saved, found):
    """Put ``mod`` below ``prefix``; what is worth telling goes to ``found`` (code -> paths)."""
    files = {path: (size, reader, "mod") for path, size, reader in mod.files.values()}
    nested = [p for p in files if p.lower().startswith("dlc/")]
    if len(nested) == len(files):
        found["only_nested_dlc" if nested else "empty_mod"] += [prefix + p for p in nested] or [prefix + mod.name]
        return
    kept, failed = [], []
    found["nested_dlc"] += [prefix + p for p in nested]
    found["inner_features"] += [prefix + p for p in files if p.lower().startswith("features/")]
    found["empty_files"] += [prefix + p for p, f in files.items() if f[0] == 0]
    _add_loc2(plan, files, saved, kept, failed)
    for code, rows in (("loc2_kept", kept), ("loc2_failed", failed)):
        found[code] += [prefix + p + why for p, why in rows]
    plan.files.update({prefix + p: f for p, f in files.items()})


def _texts(values, fallback):
    """({"english", "koreana"} titles, the same for details); an empty field uses the other language."""
    title, title_en, details, details_en = ((values.get(k) or "").strip() for k in ("title", "title_en", "details", "details_en"))
    titles = {"koreana": title or title_en or fallback, "english": title_en or title or fallback}
    return titles, {"koreana": details or details_en or titles["koreana"], "english": details_en or details or titles["english"]}


def _name_problem(name):
    return "bad_name" if not NAME.fullmatch(name) else "reserved_name" if name in OFFICIAL_NAMES or "_feature_" in name else None


LEVELS = (("error", "only_nested_dlc"), ("error", "empty_mod"), ("warning", "nested_dlc"), ("warning", "inner_features"),
          ("warning", "empty_files"), ("info", "loc2_kept"), ("warning", "loc2_failed"))


def build(mod, *, name, number=DEFAULT_NUMBER, title="", title_en="", details="", details_en="", icon=None,
          game=None, saved=False, features=()):
    """DlcPlan of ``mod`` (mod_builder.ModFiles). Reads only.

    ``features``: dicts with ``mod``, ``name``, ``icon``, ``saved`` and the text fields. Each becomes a
    separately added feature; ``mod`` is then the shared part and may be None."""
    name, number = name.strip(), str(number).strip()
    parts = [{**f, "name": (f.get("name") or "").strip()} for f in features]
    titles, about = _texts({"title": title, "title_en": title_en, "details": details, "details_en": details_en},
                           mod.title if mod else name)
    plan = DlcPlan(name, f"{number}_{name}", titles["koreana"], mod.name if mod else "")
    texts = [(f["name"], *_texts(f, f["mod"].title)) for f in parts]
    plan.features = [{"name": f["name"], "title": t[1]["koreana"], "source": f["mod"].name} for f, t in zip(parts, texts)]
    problems = {}
    for n in (name, *(f["name"] for f in parts)):
        if _name_problem(n):
            problems.setdefault(_name_problem(n), []).append(n)
    for code, names in problems.items():
        plan.add("error", code, names)
    repeated = sorted(n for n, count in Counter(f["name"] for f in parts).items() if count > 1)
    if repeated:
        plan.add("error", "same_feature_name", repeated)
    if not NUMBER.fullmatch(number):
        plan.add("error", "bad_number", [number])
    elif number.lstrip("0") in OFFICIAL_NUMBERS:
        plan.add("error", "official_number", [number])
    if mod is None and not parts:
        plan.add("error", "no_features")
    if not plan.ok:
        return plan  # the names go into paths and text keys
    found = {code: [] for _, code in LEVELS}
    if mod is not None:
        _add_part(plan, mod, "", saved, found)
    for f in parts:
        _add_part(plan, f["mod"], f"features/{f['name']}/", bool(f.get("saved")), found)
    for level, code in LEVELS:
        if found[code]:
            plan.add(level, code, sorted(found[code]))
    if not plan.ok:
        return plan
    if game:
        _compare(plan, Path(game))
    else:
        plan.add("info", "not_compared")
    if parts:
        _shared_paths(plan)
    # The game reads the texts of every installed DLC folder, so one table names the DLC and its features.
    path = f"localization/dlc_{name}.string_table.xml"
    entries = [(name, titles, about)] if name not in [t[0] for t in texts] else []
    table = window_texts([*entries, *texts])
    try:
        made = [(path, table), *compile_string_table(path, table)]
    except Loc2Error as error:
        plan.add("error", "bad_text", [error.code])
        return plan
    taken = {p.lower() for p in plan.files}
    clash = [p for p, _ in made if p.lower() in taken]
    if clash:
        plan.add("error", "text_file_taken", clash)
        return plan
    for p, raw in made:
        plan.files[p] = (len(raw), lambda raw=raw: raw, "built")
    pictures = {f"features/{f['name']}/{ICON}": f.get("icon") for f in parts}
    # With features the DLC's own picture is not on the window; the first feature's stands in for it.
    pictures[ICON] = icon or next((f["icon"] for f in parts if f.get("icon")), None)
    missing = [p for p, raw in pictures.items() if not raw]
    if missing:
        plan.add("info", "plain_icon", missing)
    for p, raw in pictures.items():
        raw = raw or plain_icon()
        plan.files[p] = (len(raw), lambda raw=raw: raw, "built")
    plan.add("info", "permanent")
    return plan


class DlcPackageService:
    """Commands with JSON-able arguments. ``scale_icon(raw) -> 64x64 PNG or None`` comes from the screen side."""

    def __init__(self, saves=None, app_root=None, forbidden=(), scale_icon=None):
        self.saves, self.app_root, self.forbidden = saves, app_root, tuple(forbidden)
        self.scale_icon = scale_icon

    def saved_copies(self):
        return mb.ModBuilderService(self.saves).saved_copies()

    def _open(self, source):
        """(mod, icon bytes or None, is a saved copy)"""
        raw = None
        try:
            if source.get("kind") == "saved":
                try:
                    project = self.saves.get(UUID(source.get("id") or "")) if self.saves is not None else None
                except ValueError:
                    project = None
                if project is None:
                    raise DlcRefused("saved_missing")
                raw = next((f.content for f in project.files if f.path.lower() == ICON), None)
                return mb.open_saved(project), self._icon(raw), True
            root = Path(source.get("path") or "")
            mod = mb.open_folder(root)
        except mb.BuildRefused as error:
            raise DlcRefused(error.reason, error.detail) from error
        found = _find(root, ICON)
        return mod, self._icon(found.read_bytes() if found and not found.is_symlink() else None), False

    def _icon(self, raw):
        size = png_size(raw or b"")
        if size is None:
            return None
        if self.scale_icon is not None and size != (ICON_SIZE, ICON_SIZE):
            return self.scale_icon(raw)
        return raw if max(size) <= 128 else None

    def inspect(self, source):
        """Title, suggested folder name and size of one input."""
        try:
            mod, _, _ = self._open(source)
        except DlcRefused as error:
            return {"refused": error.reason, "detail": error.detail}
        return {"refused": None, "title": mod.title, "suggested": suggest_name(mod.title), "files": len(mod.files)}

    def _build(self, source, options, features):
        game = options.get("game") or None
        if game and not mb.is_game_folder(game):
            raise DlcRefused("not_the_game", game)
        mod, icon, saved = self._open(source) if source else (None, None, False)
        parts = []
        for f in features:
            part, picture, copy = self._open(f.get("source") or {})
            parts.append({**{k: f.get(k) for k in PART_FIELDS}, "mod": part, "icon": picture, "saved": copy})
        return build(mod, icon=icon, saved=saved, features=parts, **{**options, "game": game})

    def plan(self, source, *, features=(), **options):
        """``source`` alone is one DLC entry; with ``features`` ({"source", "name", texts}) it is the shared part or None."""
        try:
            return {"refused": None, "plan": self._build(source, options, features).as_dict()}
        except DlcRefused as error:
            return {"refused": error.reason, "detail": error.detail, "plan": None}

    def _base(self, destination, sources, forbidden):
        if destination:
            here = Path(destination)
            reason = refuse_reason(here, (*self.forbidden, *forbidden))
            if reason is None and any(mb.is_game_folder(p) for p in (here, *here.parents)):
                reason = "game_folder"
            if reason:
                raise DlcRefused(reason, str(here))
            if not here.is_dir():
                raise DlcRefused("folder_missing", str(here))
            here = here.resolve()
        elif self.app_root is None:
            raise DlcRefused("no_app_data")
        else:
            here = (_check_root(Path(self.app_root)) / FOLDER).resolve()
        # The input may be an earlier export next to the output, but never contain it.
        inside = [*(s["path"] for s in sources if s.get("kind") == "folder"), *forbidden, *self.forbidden]
        for other in inside:
            if here.is_relative_to(Path(other).resolve()):
                raise DlcRefused("source_or_program_folder", str(here))
        return here

    def write(self, source, digest, *, accepted_permanent=False, destination=None, forbidden=(), clock=None,
              features=(), **options):
        """approved_write: only the previewed plan, into a new folder, complete or not at all."""
        try:
            if accepted_permanent is not True:
                raise DlcRefused("not_confirmed")
            plan = self._build(source, options, features)
            if not plan.ok:
                raise DlcRefused("has_errors")
            if plan.digest != digest:
                raise DlcRefused("changed_since_preview")
            base = self._base(destination, [*([source] if source else []), *(f["source"] for f in features)], tuple(forbidden))
            stamp = (clock or (lambda: datetime.now(timezone.utc)))()
            final = base / f"{stamp:%Y%m%d-%H%M%S}_dlc_{plan.name}"
            if final.exists():
                raise DlcRefused("already_exists", str(final))
            base.mkdir(parents=True, exist_ok=True)
            _fill(base, final, plan, stamp)
        except DlcRefused as error:
            return {"refused": error.reason, "detail": error.detail, "folder": None}
        except OSError as error:
            return {"refused": "io", "detail": error.strerror or str(error), "folder": None}
        return {"refused": None, "folder": str(final), "dlc": "dlc/" + plan.folder, "files": len(plan.files)}


def _guide(plan):
    rows = "".join(f"- {f['title']} (features/{f['name']})\n" for f in plan.features)
    text = f"\n게임의 DLC 목록에 아래 기능이 하나씩 따로 나옵니다. 필요한 것만 추가하세요.\nEach feature below is added on its own:\n{rows}" if rows else ""
    return GUIDE.format(title=plan.title, folder=plan.folder, features=text)


def _fill(base, final, plan, stamp):
    temp = base / f".tmp-{uuid4().hex}"
    temp.mkdir()
    try:
        rows = []
        for path, (size, reader, origin) in sorted(plan.files.items()):
            raw = reader()
            if len(raw) != size:
                raise DlcRefused("changed_since_preview", path)
            _write(temp, f"dlc/{plan.folder}/{path}", raw)
            rows.append({"path": path, "size": size, "sha256": sha256(raw).hexdigest(), "origin": origin})
        manifest = {"schema": 1, "kind": "dlc", "name": plan.name, "folder": "dlc/" + plan.folder, "title": plan.title,
                    "source": plan.source, "features": plan.features, "exported_at": stamp.isoformat(timespec="seconds"),
                    "findings": plan.findings, "files": rows}
        _write(temp, "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2).encode())
        _write(temp, "README_DLC_설치.txt", _guide(plan).encode("utf-8-sig"))
        os.replace(temp, final)
    except BaseException:
        shutil.rmtree(temp, ignore_errors=True)
        raise


def _command(name):
    return lambda service, **kw: getattr(service, name)(**kw)


COMMANDS = {
    "mod.dlc.inspect": {"handler": _command("inspect"), "access": "read"},
    "mod.dlc.plan": {"handler": _command("plan"), "access": "read"},
    "mod.dlc.write": {"handler": _command("write"), "access": "approved_write"},
}
ADDRESS = f"dd1://{ROUTE}"
