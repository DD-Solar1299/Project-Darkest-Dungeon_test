"""Tools > DLL Edit (tools.dll_edit): look into a DLL mod, change texts and values in a copy, reuse the changes.

The DLL is read as bytes. It is never loaded or run, and the file itself is never changed: ``write``
puts the changed copy, the untouched original and the list of changes in a new folder.

A change replaces bytes at one position of the file with the same number of bytes, and only when the
bytes there are the expected ones. A list of changes belongs to one exact DLL (SHA-256), so it can be
handed on instead of someone else's DLL. Code is not moved or added: following a game update that
changed the functions a DLL uses needs an analysis this program cannot do.
Rules and assumptions: docs/architecture/DLL-EDIT-20261223.md.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
from uuid import uuid4

from dd_viewer.backend.services.modding import dll_check as dc
from dd_viewer.backend.services.modding.overwrite_package import OverwriteRefused, result_folder
from dd_viewer.backend.settings.workspace_export import _write
from dd_viewer.shared.models.dlc_package import suggest_name
from dd_viewer.shared.models.dll_edit import BYTES, DLL, EDIT_KINDS, KINDS, LIST, ROUTE, SEARCHABLE, TEXT, TEXT16

MAX_DLL = 64 * 1024 * 1024
MAX_GAME = 128 * 1024 * 1024
MAX_LIST = 8 * 1024 * 1024
MAX_EDITS = 20_000
MAX_DLLS = 500
SHOWN = 300                                   # rows of a search
FORMAT, SCHEMA = "dd1-dll-edits", 1
LIST_NAME, GUIDE_NAME = "dll_edits.json", "README_DLL.txt"
CHANGED, ORIGINAL = "1_changed", "2_original"
PROGRAMS = ("_windows/win64", "_windowsnosteam/win64")   # same order as the mod check
_EXECUTE, _DISCARD = 0x20000000, 0x02000000
_NUMBER = {"int32": "<i", "int64": "<q", "int16": "<h", "byte": "<B", "float": "<f", "double": "<d"}
_CODING = {TEXT: "utf-8", TEXT16: "utf-16-le"}
_UTF8 = re.compile(rb"(?:[\x20-\x7e\t\n\r]|[\xc2-\xdf][\x80-\xbf]|[\xe0-\xef][\x80-\xbf]{2}){4,}(?=\0)")
_UTF16 = re.compile(rb"(?:[\x20-\x7e]\0|[\0-\xff][\xac-\xd7]){4,}(?=\0\0)")
_PRINTF = re.compile(r"%[-+#0]*(?:\d+|\*)?(?:\.(?:\d+|\*))?(?:hh?|ll?|I64|[zjtL])?[diouxXeEfFgGaAcsp]")
_BRACES = re.compile(r"\{[^{}\s]*\}")
_SETTINGS = re.compile(r"(?!imgui\.)[\w .-]+\.(?:ini|cfg|toml)", re.I)
_VERSION = ("FileDescription", "ProductName", "FileVersion", "ProductVersion", "CompanyName", "LegalCopyright")

GUIDE = """DD Viewer DLL 수정 / DLL Edit
============================

파일: {name}
바꾼 곳: {count}곳

- 1_changed: 고친 DLL입니다.
- 2_original: 고치기 전 DLL입니다. 되돌릴 때 쓰니 지우지 마세요.
- dll_edits.json: 바꾼 내용 목록입니다. 프로그램의 DLL 수정 화면에서 다시 불러올 수 있습니다.

넣는 방법
1. 게임을 끕니다.
2. 1_changed의 DLL을 원래 DLL이 있던 폴더에 덮어씁니다.
3. 게임을 켜고 모드가 하는 일을 확인합니다. DLL이 만든 .log 파일이 있으면 함께 보세요.

되돌리는 방법
- 게임을 끄고 2_original의 DLL을 같은 곳에 덮어씁니다.

주의
- 이 프로그램은 파일만 검사했습니다. 게임에서 동작하는지는 확인하지 않았습니다.
- 잘못 고친 DLL은 게임을 멈추거나 세이브를 망가뜨릴 수 있습니다. 세이브를 먼저 백업하고 새 캠페인에서 시험하세요.
- 다른 사람이 만든 DLL을 고친 파일은 제작자 허락 없이 나누거나 올리지 마세요. 1_changed와 2_original 모두 그렇습니다.

