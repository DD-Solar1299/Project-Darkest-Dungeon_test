"""Fonts per game language, letters the translations need and the fonts lack, and a sample line (read only).

Which font shows a text is decided inside the game, so letters are checked against every text of the
language: a missing letter only matters where that font is used.
"""
from collections import Counter
from dataclasses import replace
from functools import partial
import re
from dd_viewer.backend.parser.bmfont import MAX_FNT, draw, read_font
from dd_viewer.backend.resources.media import read_media
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.game_fonts import (DEFINITIONS, MAX_MISSING, MAX_SAMPLE, FontPage, FontRow, FontSample, MissingLetter)
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.snapshot import Verification

MAX_PAGE = 32 * 1024 * 1024
_LINE = re.compile(r"^\s*(font|font_language_override|font_ref):(.*)$")
_FIELD = re.compile(r'\.(\w+)\s+(?:"([^"]*)"|(\S+))')
_MARKS = re.compile(r"\{[^{}\r\n]*\}|%\+?[sd%]|\\n|\s")


def _failure(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.IDENTITY, Severity.ERROR, key),))


def read_definitions(raw):
    """({font: file}, {(language, font): (file, added)}, {font: [places]}) of fonts.darkest."""
    fonts, overrides, places = {}, {}, {}
    for line in raw.decode("utf-8-sig", errors="replace").splitlines():
        found = _LINE.match(line.split("//", 1)[0])
        if not found:
            continue
        f = {k.casefold(): a or b for k, a, b in _FIELD.findall(found[2])}
        if found[1] == "font" and f.get("id") and f.get("file"):
            fonts[f["id"]] = f["file"]
        elif found[1] == "font_language_override" and f.get("font") and f.get("file") and f.get("language"):
            overrides[f["language"].casefold(), f["font"]] = f["file"], f.get("append_to_font", "").casefold() == "true"
        elif found[1] == "font_ref" and f.get("id") and f.get("font"):
            places.setdefault(f["font"], []).append(f["id"])
    return fonts, overrides, places


class GameFontService:
    def __init__(self, store):
        self._store = store

    def _find(self, sources):
        """folded path -> (source id, entry) under fonts/; a mod's file stands before the game's."""
        out = {}
        for source_id, _ in sources:
            for entry in self._store.list_inventory(source_id):
                path = entry.ref.path.casefold()
                if path.startswith("fonts/") and (path not in out or entry.ref.source is not SourceType.BASE_GAME):
                    out[path] = source_id, entry
        return out

    def fonts(self, language, sources, scopes, cancelled):
        language, revision = (language or "").casefold(), self._store.revision
        by_id, files = {s.ref.source_id: s for s in scopes}, self._find(sources)
        found = files.get(DEFINITIONS)
        if found is None:
            return Result(ResultStatus.OK, FontPage(language, (), (), 0, revision), verification=Verification.UNVERIFIED)
        try:
            fonts, overrides, places = read_definitions(read_media(by_id[found[0]], found[1].ref, max_bytes=MAX_FNT))
        except (OSError, ValueError):
            return _failure(ErrorCode.RESOURCE_MISSING, "alpha.resource.media_unreadable")
        rows, letters = [], {}
        for font, base in fonts.items():
            override = overrides.get((language, font))
            parts = [(base, "BASE")] if override is None or override[1] else []
            if override is not None:
                parts.append((override[0], "ADDED" if override[1] else "REPLACED"))
            for path, role in parts:
                if cancelled():
                    return Result(ResultStatus.CANCELLED)
                row, have = self._row(font, role, path, files, by_id, tuple(places.get(font, ())))
                rows.append((row, have))
                letters.setdefault(font, set()).update(have)
        used, first, texts = Counter(), {}, 0
        for source_id, _ in sources:
            for _, _, key, text in self._store.localization_rows(source_id, (language,)):
                texts += 1
                here = set(_MARKS.sub("", text))
                used.update(here)
                for letter in here - first.keys():
                    first[letter] = key
        missing = []
        for font, have in letters.items():
            lost = sorted((c for c in used if c not in have and c.isprintable()), key=lambda c: (-used[c], c))
            missing.append((font, tuple(MissingLetter(c, used[c], first[c]) for c in lost[:MAX_MISSING]), len(lost)))
        return Result(ResultStatus.OK, FontPage(language, tuple(
            replace(row, needed="".join(sorted(c for c in have if c in used))) for row, have in rows), tuple(missing), texts, revision),
            verification=Verification.UNVERIFIED)

    def _row(self, font, role, path, files, by_id, places):
        found = files.get(path.casefold())
        if found is None:
            return FontRow(font, role, path, places=places, problem="FILE_MISSING"), ()
        try:
            read = read_font(read_media(by_id[found[0]], found[1].ref, max_bytes=MAX_FNT))
        except (OSError, ValueError):
            return FontRow(font, role, found[1].ref.path, found[0], places=places, problem="UNREADABLE"), ()
        folder = path.rpartition("/")[0]
        pages = tuple(f"{folder}/{name}" for name in read.pages.values())
        return FontRow(font, role, found[1].ref.path, found[0], read.face, read.size, read.line_height, len(read.letters), pages,
            tuple(p for p in pages if p.casefold() not in files), places), read.letters

    def sample(self, filters, sources, scopes):
        """A line drawn with the registered files of one font (``paths``, first found letter wins)."""
        paths, text = tuple(map(str, filters.get("paths") or ()))[:4], str(filters.get("text") or "")[:MAX_SAMPLE]
        by_id, files = {s.ref.source_id: s for s in scopes}, self._find(sources)
        def load(name, path):
            page = files.get(f"{path.rpartition('/')[0]}/{name}".casefold())
            if page is None:
                raise ValueError("page missing")
            return read_media(by_id[page[0]], page[1].ref, max_bytes=MAX_PAGE)
        try:
            fonts = []
            for path in paths:
                source_id, entry = files[path.casefold()]
                fonts.append((read_font(read_media(by_id[source_id], entry.ref, max_bytes=MAX_FNT)), partial(load, path=path)))
            png = draw(fonts, text)
        except (KeyError, IndexError, OSError, ValueError, ImportError):
            return _failure(ErrorCode.RESOURCE_MISSING, "alpha.resource.font.no_sample")
        lost = "".join(dict.fromkeys(c for c in text if not c.isspace() and all(c not in f.letters for f, _ in fonts)))
        return Result(ResultStatus.OK, FontSample(paths, text, png, lost), verification=Verification.UNVERIFIED)