1_changed holds the changed DLL, 2_original the untouched one. Close the game, copy the changed DLL over
the old one, and copy the original back to undo it. Only the file was checked, never the running game.
Do not share a changed copy of someone else's DLL without permission.
"""


class DllRefused(OverwriteRefused):
    pass


# ------------------------------------------------------------------ reading

class Program:
    """One DLL as bytes, with what is needed to describe and change it."""

    def __init__(self, raw, name):
        self.raw, self.name = raw, name
        self.layout = dc.layout(raw)
        if self.layout is None or not self.layout.is_dll:
            raise DllRefused("not_a_dll", name)
        self.sha256 = sha256(raw).hexdigest()
        self._names = self._texts = None

    @property
    def signed(self):
        """An Authenticode signature: any change makes it invalid."""
        return len(self.layout.directories) > 4 and all(self.layout.directories[4])

    # -- names other programs use to find functions; changing one breaks the DLL
    def names(self):
        """{"imports": [...], "exports": [...], "spans": [(first, last)]}; damaged tables give less."""
        if self._names is None:
            self._names = {"imports": [], "exports": [], "spans": []}
            for read in (self._imports, self._exports):
                try:
                    read()
                except (struct.error, TypeError):   # a table that points outside the file
                    pass
        return self._names

    def _number(self, position, form="<I"):
        return struct.unpack_from(form, self.raw, position)[0]

    def _name(self, rva):
        at = self.layout.position(rva)
        end = self.raw.find(b"\0", at, at + 1024)
        if end < 0:
            raise TypeError("no end")
        self._names["spans"].append((at, end + 1))
        return self.raw[at:end].decode("latin-1")

    def _exports(self):
        rva, size = self.layout.directories[0] if self.layout.directories else (0, 0)
        if rva and size:
            at = self.layout.position(rva)
            self._name(self._number(at + 12))
            table = self.layout.position(self._number(at + 32)) if self._number(at + 24) else 0
            for n in range(min(self._number(at + 24), 10_000)):
                self._names["exports"].append(self._name(self._number(table + 4 * n)))

    def _imports(self):
        if len(self.layout.directories) < 2 or not self.layout.directories[1][0]:
            return
        at, wide = self.layout.position(self.layout.directories[1][0]), self.layout.bits == 64
        step, form, ordinal = (8, "<Q", 1 << 63) if wide else (4, "<I", 1 << 31)
        for _ in range(1000):
            lookup, _, _, name, first = struct.unpack_from("<5I", self.raw, at)
            if not name:
                return
            self._names["imports"].append(self._name(name))
            entry = self.layout.position(lookup or first)
            for n in range(10_000):
                value = self._number(entry + step * n, form)
                if not value:
                    break
                if not value & ordinal:
                    self._name(value + 2)
            at += 20

    # -- texts
    def texts(self):
        """[(position, kind, length in bytes, text)] of the texts stored as data, in file order."""
        if self._texts is not None:
            return self._texts
        skip = list(self.names()["spans"])
        image = dc._image(self.raw)
        for _, length, pattern, mask in dc.records(image) if image else ():
            skip += [(at, at + length) for at in map(self.layout.position, (pattern, mask)) if at is not None]
        skip.sort()
        found, n = [], 0
        for s in self.layout.sections:
            if s.flags & (_EXECUTE | _DISCARD) or not s.stored:
                continue
            block, plain = self.raw[s.offset:s.offset + s.stored], []
            for m in _UTF8.finditer(block):
                plain.append((m.start(), m.end()))
                found.append((s.offset + m.start(), TEXT, m.end() - m.start(), m.group().decode("utf-8", "replace")))
            last = 0
            for m in _UTF16.finditer(block):
                start = m.start()
                while last < len(plain) and plain[last][1] < start:
                    last += 1
                if last < len(plain) and plain[last][0] <= start:   # its last letter and end mark look like one
                    start = plain[last][1] + 1
                start += start % 2
                if m.end() - start >= 8 and not m.end() % 2:
                    found.append((s.offset + start, TEXT16, m.end() - start, block[start:m.end()].decode("utf-16-le", "replace")))
        self._texts = []
        for row in sorted(found):
            while n < len(skip) and skip[n][1] <= row[0]:
                n += 1
            if not (n < len(skip) and skip[n][0] < row[0] + row[2]) and "\ufffd" not in row[3]:
                self._texts.append(row)
        return self._texts

    def text_at(self, position, kind):
        """Bytes of the text that starts at ``position``, up to its end mark."""
        step = 2 if kind == TEXT16 else 1
        end = position
        while end + step <= len(self.raw) and self.raw[end:end + step] != b"\0" * step:
            end += step
        return self.raw[position:end]

    def place(self, first, last):
        """What the bytes belong to: "header", "names", "code", "data" or "other"."""
        if first < self.layout.headers:
            return "header"
        if any(a < last and first < b for a, b in self.names()["spans"]):
            return "names"
        s = self.layout.section(first)
        return "other" if s is None or s.flags & _DISCARD else "code" if s.flags & _EXECUTE else "data"

    def version(self):
        """Strings of the version resource, e.g. {"FileVersion": "1.0"}."""
        found = {}
        for key in _VERSION:
            m = re.search(re.escape(key.encode("utf-16-le")) + rb"\0\0(?:\0\0)*((?:[^\0][\0-\xff]|\0[^\0]){1,200})\0\0", self.raw)
            if m:
                found[key] = m.group(1).decode("utf-16-le", "replace")
        return found


def sentence(text):
    """Looks like something a person reads: it has a gap between words, or letters outside English."""
    return re.search(r"\w\S* +\S*\w", text) is not None or any(ord(c) > 0x7F for c in text)


def _file(path, limit, what):
    here = Path(path or "")
    if not here.is_absolute() or here.is_symlink() or not here.is_file():
        raise DllRefused(what + "_missing", str(path or ""))
    if here.stat().st_size > limit:
        raise DllRefused("too_big", here.name)
    return here.read_bytes(), here.name


def open_dll(path):
    raw, name = _file(path, MAX_DLL, "dll")
    if not name.lower().endswith(".dll"):
        raise DllRefused("not_a_dll", name)
    return Program(raw, name)


# ------------------------------------------------------------------ changes

def _position(value):
    try:
        at = int(value, 16) if isinstance(value, str) else value
    except ValueError:
        at = None
    if type(at) is not int or at < 0:
        raise DllRefused("bad_position", str(value))
    return at


def _hex(value):
    try:
        return bytes.fromhex(value)
    except (TypeError, ValueError) as error:
        raise DllRefused("bad_bytes", str(value)[:40]) from error


def pack(kind, value):
    """Bytes of a number written by a person, e.g. ("float", "0.5")."""
    form = _NUMBER.get(kind)
    if form is None:
        raise DllRefused("bad_kind", str(kind))
    try:
        number = float(value) if kind in ("float", "double") else int(str(value).strip(), 0)
        if isinstance(number, float) and not math.isfinite(number):
            raise ValueError
        return struct.pack(form, number)
    except (TypeError, ValueError, OverflowError, struct.error) as error:
        raise DllRefused("bad_value", str(value)[:40]) from error


def shown(kind, data):
    """The bytes as a person reads them."""
    if kind in _CODING:
        return data.decode(_CODING[kind], "replace").rstrip("\0")
    if kind in _NUMBER and len(data) == struct.calcsize(_NUMBER[kind]):
        number = struct.unpack(_NUMBER[kind], data)[0]
        return f"{number:.7g}" if kind == "float" else str(number)
    return data.hex(" ")


def complete(program, edit):
    """A full change {"at", "kind", "old", "new", "note"} from one that may give ``value`` instead of bytes.

    ``value`` is the new text or number. ``old`` is read from the DLL when it is left out.
    """
    if not isinstance(edit, dict) or edit.get("kind", BYTES) not in EDIT_KINDS:
        raise DllRefused("bad_edit", str(edit)[:80])
    at, kind, value = _position(edit.get("at")), edit.get("kind", BYTES), edit.get("value")
    if value is None or kind == BYTES:
        new = _hex(edit.get("new") if value is None else value)
        size = len(new)
    elif kind in _CODING:
        if not isinstance(value, str) or "\0" in value:
            raise DllRefused("bad_value", str(value)[:40])
        room = _hex(edit["old"]) if edit.get("old") else program.text_at(at, kind)
        new, size = value.encode(_CODING[kind]), len(room)
        if len(new) > size:
            raise DllRefused("text_too_long", f"{len(new)} > {size}")
        new = new.ljust(size, b"\0")
    else:
        new = pack(kind, value)
        size = len(new)
    if not size or at + size > len(program.raw):
        raise DllRefused("bad_position", hex(at))
    old = _hex(edit["old"]) if edit.get("old") else program.raw[at:at + size]
    if len(old) != size:
        raise DllRefused("bad_edit", hex(at))
    return {"at": at, "kind": kind, "old": old.hex(), "new": new.hex(), "note": str(edit.get("note") or "")[:200]}


def difference(before, after):
    """Changes that turn one DLL into another of the same size."""
    a, b = before.raw, after.raw
    if len(a) != len(b):
        raise DllRefused("size_differs", f"{len(a)} ≠ {len(b)}")
    spans, step = [], 4096
    for block in range(0, len(a), step):
        if a[block:block + step] == b[block:block + step]:
            continue
        for i in range(block, min(block + step, len(a))):
            if a[i] != b[i]:
                if spans and i - spans[-1][1] < 4:      # close together: one change
                    spans[-1][1] = i + 1
                else:
                    spans.append([i, i + 1])
    texts, n, edits = before.texts(), 0, []
    for first, last in spans:
        if edits and last <= edits[-1]["at"] + len(edits[-1]["new"]) // 2:
            continue                                     # inside a text that is already whole
        while n < len(texts) and texts[n][0] + texts[n][2] <= first:
            n += 1
        kind = BYTES
        if n < len(texts) and texts[n][0] <= first and last <= texts[n][0] + texts[n][2]:
            start, coding, size, _ = texts[n]
            try:
                text = b[start:start + size].decode(_CODING[coding]).rstrip("\0")
                if text and (text.isprintable() or coding == TEXT and re.fullmatch(r"[^\0-\x08\x0b\x0c\x0e-\x1f]+", text)):
                    kind, first, last = coding, start, start + size
            except UnicodeDecodeError:
                pass
        edits.append({"at": first, "kind": kind, "old": a[first:last].hex(), "new": b[first:last].hex(), "note": ""})
        if len(edits) > MAX_EDITS:
            raise DllRefused("too_many_edits", str(MAX_EDITS))
    return edits


def _marks(text):
    return _PRINTF.findall(text.replace("%%", "")), _BRACES.findall(text)


def _adds_marks(old, new):
    """The new text asks for a value (%s, %d, {}) the program does not give there: this can crash the game."""
    (a, x), (b, y) = _marks(old), _marks(new)
    return b != a[:len(b)] or any(y.count(m) > x.count(m) for m in y)


class Plan:
    def __init__(self, program):
        self.program, self.findings, self.edits = program, [], []
        self.result = program.raw
        self.before = self.after = None

    def add(self, level, code, items=()):
        self.findings.append({"level": level, "code": code, "count": len(items), "items": list(items)[:50]})

    @property
    def ok(self):
        return bool(self.edits) and not any(f["level"] == "error" for f in self.findings)

    @property
    def digest(self):
        rows = [[e["at"], e["old"], e["new"]] for e in self.edits]
        return sha256(json.dumps([self.program.sha256, rows]).encode()).hexdigest()

    def as_dict(self):
        rows = [{**e, "place": self.program.place(e["at"], e["at"] + len(e["new"]) // 2),
                 "old_shown": shown(e["kind"], bytes.fromhex(e["old"])), "new_shown": shown(e["kind"], bytes.fromhex(e["new"]))}
                for e in self.edits]
        return {"name": self.program.name, "sha256": self.program.sha256, "result_sha256": sha256(self.result).hexdigest(),
                "edits": rows, "bytes": sum(len(e["new"]) // 2 for e in self.edits), "findings": self.findings,
                "game_before": self.before, "game_after": self.after, "ok": self.ok, "digest": self.digest}


def build(program, edits, fit=None):
    """Apply every change to a copy in memory and check the outcome. ``fit``: bytes → game fit, or None."""
    if not isinstance(edits, (list, tuple)) or len(edits) > MAX_EDITS:
        raise DllRefused("too_many_edits", str(MAX_EDITS))
    plan, data = Plan(program), bytearray(program.raw)
    rows = sorted((complete(program, e) for e in edits), key=lambda e: e["at"])
    same = [hex(e["at"]) for e in rows if e["old"] == e["new"]]
    plan.edits = rows = [e for e in rows if e["old"] != e["new"]]
    differs, overlaps, marks, end = [], [], [], 0
    for e in rows:
        at, old, new = e["at"], bytes.fromhex(e["old"]), bytes.fromhex(e["new"])
        if program.raw[at:at + len(old)] != old:
            differs.append(hex(at))
        if at < end:
            overlaps.append(hex(at))
        end = max(end, at + len(old))
        if e["kind"] in _CODING and _adds_marks(shown(e["kind"], old), shown(e["kind"], new)):
            marks.append(f"{hex(at)}: {shown(e['kind'], new)}")
        data[at:at + len(new)] = new
    plan.result = bytes(data)
    for code, items in (("old_differs", differs), ("overlap", overlaps), ("extra_marks", marks)):
        if items:
            plan.add("error", code, items)
    if not rows:
        plan.add("error", "no_edits")
    if same:
        plan.add("info", "same_left_out", same)
    places = {}
    for e in rows:
        places.setdefault(program.place(e["at"], e["at"] + len(e["new"]) // 2), []).append(hex(e["at"]))
    for place in ("header", "names", "code"):
        if place in places:
            plan.add("warning", "place_" + place, places[place])
    if rows and program.signed:
        plan.add("warning", "signed")
    if fit is not None:
        plan.before, plan.after = fit(program.raw), fit(plan.result)
        lost = set(plan.after["missing"]) - set(plan.before["missing"])
        if lost:
            plan.add("warning", "game_part_lost", sorted(lost))
        elif plan.after["missing"]:
            plan.add("warning", "game_part_missing", plan.after["missing"])
        if plan.after["old_build"]:
            plan.add("warning", "old_build")
    return plan


# ------------------------------------------------------------------ list of changes

def edit_list(plan, title=""):
    rows = [{"at": hex(e["at"]), "kind": e["kind"], "old": e["old"], "new": e["new"], "note": e["note"]} for e in plan.edits]
    return {"format": FORMAT, "schema": SCHEMA, "title": title, "made_with": "DD Viewer",
            "dll": {"name": plan.program.name, "size": len(plan.program.raw), "sha256": plan.program.sha256},
            "result_sha256": sha256(plan.result).hexdigest(), "edits": rows}


def read_list(path):
    raw, name = _file(path, MAX_LIST, "list")
    try:
        value = json.loads(raw.decode("utf-8-sig"))
        dll = value["dll"]
        if value["format"] != FORMAT or not isinstance(value["edits"], list) or not re.fullmatch(r"[0-9a-f]{64}", dll["sha256"]):
            raise ValueError("format")
        if value["schema"] != SCHEMA:
            raise DllRefused("newer_list", name)
        if len(value["edits"]) > MAX_EDITS:
            raise DllRefused("too_many_edits", str(MAX_EDITS))
        edits = [{"at": _position(e["at"]), "kind": e.get("kind", BYTES), "old": _hex(e["old"]).hex(), "new": _hex(e["new"]).hex(),
                  "note": str(e.get("note") or "")[:200]} for e in value["edits"]]
        if any(e["kind"] not in EDIT_KINDS or not e["new"] or len(e["old"]) != len(e["new"]) for e in edits):
            raise ValueError("edit")
        return {"title": str(value.get("title") or ""), "name": str(dll["name"]), "sha256": dll["sha256"],
                "result_sha256": value.get("result_sha256"), "edits": edits}
    except DllRefused:
        raise
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as error:
        raise DllRefused("not_a_list", name) from error


# ------------------------------------------------------------------ service

def _answer(call):
    """Commands answer with a reason instead of raising."""
    def run(*args, **options):
        try:
            return {"refused": None, "detail": "", **call(*args, **options)}
        except OverwriteRefused as error:
            return {"refused": error.reason, "detail": error.detail}
        except OSError as error:
            return {"refused": "io", "detail": error.strerror or str(error)}
    run.__name__, run.__doc__ = call.__name__, call.__doc__
    return run


class DllEditService:
    """Commands with JSON-able arguments. ``source`` is the full path of a DLL, ``game`` the game folder."""

    def __init__(self, app_root=None, forbidden=()):
        self.app_root, self.forbidden = app_root, tuple(forbidden)
        self._program = self._game = None        # (key, value) of the last one read

    def _open(self, source):
        here = Path(source or "")
        try:
            info = here.stat()
            key = (str(here), info.st_size, info.st_mtime_ns)
        except OSError:
            key = None
        if key is None or self._program is None or self._program[0] != key:
            self._program = (key, open_dll(source))
        return self._program[1]

    def _fit(self, game):
        """bytes → {"needed", "missing", "old_build"} against the 64-bit game program; None without one."""
        folders = [Path(game) / f for f in PROGRAMS] if game else []
        found = [f / name for f in folders for name in ("Darkest.exe", "darkest.exe") if (f / name).is_file()]
        if not found:
            return None
        path = next((p for p in found if (p.parent / "winmm.dll").is_file()), found[0])
        info = path.stat()
        key = (str(path), info.st_size, info.st_mtime_ns)
        if self._game is None or self._game[0] != key:
            raw, _ = _file(path, MAX_GAME, "game")
            self._game = (key, dc.GameProgram.read(raw, sha256(raw).hexdigest()))
        program = self._game[1]
        if program is None:
            return None

        def names(raw, build):               # a SHA-256 as bytes or as text
            return bytes.fromhex(build) in raw or re.search(build.encode(), raw, re.I) is not None

        def fit(raw):
            gone, needed = dc.missing(raw, program) or ([], 0)
            return {"needed": needed, "missing": [hex(rva) for rva in sorted(gone)],
                    "old_build": not names(raw, program.sha256) and any(names(raw, b.hex()) for b in dc.KNOWN_BUILDS)}
        return fit

    @_answer
    def find_dlls(self, folders=(), game=None):
        """DLL mods inside registered mod folders and next to the game program."""
        rows, places = [], [(Path(f), Path(f).name, True) for f in folders]
        places += [(Path(game) / f, Path(game).name, False) for f in PROGRAMS] if game else []
        for folder, owner, deep in places:
            for here, inner, names in os.walk(folder):
                inner[:] = sorted(inner) if deep else []
                for name in sorted(names):
                    path = Path(here, name)
                    if name.lower().endswith(".dll") and not dc.HELPER_DLL.search("/" + name.lower()) and not path.is_symlink():
                        rows.append({"path": str(path), "name": name, "owner": owner})
        return {"dlls": rows[:MAX_DLLS], "total": len(rows)}

    @_answer
    def inspect(self, source, game=None):
        """What the DLL is, which settings files it names, and whether it still fits this game."""
        program = self._open(source)
        fit, texts, names = self._fit(game), program.texts(), program.names()
        settings = sorted({m.group().strip() for _, _, _, text in texts for m in [_SETTINGS.fullmatch(text.strip())] if m})
        return {"dll": {"name": program.name, "size": len(program.raw), "sha256": program.sha256, "bits": program.layout.bits,
                        "version": program.version(), "signed": program.signed, "imports": names["imports"],
                        "exports": names["exports"], "texts": len(texts), "sentences": sum(sentence(t[3]) for t in texts),
                        "settings": settings, "game": fit(program.raw) if fit else None}}

    @_answer
    def texts(self, source, text="", sentences=True):
        """Texts stored in the DLL, with the room each one has in bytes."""
        wanted = str(text or "").casefold()
        rows = [{"at": at, "kind": kind, "room": size, "text": value} for at, kind, size, value in self._open(source).texts()
                if wanted in value.casefold() and (not sentences or sentence(value))]
        return {"texts": rows[:SHOWN], "total": len(rows)}

    @_answer
    def find_value(self, source, kind, value):
        """Positions that hold a number: aligned ones in the data first, then the code."""
        if kind not in SEARCHABLE:
            raise DllRefused("bad_kind", str(kind))
        program, wanted = self._open(source), pack(kind, value)
        data, loose, code = [], [], []
        for s in program.layout.sections:
            if s.flags & _DISCARD:
                continue
            at, end = program.raw.find(wanted, s.offset, s.offset + s.stored), s.offset + s.stored
            while at >= 0:
                (code if s.flags & _EXECUTE else loose if at % len(wanted) else data).append(at)
                at = program.raw.find(wanted, at + 1, end)
        found = [*data, *code, *loose]
        rows = [{"at": at, "kind": kind, "place": program.place(at, at + len(wanted)),
                 "around": f"{program.raw[max(0, at - 6):at].hex(' ')} [{wanted.hex(' ')}] "
                           f"{program.raw[at + len(wanted):at + len(wanted) + 6].hex(' ')}"} for at in found[:SHOWN]]
        return {"found": rows, "total": len(found)}

    @_answer
    def edit(self, source, change):
        """One change made complete: old and new bytes, checked for room and range. ``same``: it changes nothing."""
        program = self._open(source)
        plan = build(program, [change])
        return {"edit": next(iter(plan.as_dict()["edits"]), None), "same": not plan.edits,
                "problems": [f["code"] for f in plan.findings if f["level"] == "error" and f["code"] != "no_edits"]}

    @_answer
    def compare(self, source, changed):
        """The changes between a DLL and a changed copy of it."""
        return {"edits": difference(self._open(source), open_dll(changed))}

    @_answer
    def read_list(self, path, source=None):
        """A saved list of changes. With ``source``: refused unless it was made for exactly that DLL."""
        found = read_list(path)
        if source:
            program = self._open(source)
            if program.sha256 == found["result_sha256"]:
                raise DllRefused("already_changed", program.name)
            if program.sha256 != found["sha256"]:
                raise DllRefused("other_dll", found["name"])
        return {"list": found}

    @_answer
    def plan(self, source, edits, game=None):
        """Every change checked together, and the fit with this game before and after."""
        return {"plan": build(self._open(source), edits, self._fit(game)).as_dict()}

    @_answer
    def write(self, source, edits, digest, *, kind=DLL, title="", accepted=False, destination=None, forbidden=(), game=None, clock=None):
        """approved_write: only the checked changes, into a new folder, complete or not at all."""
        if accepted is not True:
            raise DllRefused("not_confirmed")
        if kind not in KINDS:
            raise DllRefused("bad_kind", str(kind))
        self._program = None                     # read the file again: it is copied into the result
        plan = build(self._open(source), edits)
        if not plan.ok:
            raise DllRefused("has_errors")
        if plan.digest != digest:
            raise DllRefused("changed_since_preview")
        base = result_folder(destination, self.app_root, (*self.forbidden, *forbidden, *([game] if game else [])))
        stamp = (clock or (lambda: datetime.now(timezone.utc)))()
        name = suggest_name(Path(plan.program.name).stem)
        final = base / f"{stamp:%Y%m%d-%H%M%S}_dll_{'edit' if name == 'my_dlc' else name}{'_list' if kind == LIST else ''}"
        if final.exists():
            raise DllRefused("already_exists", str(final))
        base.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(base).free < 2 * len(plan.result) + MAX_LIST:
            raise DllRefused("no_space", f"{2 * len(plan.result) / 1048576:.0f} MB")
        temp = base / f".tmp-{uuid4().hex}"
        temp.mkdir()
        try:
            _write(temp, LIST_NAME, json.dumps(edit_list(plan, str(title or "")[:80]), ensure_ascii=False, indent=1).encode())
            if kind == DLL:
                _write(temp, f"{CHANGED}/{plan.program.name}", plan.result)
                _write(temp, f"{ORIGINAL}/{plan.program.name}", plan.program.raw)
                _write(temp, GUIDE_NAME, GUIDE.format(name=plan.program.name, count=len(plan.edits)).encode("utf-8-sig"))
            os.replace(temp, final)
        except BaseException:
            shutil.rmtree(temp, ignore_errors=True)
            raise
        return {"folder": str(final), "kind": kind, "edits": len(plan.edits)}


def _command(name):
    return lambda service, **kw: getattr(service, name)(**kw)


COMMANDS = {f"mod.dll.{name}": {"handler": _command(name), "access": "read"}
            for name in ("find_dlls", "inspect", "texts", "find_value", "edit", "compare", "read_list", "plan")}
COMMANDS["mod.dll.write"] = {"handler": _command("write"), "access": "approved_write"}
ADDRESS = f"dd1://{ROUTE}"
